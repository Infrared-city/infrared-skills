# -*- coding: utf-8 -*-
"""Rhino 7 in: the inputs as Rhino geometry, the job files of the buildings, the site,
the trees and the ground rings (IronPython 2.7, the same rules as ``ir_rhino.own_inputs``)."""

import os


def items(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    if hasattr(value, "Count") and hasattr(value, "__iter__") and not hasattr(value, "ObjectType"):
        return list(value)
    return [value]


def unwrap(item):
    if hasattr(item, "ScriptVariable") and not hasattr(item, "ObjectType"):
        try:
            return item.ScriptVariable()
        except Exception:
            pass
    if hasattr(item, "Value") and not hasattr(item, "ObjectType"):
        return item.Value
    return item


def geometries(value):
    """The Rhino geometry of each input item; an id (referenced geometry) is looked up."""
    import System  # noqa
    import Rhino  # noqa

    out = []
    for item in items(value):
        item = unwrap(item) if item is not None else None
        if isinstance(item, System.Guid):
            found = None
            try:
                import rhinoscriptsyntax as rs  # noqa

                found = rs.coercegeometry(item, False)
            except Exception:
                pass
            if found is None:
                obj = Rhino.RhinoDoc.ActiveDoc.Objects.FindId(item)
                found = obj.Geometry if obj is not None else None
            item = found
        out.append(item)
    return out


def describe(value):
    given = items(value)
    names = sorted(set(type(unwrap(i)).__name__ for i in given if i is not None))
    return "%d item(s)%s" % (len(given), (": " + ", ".join(names)) if names else "")


def _mesh_of(geometry):
    """One triangle mesh of a Brep, Extrusion, Surface, SubD or Mesh; None for others."""
    import Rhino  # noqa

    g = Rhino.Geometry
    if geometry is None:
        return None
    if isinstance(geometry, g.Mesh):
        mesh = geometry.DuplicateMesh()
    else:
        brep = None
        if isinstance(geometry, g.Brep):
            brep = geometry
        elif hasattr(g, "SubD") and isinstance(geometry, g.SubD):
            try:
                brep = geometry.ToBrep(g.SubDToBrepOptions.Default)
            except Exception:
                brep = geometry.ToBrep()
        elif hasattr(geometry, "ToBrep"):  # Extrusion, Surface, Box
            brep = geometry.ToBrep()
        if brep is None:
            return None
        parts = g.Mesh.CreateFromBrep(brep, g.MeshingParameters.Default) or []
        mesh = g.Mesh()
        for part in parts:
            mesh.Append(part)
    if mesh.Faces.Count == 0:
        return None
    mesh.Faces.ConvertQuadsToTriangles()
    return mesh


class _Writer(object):
    """Appends .NET arrays to a file and to an MD5 of everything written."""

    def __init__(self, path, md5):
        from System.IO import FileStream, FileMode  # noqa

        self.stream = FileStream(path, FileMode.Create)
        self.md5 = md5

    def write(self, array, size):
        from System import Array, Buffer, Byte  # noqa

        data = Array.CreateInstance(Byte, len(array) * size)
        Buffer.BlockCopy(array, 0, data, 0, len(data))
        self.stream.Write(data, 0, len(data))
        self.md5.TransformBlock(data, 0, len(data), None, 0)

    def close(self):
        self.stream.Close()


def write_meshes(job, name, shapes, md5):
    """``(items, left out)``: ``<name>.v/.f`` written, ``items`` = ``[{name, nv, nf}]``."""
    vertices = _Writer(os.path.join(job, name + ".v"), md5)
    faces = _Writer(os.path.join(job, name + ".f"), md5)
    listed, skipped = [], 0
    try:
        for k, geometry in enumerate(shapes):
            mesh = _mesh_of(geometry)
            if mesh is None:
                if geometry is not None:
                    skipped += 1
                continue
            xyz = mesh.Vertices.ToFloatArray()
            tri = mesh.Faces.ToIntArray(True)
            vertices.write(xyz, 4)
            faces.write(tri, 4)
            listed.append({"name": "%s-%d" % ("gh" if name == "buildings" else name, k), "nv": len(xyz) // 3, "nf": len(tri) // 3})
    finally:
        vertices.close()
        faces.close()
    return listed, skipped


def anchor(doc):
    import Rhino  # noqa

    earth = doc.EarthAnchorPoint
    out = {"unit_m": float(Rhino.RhinoMath.UnitScale(doc.ModelUnitSystem, Rhino.UnitSystem.Meters)),
           "is_set": bool(earth.EarthLocationIsSet())}
    if out["is_set"]:
        north, base = earth.ModelNorth, earth.ModelBasePoint
        out.update(lon=float(earth.EarthBasepointLongitude), lat=float(earth.EarthBasepointLatitude),
                   north=[float(north.X), float(north.Y)], base=[float(base.X), float(base.Y), float(base.Z)])
    return out


def raw_tree(geometry):
    """As ``ir_rhino.own_inputs.raw_tree``: plain data in model units, or None."""
    import Rhino  # noqa

    rg = Rhino.Geometry
    if geometry is None:
        return None
    if isinstance(geometry, rg.Point):
        geometry = geometry.Location
    if isinstance(geometry, rg.Point3d):
        return ["p", geometry.X, geometry.Y, geometry.Z]
    if isinstance(geometry, rg.Curve):
        ok, circle = geometry.TryGetCircle()
        if ok:
            c = circle.Center
            return ["c", c.X, c.Y, c.Z, circle.Radius]
        return None
    kinds = [rg.Brep, rg.Extrusion, rg.Mesh, rg.Surface] + ([rg.SubD] if hasattr(rg, "SubD") else [])
    if any(isinstance(geometry, kind) for kind in kinds):
        box = geometry.GetBoundingBox(True)
        if not box.IsValid:
            return None
        c, d = box.Center, box.Diagonal
        return ["b", c.X, c.Y, c.Z, d.X, d.Y, d.Z]
    return None


def _curve_points(curve, tolerance):
    import math

    if curve is None or not curve.IsClosed:
        return None
    ok, polyline = curve.TryGetPolyline()
    if ok:
        return list(polyline)
    poly = curve.ToPolyline(tolerance, math.radians(5.0), 0.0, 0.0)
    if poly is None:
        return None
    return [poly.Point(i) for i in range(poly.PointCount)]


def rings(geometry, tolerance):
    """As ``ir_rhino.own_inputs._rings``: the outlines of one ground item, ``[[x, y, z], ...]`` each."""
    import Rhino  # noqa

    rg = Rhino.Geometry
    found = []
    if geometry is None:
        return found
    if isinstance(geometry, rg.Curve):
        found = [_curve_points(geometry, tolerance)]
    else:
        if isinstance(geometry, (rg.Extrusion, rg.Surface)):
            geometry = geometry.ToBrep()
        if isinstance(geometry, rg.Brep):
            found = [_curve_points(face.OuterLoop.To3dCurve(), tolerance) for face in geometry.Faces]
        elif isinstance(geometry, rg.Mesh):
            found = [list(p) for p in (geometry.GetNakedEdges() or [])]
    return [[[p.X, p.Y, p.Z] for p in r] for r in found if r]


def request(job, inputs, tolerance, md5):
    """Every input as ``ir_rhino.own_inputs.assemble`` takes it; the meshes go into files of ``job``.

    ``inputs``: ``{name: value}`` of the component (geometry, trees, terrain, gnd_*, ...)."""
    from .rules import GROUND_INPUTS

    buildings, skipped = write_meshes(job, "buildings", geometries(inputs.get("geometry")), md5)
    terrain, terrain_skipped = write_meshes(job, "terrain", geometries(inputs.get("terrain")), md5)
    out = {
        "buildings": buildings, "skipped": skipped, "describe": describe(inputs.get("geometry")),
        "terrain": terrain, "terrain_skipped": terrain_skipped,
        "trees": [raw_tree(g) for g in geometries(inputs.get("trees"))],
        "ground": [rings(g, tolerance) for g in geometries(inputs.get("ground"))],
        "materials": [str(unwrap(m)) for m in items(inputs.get("material")) if m is not None],
        "ground_sets": {},
        "epw": "".join(str(unwrap(p)) for p in items(inputs.get("epw"))[:1] if p is not None),
        "tree_type": [str(unwrap(v)) for v in items(inputs.get("tree_type")) if v is not None],
    }
    for name in ("tree_height", "tree_crown"):
        out[name] = [float(unwrap(v)) for v in items(inputs.get(name)) if v is not None]
    for name in GROUND_INPUTS:
        patches = geometries(inputs.get(name))
        if patches:
            out["ground_sets"][name[len("gnd_"):]] = [rings(g, tolerance) for g in patches]
    return out
