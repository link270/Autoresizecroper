## Automatic crop and resizer tool with stiching abilities

#### This tool is designed to take a folder containing different images, cropping them to the same aspect ration then resizing them to the same size squares

### Run with Python 3.15

Install Pillow, then run the script with a source folder and an existing output folder.

```sh
python -m pip install Pillow
python auto-recr.py "photos" "output"
```

Limitations:
* Will only work with .jpg and .png without some editing
* Will only make squares of a resolution divisible by 100X100 pixels at the moment.
* Doesn't currently have the ability to specify any details regarding the images.


#### There is additional capabilitied to then stitch all the images together into a larger square image 

* The collage uses the smallest square grid that fits all the photos. Unused cells are black.

* The collage is saved as `Patchwork.jpeg` in the output folder. If that name is taken, the script tries `Patchwork_1.jpeg`, `Patchwork_2.jpeg`, and so on.

// TODO:

* Implement more options for user input and customizability.

* Add better error handeling and features.

* Allow for different patterns to be stiched together, allowing for different image sizes and styles.

* Give the ability to overlay a single large image over the top of the smaller ones, creating a large image out of smaller images.
