"""Convert one extracted MALiBU3D tile to georeferenced LAS.

This keeps semantic labels as an extra field. It does not reconstruct buildings,
trees or terrain. See README.md before you use the output.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import laspy
import numpy as np
from pyproj import CRS


def convert(tile: Path, output: Path, provisional_classes: bool = False) -> int:
    """Write one tile without loading the complete MALiBU3D dataset."""
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    if output.suffix.lower() != ".las":
        raise ValueError("Output must use the .las extension")
    coord = np.load(tile / "coord.npy", mmap_mode="r", allow_pickle=False)
    translation = np.load(tile / "coord_translation.npy", allow_pickle=False)
    labels = np.load(tile / "segment.npy", mmap_mode="r", allow_pickle=False)
    if coord.ndim != 2 or coord.shape[1] != 3 or coord.shape[0] == 0:
        raise ValueError("coord.npy must have shape (N, 3) with N > 0")
    if translation.shape != (3,) or not np.isfinite(translation).all():
        raise ValueError("coord_translation.npy must contain three finite numbers")
    if labels.shape != (len(coord),) or not np.issubdtype(labels.dtype, np.integer):
        raise ValueError("segment.npy must contain N integer class labels")
    if labels.min() < 0 or labels.max() > 15:
        raise ValueError("segment.npy contains an unknown class label")
    xyz = np.asarray(coord, dtype=np.float64) + translation.astype(np.float64)
    if not np.isfinite(xyz).all():
        raise ValueError("Coordinates must be finite")

    header = laspy.LasHeader(point_format=3, version="1.2")
    header.scales = np.array([0.001, 0.001, 0.001])
    header.offsets = np.floor(xyz.min(axis=0))
    header.add_crs(CRS.from_epsg(2154))
    header.add_extra_dim(laspy.ExtraBytesParams(name="malibu_class", type=np.uint8))
    las = laspy.LasData(header)
    las.x, las.y, las.z = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    las.malibu_class = labels.astype(np.uint8)
    # The source provides land-cover labels, not survey-standard LAS classes.
    las.classification = np.ones(len(coord), dtype=np.uint8)
    if provisional_classes:
        # Building and canopy are semantic proxies. Do not treat them as
        # surveyed roof, ground or individual-tree point classifications.
        classes = np.ones(len(coord), dtype=np.uint8)
        classes[labels == 0] = 6
        classes[np.isin(labels, [6, 10, 11])] = 5
        elevation_path = tile / "elevation.npy"
        if elevation_path.exists():
            elevation = np.load(elevation_path, mmap_mode="r", allow_pickle=False)
            if elevation.shape != (len(coord),):
                raise ValueError("elevation.npy must contain N values")
            ground_cover = np.isin(labels, [2, 3, 4, 5, 13, 14])
            classes[
                ground_cover & np.isfinite(elevation) & (np.abs(elevation) <= 0.25)
            ] = 2
        las.classification = classes
    output.parent.mkdir(parents=True, exist_ok=True)
    las.write(output)
    return len(coord)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tile", type=Path, help="Extracted MALiBU3D tile directory")
    parser.add_argument("output", type=Path, help="New output .las file")
    parser.add_argument(
        "--provisional-classes",
        action="store_true",
        help="Add approximate LAS building, canopy and ground classes; inspect first",
    )
    args = parser.parse_args()
    count = convert(args.tile, args.output, args.provisional_classes)
    print(f"Wrote {count} points to {args.output} (EPSG:2154).")


if __name__ == "__main__":
    main()
