#!/usr/bin/env python3

###
# Author: Mitch Shelton (Link270)
# Useage: python auto-recr.py {PATH-TO-SOURCE} {PATH-TO-DESTINATION}
###

import argparse
import sys
import os
import fnmatch
import math
from PIL import Image, ImageFilter
from random import shuffle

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

#This section will resize and recrop all of the images then stitch them back together into one latger image containing all of the photos.
if __name__ == '__main__':
	parser = argparse.ArgumentParser(description="Make a shuffled photo collage.")
	parser.add_argument("source", help="folder containing photos")
	parser.add_argument("destination", help="existing folder for the collage")
	args = parser.parse_args()
	if not os.path.isdir(args.source):
		parser.error(f"Source folder does not exist or is not a directory: {args.source}")
	if not os.path.isdir(args.destination):
		parser.error(f"Output folder does not exist or is not a directory: {args.destination}")

	imlist = []
	mod = 1 #Editing this number will increse or decrese the size of your images.
	size = (225 * mod)
	files = list(generate_file_names((".png", ".jpg", ".jpeg", ".tif"), args.source))
	for progress, fn in enumerate(files, start=1):
		try:
			with Image.open(fn) as img:
				imlist.append(resize(crop(img), size))
		except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
			print(f"Skipping {fn}: {error}", file=sys.stderr)
		if progress%10 == 0:
			percentage = (progress / len(files)) * 100
			print("Progress: " + str(int(percentage)) + "%")
	if not imlist:
		sys.exit(f"No usable images found in {args.source}")
	print("Progress: 100% -stitching photos together now.")
	shuffle(imlist)
	try:
		save_collage(stitch(imlist), args.destination)
	except OSError as error:
		sys.exit(f"Could not save collage in {args.destination}: {error}")
		
#This section will resize and crop the images and save them to the provided folder with the provided filetype
#if __name__ == '__main__':
#	i=0
# 	for fn in generate_file_names("*.jpg" or "*.png", sys.argv[1]):
# 		size = 500
# 		img = Image.open(fn)
# 		img = resize(crop(img), size)
# 		img.save(sys.argv[2] + str(i) + '.' + 'jpeg', 'JPEG', quality = 95, dpi = (300,300))
# 		i = i+1
		#img2.save(sys.argv[2] + str(i) + '.' + sys.argv[3])
