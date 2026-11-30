# -*- coding: utf-8 -*-
"""Rhino 7 out: the meshes and values of a ``worker`` answer (IronPython 2.7)."""

import os

from .rules import group_offsets


def _struct_array(data, start, nbytes, element_type, count):
    """A .NET array of ``count`` structs (Point3d, MeshFace) filled with one copy of the bytes."""
    from System import Array  # noqa
    from System.Runtime.InteropServices import GCHandle, GCHandleType, Marshal  # noqa

    out = Array.CreateInstance(element_type, count)
    if count:
        handle = GCHandle.Alloc(out, GCHandleType.Pinned)
        try:
            Marshal.Copy(data, start, handle.AddrOfPinnedObject(), nbytes)
        finally:
            handle.Free()
    return out


def read_mesh(job, desc):
    """The Rhino mesh of a ``worker.write_mesh`` description: one part per colour, joined."""
    import Rhino  # noqa
    import System  # noqa
    from System.Collections.Generic import List  # noqa
    from System.IO import File  # noqa

    if not desc:
        return None
    g = Rhino.Geometry
    vbytes = File.ReadAllBytes(os.path.join(job, desc["v"]))
    fbytes = File.ReadAllBytes(os.path.join(job, desc["f"]))
    parts, groups = List[g.Mesh](), []
    for (v, f, n), group in zip(group_offsets(desc["groups"]), desc["groups"]):
        part = g.Mesh()
        part.Vertices.AddVertices(_struct_array(vbytes, v, 72 * n, g.Point3d, 3 * n))
        part.Faces.AddFaces(_struct_array(fbytes, f, 16 * n, g.MeshFace, n))
        shade = System.Drawing.Color.FromArgb(int(group[0]), int(group[1]), int(group[2]))
        part.VertexColors.CreateMonotoneMesh(shade)
        parts.Add(part)
        groups.append((shade, part.Vertices.Count))
    mesh = g.Mesh()
    mesh.Append(parts)
    if mesh.VertexColors.Count != mesh.Vertices.Count:  # Append did not keep them: slow but right
        colours = System.Array.CreateInstance(System.Drawing.Color, mesh.Vertices.Count)
        i = 0
        for shade, count in groups:
            for _ in range(count):
                colours[i] = shade
                i += 1
        mesh.VertexColors.SetColors(colours)
    mesh.Faces.CullDegenerateFaces()  # one zero-area triangle makes the whole mesh invalid
    mesh.Compact()
    mesh.Normals.ComputeNormals()
    return mesh


def ground_meshes(ground, lift, tolerance):
    """One coloured mesh per material, as ``ir_rhino.rhino_doc.ground_meshes``."""
    import Rhino  # noqa
    import System  # noqa
    from System.Collections.Generic import List  # noqa

    g = Rhino.Geometry
    settings = g.MeshingParameters.FastRenderMesh
    out = []
    for material in sorted(ground or {}):
        parts = List[g.Mesh]()
        for rings in ground[material]["polygons"]:
            curves = List[g.Curve]()
            outline = None
            for ring in rings:
                points = [g.Point3d(float(x), float(y), float(z)) for x, y, z in ring]
                if points[0].DistanceTo(points[-1]) > tolerance:
                    points.append(points[0])
                if len(points) >= 4:
                    curves.Add(g.PolylineCurve(points))
                    outline = outline or g.Polyline(points)
            if not curves.Count:
                continue
            breps = g.Brep.CreatePlanarBreps(curves, tolerance)
            if breps is None:
                mesh = g.Mesh.CreateFromClosedPolyline(outline)
                if mesh is not None:
                    parts.Add(mesh)
                continue
            for brep in breps:
                for mesh in g.Mesh.CreateFromBrep(brep, settings) or []:
                    parts.Add(mesh)
        if not parts.Count:
            continue
        mesh = g.Mesh()
        mesh.Append(parts)
        mesh.Faces.CullDegenerateFaces()
        mesh.Compact()
        mesh.Translate(0.0, 0.0, lift * len(out))
        r, gr, b = ground[material]["rgb"]
        mesh.VertexColors.CreateMonotoneMesh(System.Drawing.Color.FromArgb(int(r), int(gr), int(b)))
        mesh.Normals.ComputeNormals()
        out.append(mesh)
    return out


def values(job, desc):
    from System import Array, Buffer, Double  # noqa
    from System.IO import File  # noqa

    if not desc or not desc.get("count"):
        return []
    data = File.ReadAllBytes(os.path.join(job, desc["file"]))
    out = Array.CreateInstance(Double, int(desc["count"]))
    Buffer.BlockCopy(data, 0, out, 0, 8 * int(desc["count"]))
    return out
