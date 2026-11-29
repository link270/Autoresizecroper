## Automatic crop and resizer tool with stiching abilities

The script searches a folder and its subfolders for `.jpg`, `.jpeg`, `.png`, and `.tif` images. It takes the largest centered square from each photo, resizes it to 225 × 225 pixels, and shuffles the tiles into a collage.

### Run with Python 3.15

Install Pillow, then run the script with a source folder and an existing output folder.

```sh
python -m pip install Pillow
python auto-recr.py "photos" "output"
```

The script reports unreadable images by filename and continues with the remaining photos. If the source folder contains no usable images, it exits with an error and leaves the output folder untouched.


#### There is additional capabilitied to then stitch all the images together into a larger square image 

* The collage uses the smallest square grid that fits all the photos. Unused cells are black.

* The collage is saved as `Patchwork.jpeg` in the output folder. If that name is taken, the script tries `Patchwork_1.jpeg`, `Patchwork_2.jpeg`, and so on.

// TODO:

* Implement more options for user input and customizability.

* Add better error handeling and features.

* Allow for different patterns to be stiched together, allowing for different image sizes and styles.

* Give the ability to overlay a single large image over the top of the smaller ones, creating a large image out of smaller images.
