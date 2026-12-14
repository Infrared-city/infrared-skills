"""Convert one extracted MALiBU3D tile to georeferenced LAS.

This keeps semantic labels as an extra field. It does not reconstruct buildings,
trees or terrain. See README.md before you use the output.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import laspy
import numpy as np
from pyproj import CRS

CHUNK_SIZE = 131_072

# Indexed by the segment IDs in the dataset's labels.json. Void (15) stays 1.
PROVISIONAL = np.ones(16, dtype=np.uint8)
PROVISIONAL[0] = 6
PROVISIONAL[[6, 10, 11]] = 5
GROUND_COVER = np.zeros(16, dtype=bool)
GROUND_COVER[[2, 3, 4, 5, 13, 14]] = True


def _load(path: Path) -> np.ndarray:
    values = np.load(path, mmap_mode="r", allow_pickle=False)
    if values.dtype.kind not in "iuf":
        raise ValueError(f"{path.name} must contain real numbers")
    return values


def _points(
    header: laspy.LasHeader,
    coord: np.ndarray,
    translation: np.ndarray,
    labels: np.ndarray,
    provisional: bool,
    elevation: np.ndarray | None,
) -> laspy.ScaleAwarePointRecord:
    if labels.min() < 0 or labels.max() > 15:
        raise ValueError("segment.npy contains an unknown class label")
    # At Lambert-93 northings, float32 loses sub-metre detail.
    xyz = np.add(coord, translation, dtype=np.float64)
    if not np.isfinite(xyz).all():
        raise ValueError("Coordinates must be finite")
    points = laspy.ScaleAwarePointRecord.zeros(len(coord), header=header)
    points.x, points.y, points.z = xyz.T
    points.malibu_class = labels
    classes = (
        PROVISIONAL[labels] if provisional else np.ones(len(coord), dtype=np.uint8)
    )
    if elevation is not None:
        classes[GROUND_COVER[labels] & (elevation >= -0.25) & (elevation <= 0.25)] = 2
    points.classification = classes
    return points


def convert(tile: Path, output: Path, provisional_classes: bool = False) -> int:
    """Write one tile without loading the complete MALiBU3D dataset."""
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    if output.suffix.lower() != ".las":
        raise ValueError("Output must use the .las extension")
    coord = _load(tile / "coord.npy")
    translation = _load(tile / "coord_translation.npy")
    labels = _load(tile / "segment.npy")
    if coord.ndim != 2 or coord.shape[1] != 3 or coord.shape[0] == 0:
        raise ValueError("coord.npy must have shape (N, 3) with N > 0")
    if translation.shape != (3,) or not np.isfinite(translation).all():
        raise ValueError("coord_translation.npy must contain three finite numbers")
    if labels.shape != (len(coord),) or not np.issubdtype(labels.dtype, np.integer):
        raise ValueError("segment.npy must contain N integer class labels")
    elevation = None
    if provisional_classes and (tile / "elevation.npy").exists():
        elevation = _load(tile / "elevation.npy")
        if elevation.shape != (len(coord),):
            raise ValueError("elevation.npy must contain N values")

    header = laspy.LasHeader(point_format=3, version="1.2")
    header.scales = np.array([0.001, 0.001, 0.001])
    header.offsets = np.floor(translation.astype(np.float64))
    header.add_crs(CRS.from_epsg(2154))
    header.add_extra_dim(laspy.ExtraBytesParams(name="malibu_class", type=np.uint8))
    output.parent.mkdir(parents=True, exist_ok=True)
    # Publish only a complete file. link() fails if another writer got there first.
    with NamedTemporaryFile(dir=output.parent, suffix=".tmp") as tmp:
        with laspy.open(tmp.file, mode="w", header=header, closefd=False) as writer:
            for start in range(0, len(coord), CHUNK_SIZE):
                batch = slice(start, start + CHUNK_SIZE)
                writer.write_points(
                    _points(
                        header,
                        coord[batch],
                        translation,
                        labels[batch],
                        provisional_classes,
                        None if elevation is None else elevation[batch],
                    )
                )
        tmp.flush()
        os.fsync(tmp.fileno())
        os.link(tmp.name, output)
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
