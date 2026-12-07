import runpy
from importlib.util import find_spec
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image


SCRIPT = Path(__file__).resolve().parents[1] / "auto-recr.py"


class CollageTests(unittest.TestCase):
    def test_subtle_tiles_reduces_color_cast_and_keeps_detail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "tiles"
            source.mkdir()
            tile = Image.new("RGB", (225, 225), (165, 65, 35))
            tile.paste((65, 200, 190), (112, 0, 225, 225))
            tile.save(source / "tile.png")
            master = root / "master.png"
            Image.new("RGB", tile.size, "gray").save(master)
            command = [sys.executable, SCRIPT, source, root, "--main-image", master]
            for flags in ([], ["--subtle-tiles"]):
                subprocess.run(command + flags, check=True, capture_output=True)
            with Image.open(root / "Patchwork.jpeg") as current, Image.open(root / "Patchwork_1.jpeg") as subtle:
                plain = current.getpixel((105, 100))
                muted = subtle.getpixel((105, 100))
                self.assertLess(max(muted) - min(muted), (max(plain) - min(plain)) / 3)
                luma = subtle.convert("L")
                self.assertGreater(luma.getpixel((119, 100)) - luma.getpixel((105, 100)), 5)

    @unittest.skipUnless(find_spec("pillow_heif"), "optional HEIC decoder is not installed")
    def test_heic_tile_and_heif_master(self):
        from pillow_heif import register_heif_opener

        register_heif_opener()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "photos"
            source.mkdir()
            Image.new("RGB", (96, 64), "red").save(source / "tile.HEIC", format="HEIF")
            master = root / "main.heif"
            Image.new("RGB", (64, 64), "blue").save(master, format="HEIF")
            command = [sys.executable, SCRIPT, source, root]
            for args, name, channel in [
                ([], "Patchwork.jpeg", 0),
                (["--main-image", master], "Patchwork_1.jpeg", 2),
            ]:
                subprocess.run(command + args, check=True, capture_output=True)
                with Image.open(root / name) as result:
                    self.assertEqual(result.size, (225, 225))
                    self.assertGreater(result.getpixel((112, 112))[channel], 240)

    def test_matching_preserves_quadrant_layout_and_uses_each_tile_once(self):
        from mosaic import match_tiles

        left = Image.new("RGB", (20, 20), "red")
        left.paste("blue", (10, 0, 20, 20))
        right = left.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        target = Image.new("RGB", (40, 20))
        target.paste(right)
        target.paste(left, (20, 0))
        order = match_tiles([left, right], target, [(0, 0, 20, 20), (20, 0, 40, 20)])
        self.assertEqual(list(order), [1, 0])

    def test_mosaic_grid_covers_every_pixel(self):
        from mosaic import grid_boxes

        for count, aspect in [(1, 1), (7, 0.65), (13, 1.5), (3, 50)]:
            size, boxes = grid_boxes(count, aspect, 40)
            self.assertEqual(len(boxes), count)
            mask = Image.new("L", size)
            area = 0
            for left, top, right, bottom in boxes:
                mask.paste(255, (left, top, right, bottom))
                area += (right - left) * (bottom - top)
            self.assertEqual(mask.getextrema(), (255, 255))
            self.assertEqual(area, size[0] * size[1])

    def test_main_image_cli_keeps_broad_color_and_signed_tile_detail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "photos"
            source.mkdir()
            tile = Image.new("L", (225, 225), 70)
            tile.paste(190, (112, 0, 225, 225))
            tile.save(source / "tile.png")
            master = source / "main.png"
            Image.new("RGB", (60, 60), (100, 145, 90)).save(master)
            command = [sys.executable, SCRIPT, source, root, "--main-image", master]
            subprocess.run(command, check=True, capture_output=True)
            with Image.open(root / "Patchwork.jpeg") as result:
                # One source tile: the nested main image must not count as a second.
                self.assertEqual(result.size, (225, 225))
                for expected, actual in zip((100, 145, 90), result.getpixel((10, 100))):
                    self.assertAlmostEqual(expected, actual, delta=3)
                self.assertLess(result.getpixel((105, 100))[0], 95)
                self.assertGreater(result.getpixel((120, 100))[0], 105)
            master.write_bytes(b"bad image")
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("Could not read main image", failed.stderr)
            self.assertFalse((root / "Patchwork_1.jpeg").exists())

    def test_crop_keeps_largest_centered_square(self):
        crop = runpy.run_path(str(SCRIPT))["crop"]
        for width, height in [(199, 199), (12, 5), (5, 12), (1, 1)]:
            with self.subTest(size=(width, height)):
                side = min(width, height)
                left, top = (width - side) // 2, (height - side) // 2
                img = Image.new("RGB", (width, height))
                img.putpixel((left, top), (255, 0, 0))
                result = crop(img)
                self.assertEqual(result.size, (side, side))
                self.assertEqual(result.getpixel((0, 0)), (255, 0, 0))

    def test_bad_files_are_reported_and_good_files_survive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "photos"
            source.mkdir()
            command = [sys.executable, SCRIPT, source, root]
            (source / "broken.jpg").write_bytes(b"invalid image")
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("broken.jpg", failed.stderr)
            self.assertIn("No usable images", failed.stderr)
            self.assertFalse((root / "Patchwork.jpeg").exists())

            Image.new("RGB", (9, 17), "white").save(source / "small.png")
            mixed = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertIn("broken.jpg", mixed.stderr)
            with Image.open(root / "Patchwork.jpeg") as collage:
                self.assertEqual(collage.size, (225, 225))
                self.assertEqual(collage.getpixel((112, 112)), (255, 255, 255))

    def test_invalid_arguments_and_empty_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            missing = root / "missing"
            for args, message in [
                ([], "usage:"),
                ([missing, root], "Source folder"),
                ([root, missing], "Output folder"),
                ([root, root], "No usable images"),
            ]:
                with self.subTest(args=args):
                    result = subprocess.run([sys.executable, SCRIPT, *args],
                                            capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(message, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
            self.assertFalse((root / "Patchwork.jpeg").exists())

    def test_repeat_runs_in_separate_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "photos"
            destination = root / "output"
            source.mkdir()
            destination.mkdir()
            (root / "Patchwork.jpeg").write_bytes(b"unrelated")
            for color in ("red", "green", "blue"):
                Image.new("RGB", (100, 100), color).save(source / f"{color}.png")

            command = [sys.executable, SCRIPT, source, destination]
            subprocess.run(command, cwd=root, check=True, capture_output=True)
            first = destination / "Patchwork.jpeg"
            original = first.read_bytes()
            subprocess.run(command, cwd=root, check=True, capture_output=True)
            self.assertEqual(first.read_bytes(), original)
            with Image.open(destination / "Patchwork_1.jpeg") as collage:
                self.assertEqual(collage.size, (450, 450))
                self.assertEqual(collage.getpixel((337, 337)), (0, 0, 0))

    def test_grid_beyond_old_limit(self):
        stitch = runpy.run_path(str(SCRIPT))["stitch"]
        white = Image.new("RGB", (1, 1), "white")
        red = Image.new("RGB", (1, 1), "red")
        collage = stitch([white] * 1369 + [red])
        self.assertEqual(collage.size, (38, 38))
        self.assertEqual(collage.getpixel((1369 % 38, 1369 // 38)), (255, 0, 0))
