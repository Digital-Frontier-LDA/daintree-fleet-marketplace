"""The committed art/social-preview.png is exactly what gen_social_preview.py makes from catalog.json.

    python3 -m unittest tools/test_gen_social_preview.py

Like test_gen_readme.py, it generates in a temporary directory that holds only the generator and its inputs.
"""
import importlib.util
import json
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PNG = "art/social-preview.png"


def load(root):
    """gen_social_preview.py, and the gen_readme.py beside it, from another copy of the repo."""
    sys.modules.pop("gen_readme", None)
    spec = importlib.util.spec_from_file_location("gen_social_preview", root / "tools" / "gen_social_preview.py")
    gen = importlib.util.module_from_spec(spec)
    path = list(sys.path)
    try:
        spec.loader.exec_module(gen)
    finally:
        sys.path[:] = path
    return gen


def crop(rows, x, y, w, h):
    return [bytes(row[3 * x:3 * (x + w)]) for row in rows[y:y + h]]


class SocialPreview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="gen_social_preview_")
        cls.addClassCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name).resolve()
        (root / "tools").mkdir()
        for name in ("gen_readme.py", "gen_social_preview.py"):
            shutil.copy(ROOT / "tools" / name, root / "tools")
        shutil.copy(ROOT / "catalog.json", root)
        for d in ("agents/src", "art/src"):
            shutil.copytree(ROOT / d, root / d)
        run = subprocess.run([sys.executable, "-I", str(root / "tools" / "gen_social_preview.py")], cwd=root,
                             env={**os.environ, "HOME": str(root)}, capture_output=True, text=True)
        if run.returncode:
            raise AssertionError("gen_social_preview.py failed:\n" + run.stdout + run.stderr)
        cls.fresh = (root / PNG).read_bytes()
        cls.committed = (ROOT / PNG).read_bytes()
        cls.gen = load(ROOT)
        cls.width, cls.height, cls.rows = cls.gen.png_pixels(cls.committed)
        cls.entries = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))["entries"]

    def test_the_committed_image_is_a_fresh_generation(self):
        self.assertTrue(self.committed == self.fresh, f"{PNG} differs: run tools/gen_social_preview.py")

    def test_size_and_dimensions(self):
        self.assertEqual((self.width, self.height), (1280, 640))
        self.assertEqual(struct.unpack_from(">LL", self.committed, 16), (1280, 640))
        self.assertLess(len(self.committed), 1_000_000)

    def test_everything_is_inside_the_safe_area(self):
        blank = bytes((13, 13, 13))
        for y, row in enumerate(self.rows):
            if 40 <= y < 600:
                row = row[:3 * 40] + row[-3 * 40:]
            self.assertEqual(row, blank * (len(row) // 3), f"row {y}")

    def test_the_count_is_the_catalogs(self):
        """The line is redrawn from the text spelled out here, and compared with the committed pixels."""
        def line(n):
            img = self.gen.Image()
            font = self.gen.Font(self.gen.SRC_DIR / "Inter-Regular-ascii.ttf")
            text = f"{n} coding-agent plugins for Daintree, one click to install"
            img.paint(font.text(text, 80, 418, 37, -1)[0], "#36CE94")
            return crop(img.rows, 40, 380, 1200, 50)
        n = len(self.entries)
        self.assertEqual(crop(self.rows, 40, 380, 1200, 50), line(n))
        self.assertNotEqual(line(n), line(n + 1))

    def test_every_icon_is_there_in_catalog_order(self):
        ids = [e["id"].split(".", 1)[1] for e in self.entries]
        self.assertEqual(ids[0], "flynn")
        agents = self.gen.readme.load_agents()
        lefts, size = self.gen.tiles(len(ids))
        seen = set()
        for d, x in zip(ids, lefts, strict=True):
            img = self.gen.Image()
            self.gen.draw_tile(img, agents[d], x, size)
            tile = crop(img.rows, x, 493, size, 62)
            self.assertEqual(crop(self.rows, x, 493, size, 62), tile, d)
            seen.add(b"".join(tile))
        self.assertEqual(len(seen), len(ids))   # no two alike, so a swap cannot pass
        self.assertEqual(crop(self.rows, lefts[-1] + size, 493, 1280 - lefts[-1] - size, 62),
                         [bytes((13, 13, 13)) * (1280 - lefts[-1] - size)] * 62)

    def test_more_plugins_still_fit(self):
        for n in range(1, 41):
            lefts, size = self.gen.tiles(n)
            self.assertLessEqual(lefts[-1] + size, 1200, n)
            self.assertTrue(all(b - a > size for a, b in zip(lefts, lefts[1:])), n)

    def test_an_icon_it_cannot_draw_stops_it(self):
        svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9">%s</svg>'
        for body in ('<text>x</text>', '<path d="M0 0h9v9z" opacity=".5"/>', '<path d="M0 0h9v9z" filter="url(#f)"/>',
                     '<path d="M0 0h9v"/>', '<g mask="url(#gone)"/>'):
            with self.subTest(body), self.assertRaisesRegex(SystemExit, "^x: the icon has "):
                self.gen.Icon({"domain": "x", "icon": svg % body}).draw(0, 0, 9)

    def test_shapes_cover_the_right_area(self):
        svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">%s</svg>'
        for body, area in (
                ('<rect width="50" height="50"/>', 2500),
                ('<circle cx="50" cy="50" r="40"/>', 5026.5),
                ('<path d="M10 50a40 40 0 1 1 80 0a40 40 0 1 1-80 0z"/>', 5026.5),
                ('<path d="M10 50a40 40 0 0180 0z"/>', 2513.3),   # flags without a space after them
                ('<path d="M0 0H60V60H0zM20 20H40V40H20z" fill-rule="evenodd"/>', 3200),
                ('<path d="M0 0H60V60H0zM20 20H40V40H20z"/>', 3600),
                ('<path d="M20 20H80V80H20z" fill="none" stroke="red" stroke-width="10"/>', 2400),   # mitered
                ('<path d="M20 50H80" stroke="red" stroke-width="20" stroke-linecap="round"/>', 1514.2),
                ('<g transform="translate(10 10) scale(2)"><path d="M0 0h10v10h-10z"/></g>', 400)):
            with self.subTest(body):
                shape = self.gen.Icon({"domain": "x", "icon": svg % body}).draw(0, 0, 100)
                self.assertAlmostEqual(sum(b.bit_count() for b in shape.values()) / 256, area, delta=area * .01)

    def test_deflate_is_valid(self):
        runs = b"".join(bytes([n % 251]) * n for n in range(1, 700)) + bytes(range(256))
        self.assertEqual(zlib.decompress(self.gen.deflate(runs), -15), runs)


if __name__ == "__main__":
    unittest.main()
