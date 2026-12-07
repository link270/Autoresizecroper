# Photo collages and mosaics

The script searches a folder and its subfolders for `.jpg`, `.jpeg`, `.png`, `.tif`, `.heic`, and `.heif` images. It takes the largest centered square from each photo, resizes it to 225 × 225 pixels, and shuffles the tiles into a collage.

### Run with Python 3.15

Install Pillow, then run the script with a source folder and an existing output folder.

```sh
python -m pip install Pillow
python auto-recr.py "photos" "output"
```

The script reports unreadable images by filename and continues with the remaining photos. If the source folder contains no usable images, it exits with an error and leaves the output folder untouched.

For HEIC or HEIF photos, install the decoder with `python -m pip install pillow-heif`. Both source tiles and the main image can use these formats. The script decodes them in memory.


The shuffled collage uses the smallest square grid that fits all the photos. Unused cells are black. Both modes save `Patchwork.jpeg` in the output folder and try numbered names when it already exists.

## Recreate a main image

Install the two extra packages for color matching and pass a master photo to `--main-image`. For example, run this from the repository root with an existing `output` folder.

```sh
python -m pip install Pillow numpy scipy
python auto-recr.py samples/tiles output --main-image samples/masters/red-panda-portrait.jpg
```

Each source photo appears once. The mosaic follows the main image's proportions and varies the number of photos per row to fill the frame. Extreme panoramas are center-cropped to keep individual photos recognizable. A main image inside the source folder is excluded from the tiles.

Add `--subtle-tiles` to the main-image command for a wall portrait. It keeps the same tile placements, preserves sharper edges in the master, and reduces the tiles' color and contrast. Zoom in to see the smaller photos.

Placement uses a two-by-two color sample from each photo and each destination cell. It compares their average color and quadrant colors in CIELAB, then finds the one-to-one assignment with the lowest total squared distance.

The blend adapts the Gaussian filters from Oliva, Torralba, and Schyns. A softly blurred main image supplies broad shapes and color. Each tile supplies fine detail by subtracting a blurred copy of itself. Tile placement, filter widths, and detail strength are specific to this mosaic. View the whole frame at thumbnail size to see the main subject, then zoom to 100% to inspect the individual photos. [Hybrid Images, SIGGRAPH 2006](https://doi.org/10.1145/1179352.1141919)

Run the tests with `python -m unittest discover -s tests` after installing the three packages.
