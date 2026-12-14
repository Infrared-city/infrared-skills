"""Run from this directory with python -m unittest."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import laspy
import numpy as np

import to_las


class TestTile(unittest.TestCase):
    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tile = Path(tmp.name)
        self.output = self.tile / "out" / "tile.las"
        self.coord = np.array(
            [[-10.42, 0.05, 0.01], [0.125, -0.33, -0.1], [1, 0, 3], [0, 0, 0]],
            dtype=np.float32,
        )
        self.origin = np.array([939519.23, 6229093.23, 7.25])
        self.labels = np.array([0, 2, 10, 15], dtype=np.uint8)
        np.save(self.tile / "coord.npy", self.coord)
        np.save(self.tile / "coord_translation.npy", self.origin)
        np.save(self.tile / "segment.npy", self.labels)
        chunk = patch.object(to_las, "CHUNK_SIZE", 3)
        chunk.start()
        self.addCleanup(chunk.stop)

    def test_round_trip(self) -> None:
        self.assertEqual(to_las.convert(self.tile, self.output), 4)
        las = laspy.read(self.output)
        self.assertEqual(las.header.parse_crs().to_epsg(), 2154)
        expected = self.coord.astype(np.float64) + self.origin
        np.testing.assert_allclose(las.xyz, expected, rtol=0, atol=0.000501)
        np.testing.assert_array_equal(las.malibu_class, self.labels)
        np.testing.assert_array_equal(las.classification, [1, 1, 1, 1])

    def test_provisional_classes(self) -> None:
        for index, (height, ground) in enumerate(
            [(None, 1), (np.nan, 1), (-0.25, 2), (0.25, 2), (0.251, 1)]
        ):
            with self.subTest(height=height):
                if height is not None:
                    np.save(self.tile / "elevation.npy", [0, height, 0, 0])
                output = self.tile / f"{index}.las"
                to_las.convert(self.tile, output, provisional_classes=True)
                las = laspy.read(output)
                np.testing.assert_array_equal(las.classification, [6, ground, 5, 1])
                np.testing.assert_array_equal(las.malibu_class, self.labels)

    def test_invalid_last_batch_leaves_no_file(self) -> None:
        for name, array, value in [
            ("segment", self.labels, 16),
            ("coord", self.coord, np.inf),
        ]:
            with self.subTest(name=name):
                path = self.tile / f"{name}.npy"
                bad = array.copy()
                bad[-1] = value
                np.save(path, bad)
                with self.assertRaises(ValueError):
                    to_las.convert(self.tile, self.output)
                self.assertEqual(list(self.output.parent.iterdir()), [])
                np.save(path, array)

    def test_existing_file_is_safe(self) -> None:
        self.output.parent.mkdir()
        self.output.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            to_las.convert(self.tile, self.output)
        self.assertEqual(self.output.read_bytes(), b"existing")
