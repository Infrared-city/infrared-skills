# Convert a MALiBU3D tile to LAS

Use [to_las.py](to_las.py) to prepare a point cloud for a reconstruction
tool. It runs locally without an API key. To make SDK inputs from the
points, see [LiDAR to site geometry](../../../plugins/infrared/skills/use-infrared/references/recipes/lidar.md).

## Convert one tile

Use Python 3.11 or later. Get one extracted tile from the
[MALiBU3D sample](https://huggingface.co/datasets/LouisGeist/MALiBU3D/tree/main/toy).
Keep `coord.npy`, `coord_translation.npy` and `segment.npy` from the same
tile together in a folder. From this script directory, run the commands
below with your input folder and a new output path.

```sh
python -m pip install numpy laspy pyproj
python to_las.py /path/to/tile /path/to/output.las
```

The script reads points in batches. It restores the survey coordinates
in double precision and writes Lambert-93 (EPSG:2154) with a 1 mm step.
It uses a hard link to save the complete file without replacing an
existing file. Choose an output folder that supports hard links.

## Check the output

Open the LAS file in your reconstruction tool. Check that the points
match the source in plan and in section. If all points show as
unclassified (LAS class 1), select the extra field `malibu_class`.
It holds the original land cover labels. These labels do not identify
individual buildings or trees. The script omits colour and intensity.

Run `python -m unittest` in this directory to check the converter with
small test arrays. The tests need no download.

Keep the source attribution with the data. See the
[MALiBU3D licence and attribution](https://huggingface.co/datasets/LouisGeist/MALiBU3D#licence-and-attribution).
