"""The inputs of the Grasshopper component of Rhino 8 and 9, as plain data in model units.

``read`` gives what ``own_inputs.assemble`` takes; the Rhino 7 component writes the same
data into its job folder (``ir_rhino7.read``), so both send the same request.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from ir_rhino7.rules import GROUND_INPUTS

from . import own_inputs, rhino_doc


def items(value: Any) -> List[Any]:
    """An input as a list: Item Access gives one object, List Access a list."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    if hasattr(value, "Count") and hasattr(value, "__iter__") and not hasattr(value, "ObjectType"):
        return list(value)  # a .NET list
    return [value]


def unwrap(item: Any) -> Any:
    """The Rhino geometry inside a Grasshopper wrapper (GH_Brep, GH_Mesh, ...)."""
    for name in ("ScriptVariable",):
        if hasattr(item, name) and not hasattr(item, "ObjectType"):
            try:
                return getattr(item, name)()
            except Exception:
                pass
    if hasattr(item, "Value") and not hasattr(item, "ObjectType"):
        return item.Value
    return item


def _by_id(item: Any, doc: Any) -> Any:
    """The geometry of an id. The script component gives referenced geometry as an id
    in its own document (``ghdoc``), not in the Rhino document: ``coercegeometry``
    looks in the current script document, then the Rhino document is tried."""
    import System  # type: ignore

    try:
        import rhinoscriptsyntax as rs  # type: ignore

        found = rs.coercegeometry(item, False)
        if found is not None:
            return found
    except Exception:
        pass
    obj = doc.Objects.FindId(System.Guid(str(item)))
    return obj.Geometry if obj is not None else None


def describe(value: Any) -> str:
    """What an input holds, for an error line: count and type names."""
    given = items(value)
    names = sorted({type(unwrap(i)).__name__ for i in given if i is not None})
    return "%d item(s)%s" % (len(given), (": " + ", ".join(names)) if names else "")


def geometries(value: Any, doc: Any) -> List[Any]:
    """The Rhino geometry of each input item (None where an id finds nothing)."""
    import System  # type: ignore

    out = []
    for item in items(value):
        item = unwrap(item) if item is not None else None
        if isinstance(item, System.Guid) or type(item).__name__ in ("Guid", "UUID"):
            item = _by_id(item, doc)
        out.append(item)
    return out


def soups(value: Any, doc: Any, prefix: str) -> Tuple[Dict[str, List[float]], int]:
    """Flat triangles in model units per item, and the number of items left out."""
    out: Dict[str, List[float]] = {}
    skipped = 0
    given = items(value)
    for k, geometry in enumerate(geometries(value, doc)):
        if given[k] is None:
            continue
        soup = rhino_doc.triangles(geometry) if geometry is not None else None
        if soup:
            out["%s-%d" % (prefix, k)] = soup
        else:
            skipped += 1
    return out, skipped


def read(doc: Any, geometry: Any, trees: Any, ground: Any, material: Any, more: Dict[str, Any]) -> Dict[str, Any]:
    """Every input as plain data. ``more``: the inputs by name that a component may have
    (``terrain``, ``tree_height``, ``tree_crown``, ``tree_type``, ``gnd_*``, ``epw``)."""
    tolerance = doc.ModelAbsoluteTolerance
    buildings, skipped = soups(geometry, doc, "gh")
    terrain, terrain_skipped = soups(more.get("terrain"), doc, "terrain")
    raw: Dict[str, Any] = {
        "buildings": buildings,
        "skipped": skipped,
        "describe": describe(geometry),
        "terrain": terrain,
        "terrain_skipped": terrain_skipped,
        "trees": [own_inputs.raw_tree(g) if g is not None else None for g in geometries(trees, doc)],
        "ground": own_inputs.raw_rings(geometries(ground, doc), tolerance),
        "materials": [unwrap(m) for m in items(material)],
        "ground_sets": {},
        "epw": next((str(unwrap(p)) for p in items(more.get("epw")) if p is not None), ""),
    }
    for name in ("tree_height", "tree_crown", "tree_type"):
        raw[name] = [unwrap(v) for v in items(more.get(name)) if v is not None]
    for name in GROUND_INPUTS:
        patches = geometries(more.get(name), doc)
        if patches:
            raw["ground_sets"][name[len("gnd_"):]] = own_inputs.raw_rings(patches, tolerance)
    return raw
