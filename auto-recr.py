#!/usr/bin/env python3

###
# Author: Mitch Shelton (Link270)
# Useage: python auto-recr.py {PATH-TO-SOURCE} {PATH-TO-DESTINATION}
###

import argparse
import sys
import os
import math
from PIL import Image, ImageOps
from random import shuffle

HEIF_EXTENSIONS = (".heic", ".heif")
PHOTO_EXTENSIONS = (".png", ".jpg", ".jpeg", ".tif") + HEIF_EXTENSIONS

def open_photo(path):
	if path.lower().endswith(HEIF_EXTENSIONS):
		try:
			from pillow_heif import HeifImagePlugin  # Registers HEIF with Pillow on import.
		except ModuleNotFoundError as error:
			if error.name != "pillow_heif":
				raise
			raise OSError("HEIC support requires: python -m pip install pillow-heif") from error
	return Image.open(path)

def generate_file_names(fnpat, rootdir):
	def report_error(error):
		print(f"Skipping folder: {error}", file=sys.stderr)

	for dirpath, dirnames, filenames in os.walk(rootdir, onerror=report_error):
		for filename in filenames:
			if filename.lower().endswith(fnpat):
				yield os.path.join(dirpath, filename)

def crop(img):
	side = min(img.size)
	left = (img.width - side) // 2
	top = (img.height - side) // 2
	return img.crop((left, top, left + side, top + side))

def resize(img, size):
	return img.resize((size,size), resample=Image.Resampling.LANCZOS)

def stitch(imlist):
	side = math.ceil(math.sqrt(len(imlist)))
	imgWidth = imlist[0].size[0]
	imgHeight = imlist[0].size[1]
	new_im = Image.new('RGB', (side * imgWidth, side * imgHeight))
	for i, img in enumerate(imlist):
		row, col = divmod(i, side)
		new_im.paste(img, (col * imgWidth, row * imgHeight))
	return new_im

def save_collage(img, destination):
	i = 0
	while True:
		name = 'Patchwork.jpeg' if i == 0 else f'Patchwork_{i}.jpeg'
		path = os.path.join(destination, name)
		try:
			output = open(path, 'xb')
		except FileExistsError:
			i += 1
			continue
		try:
			with output:
				img.save(output, 'JPEG', quality=95, dpi=(300, 300))
		except OSError:
			os.remove(path)
			raise
		return

if __name__ == '__main__':
	parser = argparse.ArgumentParser(description="Make a shuffled collage or a color-matched photo mosaic.")
	parser.add_argument("source", help="folder containing photos")
	parser.add_argument("destination", help="existing folder for the collage")
	parser.add_argument("--main-image", help="photo to recreate with the smaller images")
	parser.add_argument("--subtle-tiles", action="store_true", help="favor the main image's colors and soften tile contrast")
	args = parser.parse_args()
	if args.subtle_tiles and not args.main_image:
		parser.error("--subtle-tiles requires --main-image")
	if not os.path.isdir(args.source):
		parser.error(f"Source folder does not exist or is not a directory: {args.source}")
	if not os.path.isdir(args.destination):
		parser.error(f"Output folder does not exist or is not a directory: {args.destination}")

	master = None
	if args.main_image:
		try:
			from mosaic import make_mosaic
		except ModuleNotFoundError as error:
			if error.name not in {"numpy", "scipy"}:
				raise
			sys.exit("Main-image mode needs NumPy and SciPy. Run: python -m pip install numpy scipy")
		try:
			with open_photo(args.main_image) as img:
				master = ImageOps.exif_transpose(img).convert("RGB")
		except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
			sys.exit(f"Could not read main image {args.main_image}: {error}")

	imlist = []
	mod = 1 #Editing this number will increse or decrese the size of your images.
	size = (225 * mod)
	files = list(generate_file_names(PHOTO_EXTENSIONS, args.source))
	if master is not None:
		main_path = os.path.normcase(os.path.realpath(args.main_image))
		files = sorted(fn for fn in files if os.path.normcase(os.path.realpath(fn)) != main_path)
	for progress, fn in enumerate(files, start=1):
		try:
			with open_photo(fn) as img:
				if master is not None or img.format == "HEIF":
					img = ImageOps.exif_transpose(img).convert("RGB")
				imlist.append(resize(crop(img), size))
		except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
			print(f"Skipping {fn}: {error}", file=sys.stderr)
		if progress%10 == 0:
			percentage = (progress / len(files)) * 100
			print("Progress: " + str(int(percentage)) + "%")
	if not imlist:
		sys.exit(f"No usable images found in {args.source}")
	print("Progress: 100% -stitching photos together now.")
	if master is None:
		shuffle(imlist)
		collage = stitch(imlist)
	else:
		collage = make_mosaic(imlist, master, subtle_tiles=args.subtle_tiles)
	try:
		save_collage(collage, args.destination)
	except OSError as error:
		sys.exit(f"Could not save collage in {args.destination}: {error}")
