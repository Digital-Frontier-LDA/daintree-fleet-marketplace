"""The committed README, art and tiles are exactly what gen_readme.py makes, and keep its rulings.

    python3 -m unittest tools/test_gen_readme.py

Generates into a temporary directory that holds only the generator and its inputs (catalog.json,
agents/src/), with HOME pointing there too, so it passes only if the repo alone is enough.
"""
import email.message
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
import urllib.response
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent


PAGE = "https://digital-frontier-lda.github.io/daintree-harness-catalog/"
PAGE_SHOT = "art/catalog-page.png"   # a screenshot: committed, not generated
PREVIEW = "art/social-preview.png"   # made by gen_social_preview.py, which has its own test


def outputs(root):
    """{path: bytes} of README.md and every file directly in art/ and agents/ that gen_readme.py makes."""
    paths = [root / "README.md", *(p for d in ("art", "agents") for p in (root / d).iterdir()
                                   if p.is_file() and p not in (root / PAGE_SHOT, root / PREVIEW))]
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
        (root / "art").mkdir()
        (root / PAGE_SHOT).write_bytes(b"screenshot")
        (root / PREVIEW).write_bytes(b"preview")
        cls.root = root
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

    def test_starts_with_the_catalog_page(self):
        lines = self.readme.splitlines()
        self.assertTrue(lines[0].startswith("## [Browse and install"), lines[0])
        self.assertTrue(lines[0].endswith(f"]({PAGE})"), lines[0])
        shot = [line for line in lines[:6] if line.startswith("[![") and line.endswith(f"](./{PAGE_SHOT})]({PAGE})")]
        self.assertEqual(len(shot), 1, lines[:6])

    def test_page_screenshot_is_committed_and_survives_a_run(self):
        blob = (ROOT / PAGE_SHOT).read_bytes()
        self.assertEqual(blob[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(int.from_bytes(blob[16:20], "big"), 1400)
        self.assertLess(len(blob), 300_000)
        self.assertEqual((self.root / PAGE_SHOT).read_bytes(), b"screenshot")

    def test_social_preview_survives_a_run(self):
        self.assertEqual((self.root / PREVIEW).read_bytes(), b"preview")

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

    def test_faq_follows_the_agent_table(self):
        lines = self.readme.splitlines()
        self.assertEqual(lines.count("## FAQ"), 1)
        start = lines.index("## FAQ")
        self.assertGreater(start, lines.index(self.rows[-1]))
        end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("## "))
        faq = lines[start + 1:end]
        self.assertIn("### I installed the plugin. Why isn't the agent ready?", faq)
        self.assertIn("you also install the agent's own CLI", "\n".join(faq))
        self.assertIn(sum(line.startswith("### ") for line in faq), range(6, 9))
        self.assertNotIn("{", "\n".join(faq))   # an unfilled placeholder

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

    def test_images_are_self_contained_svg(self):   # but for the one screenshot
        self.assertEqual(self.text["README.md"].count(".png"), 1)
        for path, text in self.text.items():
            if path != "README.md":
                self.assertTrue(path.endswith(".svg"), path)
                for word in ("<image", "href=", "data:", "<script"):
                    self.assertNotIn(word, text, path)


class Downloads(unittest.TestCase):
    """--vendor downloads over https from GitHub only. No network: https is faked, sockets are blocked."""
    ASSET = "https://github.com/o/r/releases/download/v1/p.dntr"

    def vendor(self, url, redirect=None):
        """Run vendor() on one entry with this url and a sha256 nothing matches; return why it stopped."""
        spec = importlib.util.spec_from_file_location("gen_readme", ROOT / "tools" / "gen_readme.py")
        gen = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen)

        def https_open(handler, req):
            headers = email.message.Message()
            to = redirect if req.full_url == url else None
            if to:
                headers["Location"] = to
            r = urllib.response.addinfourl(io.BytesIO(b"payload"), headers, req.full_url, 302 if to else 200)
            r.msg = "Found" if to else "OK"
            return r

        with mock.patch.object(gen, "ENTRIES", {"x": {"url": url, "sha256": "0" * 64}}), \
                mock.patch.object(gen, "UNRELEASED", {}), \
                mock.patch.object(urllib.request.HTTPSHandler, "https_open", https_open), \
                mock.patch("socket.create_connection", side_effect=AssertionError("opened a connection")), \
                self.assertRaises(SystemExit) as stop:
            gen.vendor()
        return str(stop.exception)

    BAD = ("file:///etc/hosts", "http://github.com/o/r/p.dntr", "https://example.com/p.dntr",
           "https://github.com.example.com/p.dntr", "https://github.com@example.com/p.dntr")

    def test_refuses_other_schemes_and_hosts(self):
        for url in self.BAD:
            with self.subTest(url):
                self.assertIn("refusing to download", self.vendor(url))

    def test_refuses_a_redirect_to_another_scheme_or_host(self):
        for url in self.BAD:
            with self.subTest(url):
                self.assertIn("refusing to download", self.vendor(self.ASSET, redirect=url))

    def test_follows_the_release_asset_redirect(self):
        to = "https://release-assets.githubusercontent.com/p.dntr"
        self.assertIn("does not match the sha256", self.vendor(self.ASSET, redirect=to))   # so it was downloaded


if __name__ == "__main__":
    unittest.main()
