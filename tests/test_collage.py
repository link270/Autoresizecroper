import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image


SCRIPT = Path(__file__).resolve().parents[1] / "auto-recr.py"


class CollageTests(unittest.TestCase):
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
