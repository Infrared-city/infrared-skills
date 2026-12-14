# Prepare a MALiBU3D tile for LiDAR tools

`to_las.py` converts one extracted [MALiBU3D](https://huggingface.co/datasets/LouisGeist/MALiBU3D) tile to LAS. It preserves the original semantic labels in the `malibu_class` extra field. It restores the absolute coordinates in EPSG:2154 using float64 before writing at millimetre precision.

This is an input adapter, not an Infrared SDK importer. It does not create buildings, trees, a terrain mesh, or ground materials. You still need building footprints and a reconstruction tool, then an adapter to the [SDK geometry format](https://infrared.city/docs/sdk/). Do not use the semantic classes as a substitute for surveyed object instances.

## Run

Python 3.11 or later; install `numpy`, `laspy` and `pyproj`. Extract one tile from the source archive or use one tile from the dataset's `toy/` directory. Keep source data outside this repository. Do not download the full dataset to a small disk.

```sh
python to_las.py /path/to/extracted/tile /path/to/output.las
```

The tile must contain `coord.npy`, `coord_translation.npy` and `segment.npy`. The command does not overwrite an existing output. All LAS classification values default to 1 (unclassified): MALiBU3D's labels are land-cover semantics, not standard airborne survey classes.

For an experiment, `--provisional-classes` maps building labels to LAS class 6 and brushwood/deciduous/conifer labels to class 5. Where `elevation.npy` exists, land-cover points within 0.25 m of the derived ground are mapped to class 2. These are **heuristics**, not ground truth. Without `elevation.npy`, no ground points are labelled. Points with missing elevation retain their other provisional class or remain unclassified. Inspect the result against the input and obtain independent footprints and terrain; building labels do not identify individual buildings. Test how the chosen reconstruction tool reads LAS classes and extra fields.

The source data is licensed under the [French Open Licence 2.0](https://huggingface.co/datasets/LouisGeist/MALiBU3D); retain its attribution and check the licences of additional data and reconstruction tools. The output preserves semantic class IDs, not the original RGB or LiDAR intensity. Add those only when the downstream task needs them.

## File handling and checks

The converter reads at most 131,072 points per batch. It writes a temporary file in the output directory and creates a hard link to the completed file. Use a file system that supports hard links. If a batch fails, the converter removes the temporary file and leaves existing files unchanged.

Run `python -m unittest` in this directory to check coordinate precision, class mapping and file handling. The tests use small arrays and need no download.
