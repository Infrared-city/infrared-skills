"""Rhino 8 Python 3 helpers. Load the SDK before you import this file."""

from __future__ import annotations

import ctypes
from typing import Any

import clr
import numpy as np
import Rhino
import Rhino.Geometry as rg
import System
import System.Drawing as sd
from infrared_sdk.geometry import clean_mesh
from rhino_site import SiteFrame, aoi_polygon  # noqa: F401 - also available here
from System.Collections.Generic import IEnumerable
from System.Drawing import Color
from System.Runtime.InteropServices import GCHandle, GCHandleType, Marshal


def net_to_np(arr: Any, dtype: type) -> np.ndarray:
    """Copy a .NET array into numpy with one call."""
    out = np.empty(len(arr), dtype=dtype)
    if len(arr):
        Marshal.Copy(arr, 0, System.IntPtr(int(out.ctypes.data)), len(arr))
    return out


def mesh_arrays(mesh: rg.Mesh) -> tuple[np.ndarray, np.ndarray]:
    v = net_to_np(mesh.Vertices.ToFloatArray(), np.float32).reshape(-1, 3)
    f = net_to_np(mesh.Faces.ToIntArray(True), np.int32).reshape(-1, 3)
    return v, f


def building_entry(mesh: rg.Mesh, frame: SiteFrame) -> dict:
    v, f = mesh_arrays(mesh)
    xyz = np.round(frame.to_site(v), 3)  # float64, site metres, mm precision
    c = clean_mesh(xyz, f.ravel())  # weld, drop bad triangles, fix winding
    return {
        "coordinates": c.coordinates.tolist(),
        "indices": c.indices.astype(np.int64).tolist(),
    }


def selected_buildings(doc: Rhino.RhinoDoc, frame: SiteFrame) -> dict[str, dict]:
    """Read selected buildings on the UI thread. Tag baked output with 'ir-output'."""
    buildings = {}
    for obj in doc.Objects.GetSelectedObjects(False, False):
        if obj.Attributes.GetUserString("ir-output"):
            continue
        shape = obj.Geometry
        if isinstance(shape, rg.Extrusion):
            shape = shape.ToBrep()
        if isinstance(shape, rg.Brep):
            mesh = rg.Mesh()
            for part in (
                rg.Mesh.CreateFromBrep(shape, rg.MeshingParameters.Default) or []
            ):
                mesh.Append(part)
        elif isinstance(shape, rg.Mesh):
            mesh = shape
        else:
            raise TypeError(
                f"Convert object {obj.Id} to a building mesh or deselect it"
            )
        if not mesh.IsValid or not mesh.IsClosed:
            raise ValueError(f"Check building {obj.Id} for gaps or invalid faces")
        buildings[str(obj.Id)] = building_entry(mesh, frame)
    if not buildings:
        raise ValueError("Select the building solids or closed meshes in Rhino")
    return buildings


def net_array(src: np.ndarray, clr_type: type) -> Any:
    """(n, k) contiguous numpy -> .NET Point3f[] / MeshFace[] / Point2f[] in one copy."""
    dtype, width = {
        rg.Point3f: (np.float32, 3),
        rg.Point2f: (np.float32, 2),
        rg.MeshFace: (np.int32, 4),
    }[clr_type]
    if (
        src.ndim != 2
        or src.shape[1] != width
        or src.dtype != dtype
        or not src.flags.c_contiguous
        or Marshal.SizeOf(clr.GetClrType(clr_type)) != src.strides[0]
    ):
        raise ValueError("Array layout does not match the Rhino type")
    arr = System.Array.CreateInstance(clr_type, len(src))
    h = GCHandle.Alloc(arr, GCHandleType.Pinned)
    try:
        ctypes.memmove(h.AddrOfPinnedObject().ToInt64(), src.ctypes.data, src.nbytes)
    finally:
        h.Free()
    return arr


def make_mesh(
    verts: np.ndarray, tris: np.ndarray, uv: np.ndarray | None = None
) -> rg.Mesh:
    """Bulk mesh. Point3f = 3 x f32, Point2f = 2 x f32, MeshFace = 4 x i32 (D = C for a triangle)."""
    pts = np.ascontiguousarray(verts, dtype=np.float32)
    t = np.asarray(tris, dtype=np.int32)
    faces = np.ascontiguousarray(np.column_stack([t, t[:, 2]]))
    m = rg.Mesh()
    m.Vertices.Capacity, m.Faces.Capacity = len(pts), len(faces)
    m.Vertices.AddVertices.Overloads[IEnumerable[rg.Point3f]](
        net_array(pts, rg.Point3f)
    )
    m.Faces.AddFaces(net_array(faces, rg.MeshFace))
    if uv is not None:
        m.TextureCoordinates.AddRange(
            net_array(np.ascontiguousarray(uv, np.float32), rg.Point2f)
        )
    if m.Vertices.Count != len(pts) or m.Faces.Count != len(faces):
        raise RuntimeError("bulk mesh add incomplete")
    m.Normals.ComputeNormals()
    return m


def colour_mesh(mesh: rg.Mesh, rgb: np.ndarray) -> None:
    mesh.VertexColors.AppendColors(
        System.Array[Color](
            [Color.FromArgb(int(r), int(g), int(b)) for r, g, b in rgb.tolist()]
        )
    )


def page_mesh(frame: SiteFrame, pos: np.ndarray, uv: np.ndarray) -> rg.Mesh:
    verts_model = frame.to_model(pos)  # back to Rhino coordinates
    n = len(verts_model) // 3
    tris = np.arange(3 * n, dtype=np.int32).reshape(-1, 3)
    return make_mesh(verts_model, tris, uv=uv)


class IRConduit(Rhino.Display.DisplayConduit):
    def __init__(
        self, items: list[tuple[rg.Mesh, str | None]]
    ) -> None:  # items: [(mesh, png path or None)]
        super().__init__()  # needed before Enabled = True
        self.items, self.box = [], rg.BoundingBox.Empty
        for mesh, png in items:
            self.box.Union(mesh.GetBoundingBox(False))
            dm = None
            if png:
                dm = Rhino.Display.DisplayMaterial(sd.Color.White)
                dm.SetBitmapTexture(png, True)  # True = diffuse texture slot
                dm.IsTwoSided = True
            self.items.append((mesh, dm))

    def CalculateBoundingBox(self, e: Any) -> None:
        e.IncludeBoundingBox(self.box)

    def PostDrawObjects(self, e: Any) -> None:
        for mesh, dm in self.items:
            if dm is None:
                e.Display.DrawMeshFalseColors(mesh)
            else:
                e.Display.DrawMeshShaded(mesh, dm)
