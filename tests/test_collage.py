import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image


SCRIPT = Path(__file__).resolve().parents[1] / "auto-recr.py"


class CollageTests(unittest.TestCase):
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
