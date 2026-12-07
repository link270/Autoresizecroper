"""Color-matched photo placement and hybrid-image blending."""

import math

import numpy as np
from PIL import Image, ImageCms, ImageFilter, ImageOps
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def grid_boxes(count, aspect, tile_size):
    """Fill every row, distributing extra photos one per row."""
    # For extreme panoramas, limit the crop of a single photo to roughly 2:1.
    aspect = min(2 * count, max(0.5 / count, aspect))
    rows = min(count, max(1, round(math.sqrt(count / aspect))))
    columns, extra = divmod(count, rows)
    height = round(tile_size * math.sqrt(count / aspect))
    width = round(tile_size * math.sqrt(count * aspect))
    boxes = []
    for row in range(rows):
        n = columns + (row < extra)
        for col in range(n):
            boxes.append((col * width // n, row * height // rows,
                          (col + 1) * width // n, (row + 1) * height // rows))
    return (width, height), boxes


def color_features(image, transform):
    """Describe overall color and the arrangement of light and color in four quadrants."""
    swatch = image.resize((2, 2), Image.Resampling.BOX)
    lab = ImageCms.applyTransform(swatch, transform)
    values = np.array([lab.getpixel((x, y)) for y in range(2) for x in range(2)],
                      dtype=float)
    # Pillow maps L* (0..100) to a byte. The a* and b* offsets cancel in distances.
    values[:, 0] *= 100 / 255
    return (0.5 * values + 0.5 * values.mean(axis=0)).ravel()


def match_tiles(tiles, target, boxes):
    transform = ImageCms.buildTransform(ImageCms.createProfile("sRGB"),
                                        ImageCms.createProfile("LAB"), "RGB", "LAB")
    regions = [color_features(target.crop(box), transform) for box in boxes]
    photos = [color_features(tile, transform) for tile in tiles]
    costs = cdist(regions, photos, metric="sqeuclidean")
    _, order = linear_sum_assignment(costs)
    return order


def make_mosaic(tiles, master, *, subtle_tiles=False):
    """Combine a low-pass master with the signed high-pass detail of each tile."""
    tile_size = tiles[0].width
    size, boxes = grid_boxes(len(tiles), master.width / master.height, tile_size)
    target = ImageOps.fit(master, size, method=Image.Resampling.LANCZOS)
    order = match_tiles(tiles, target, boxes)

    # Scale filter widths with the tiles. Filtering the master across cell boundaries
    # preserves continuous shapes. Filtering each photo separately avoids seam halos.
    master_blur = tile_size / 64 if subtle_tiles else tile_size / 22
    result = target.filter(ImageFilter.GaussianBlur(master_blur))
    del target
    for box, index in zip(boxes, order):
        cell_size = (box[2] - box[0], box[3] - box[1])
        photo = ImageOps.fit(tiles[index], cell_size, method=Image.Resampling.LANCZOS)
        smooth = photo.filter(ImageFilter.GaussianBlur(tile_size / 12))
        detail = np.asarray(photo, dtype=np.int16) - np.asarray(smooth)
        broad_color = np.asarray(result.crop(box))
        if subtle_tiles:
            # Keep more tile shading than tile color, so skin tones follow the master.
            luma = detail @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
            overlay = 0.40 * luma[:, :, None] + 0.08 * (detail - luma[:, :, None])
        else:
            overlay = 0.70 * detail
        pixels = np.clip(broad_color + overlay, 0, 255).astype(np.uint8)
        result.paste(Image.fromarray(pixels), box)
    return result
