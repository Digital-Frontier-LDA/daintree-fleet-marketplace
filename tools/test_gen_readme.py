"""The committed README, art and tiles are exactly what gen_readme.py makes, and keep its rulings.

    python3 -m unittest tools/test_gen_readme.py

Generates into a temporary directory that holds only the generator and its inputs (catalog.json,
agents/src/), with HOME pointing there too, so it passes only if the repo alone is enough.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def outputs(root):
    """{path: bytes} of README.md and every file directly in art/ and agents/."""
    paths = [root / "README.md", *(p for d in ("art", "agents") for p in (root / d).iterdir() if p.is_file())]
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in paths}


class GeneratedFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="gen_readme_")
        cls.addClassCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name).resolve()
        (root / "tools").mkdir()
        shutil.copy(ROOT / "tools" / "gen_readme.py", root / "tools")
        shutil.copy(ROOT / "catalog.json", root)
        shutil.copytree(ROOT / "agents" / "src", root / "agents" / "src")
        run = subprocess.run([sys.executable, "-I", str(root / "tools" / "gen_readme.py")], cwd=root,
                             env={**os.environ, "HOME": str(root)}, capture_output=True, text=True)
        if run.returncode:
            raise AssertionError("gen_readme.py failed:\n" + run.stdout + run.stderr)
        cls.fresh = outputs(root)
        cls.committed = outputs(ROOT)
        cls.readme = cls.committed["README.md"].decode("utf-8")
        cls.text = {p: b.decode("utf-8").lower() for p, b in cls.committed.items()}
        cls.entries = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))["entries"]
        cls.rows = [line for line in cls.readme.splitlines() if line.startswith("| ![](./agents/")]

    def test_committed_files_are_a_fresh_generation(self):
        self.assertEqual(sorted(self.committed), sorted(self.fresh))
        for path, blob in self.fresh.items():
            self.assertTrue(self.committed[path] == blob, f"{path} differs: run tools/gen_readme.py")

    def test_vendored_files_match_the_manifest(self):
        src = ROOT / "agents" / "src"
        sources = json.loads((src / "sources.json").read_text(encoding="utf-8"))
        listed = {f"{d}/{name}": f["sha256"] for d, s in sources.items() for name, f in s["files"].items()}
        found = {p.relative_to(src).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in src.glob("*/*")}
        self.assertEqual(found, listed)
        for e in self.entries:
            self.assertEqual(sources[e["id"].split(".", 1)[1]]["archiveSha256"], e["sha256"], e["id"])

    def test_no_maintainers_section(self):
        self.assertNotIn("for " + "maintainers", self.text["README.md"])
        self.assertNotIn("maintainers.md", self.text["README.md"])

    def test_no_tools_commands(self):
        self.assertNotIn("tools/", self.text["README.md"])

    def test_no_gateway_hostname_or_label_in_any_generated_file(self):
        for path, text in self.text.items():
            for word in ("api." + "flynn", "so" + "on", "feat" + "ured"):  # split: this file is scanned for them too
                self.assertNotIn(word, path + text, path)

    def test_flynn_code_is_first(self):
        self.assertIn("[**Flynn Code**]", self.rows[0])
        self.assertIn('aria-label="Flynn Code, ', self.committed["art/hero.svg"].decode("utf-8"))

    def test_counts_only_what_the_catalog_has(self):
        n = len(self.entries)
        listed = any(e["id"] == "digitalfrontier.flynn" for e in self.entries)
        claim = "in the catalog" + ("" if listed else ", plus Flynn Code")
        self.assertIn(f"**{n} agent CLIs {claim}.**", self.readme)
        self.assertIn(f"{n} coding agents {claim}.", self.committed["art/hero.svg"].decode("utf-8"))
        self.assertEqual(len(self.rows), n if listed else n + 1)
        self.assertEqual("Its catalog entry arrives with its first plugin release." in self.rows[0], not listed)
        for e in self.entries:
            self.assertEqual(sum(e["url"] in row for row in self.rows), 1, e["id"])

    def test_images_are_self_contained_svg(self):
        self.assertNotIn(".png", self.text["README.md"])
        for path, text in self.text.items():
            if path != "README.md":
                self.assertTrue(path.endswith(".svg"), path)
                for word in ("<image", "href=", "data:", "<script"):
                    self.assertNotIn(word, text, path)


if __name__ == "__main__":
    unittest.main()
