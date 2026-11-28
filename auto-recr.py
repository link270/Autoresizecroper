#!/usr/bin/env python3

###
# Author: Mitch Shelton (Link270)
# Useage: python auto-recr.py {PATH-TO-SOURCE} {PATH-TO-DESTINATION}
###

import re
import sys
import os
import fnmatch
import math
from PIL import Image, ImageFilter
from random import shuffle

def generate_file_names(fnpat, rootdir):
	for dirpath, dirnames, filenames in os.walk(rootdir):
		for filename in filenames:
			if filename.lower().endswith(fnpat):
				yield os.path.join(dirpath, filename)

def crop(img):
	newSize = findNewSize(min(img.size))
	h_padding = (newSize - img.size[0]) // 2
	v_padding = (newSize - img.size[1]) // 2
	return img.crop((-h_padding, -v_padding, img.size[0]+h_padding, img.size[1]+v_padding))

def findNewSize(size):
	while size%100 != 0:
		size = size-1
	return size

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
	imlist = []
	progress = 0
	total = 0
	mod = 1 #Editing this number will increse or decrese the size of your images.
	size = (225 * mod)
	for fn in generate_file_names((".png", ".jpg", ".jpeg", ".tif"), sys.argv[1]):
		total += 1
	for fn in generate_file_names((".png", ".jpg", ".jpeg", ".tif"), sys.argv[1]):
		img = Image.open(fn)
		img = resize(crop(img), size)
		imlist.append(img)
		if progress%10 == 0:
			percentage = (progress / float(total)) * 100
			print("Progress: " + str(int(percentage)) + "%")
		progress = progress+1
	print("Progress: 100% -stitching photos together now.")
	shuffle(imlist)
	save_collage(stitch(imlist), sys.argv[2])
		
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
