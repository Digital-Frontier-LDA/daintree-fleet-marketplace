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
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
import urllib.response
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent


PAGE = "https://digital-frontier-lda.github.io/daintree-plugin-catalog/"
OLD_NAME = "daintree-" + "harness-catalog"   # split: this file is searched for it too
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

    def test_the_top_section_is_centered(self):
        # GitHub keeps align on a div; the blank lines inside it let the markdown render
        blocks = self.readme.split("\n\n")
        self.assertEqual(blocks[0], '<div align="center">')
        self.assertEqual(blocks[6], "</div>")
        # the screenshot links to the page; the facts of the old caption live in the sections below
        self.assertEqual(blocks[7], "## Add the catalog")
        self.assertNotIn("Browse and install", self.readme)
        self.assertEqual(self.readme.count("<div"), 1)

    def test_opens_with_name_description_badges_links_then_screenshot(self):
        name, about, badges, links, shot = self.readme.split("\n\n")[1:6]
        self.assertRegex(name, r"^# [^#\[!]+$")
        # a catalog for every kind of plugin, not only agent CLIs
        self.assertEqual(name, "# Daintree plugin catalog")
        self.assertNotIn("agent", about.lower())
        self.assertEqual(sum(line.startswith("# ") for line in self.readme.splitlines()), 1)
        self.assertNotRegex(about, r"^[#!\[]|\n")   # one line of prose
        self.assertEqual(re.findall(r"!\[([^\]]*)\]\(https://img\.shields\.io/badge/", badges),
                         [f"in the catalog: {len(self.entries)}", "Daintree: ≥ 0.54", "archives: sha256 pinned"])
        self.assertEqual(re.findall(r"\[([^\]]+)\]\(([^)]+)\)", links),
                         [("Catalog page", PAGE), ("Add the catalog", "#add-the-catalog"),
                          ("Agents", "#the-agents"), ("FAQ", "#faq")])
        self.assertTrue(shot.startswith("[![") and shot.endswith(f"](./{PAGE_SHOT})]({PAGE})"), shot)

    def test_sections_are_in_order_and_every_anchor_exists(self):
        lines = self.readme.splitlines()
        self.assertEqual([line for line in lines if line.startswith("## ")],
                         ["## Add the catalog", "## What you get", "## The agents", "## FAQ", "## Licence"])
        slugs = {re.sub(r"[^\w -]", "", line.lstrip("# ").lower()).replace(" ", "-")
                 for line in lines if line.startswith("#")}
        anchors = set(re.findall(r"\]\(#([^)]+)\)", self.readme))
        self.assertIn("faq", anchors)
        self.assertLessEqual(anchors, slugs)

    def test_the_catalog_is_mit_licensed_and_the_agent_marks_are_not(self):
        licence = (ROOT / "LICENSE").read_text()
        self.assertTrue(licence.startswith("MIT License\n\nCopyright (c) 2026 Digital Frontier, LDA\n"))
        self.assertIn("THE SOFTWARE IS PROVIDED \"AS IS\"", licence)
        section = self.readme.split("\n## Licence\n\n")[1]
        self.assertEqual(section, (
            "The catalog's own files are under the [MIT licence](LICENSE). The agent names and logos belong to"
            " their owners and are not covered by it.\n"))

    def test_the_16_logo_image_is_gone(self):
        self.assertNotIn("hero.svg", self.readme)
        self.assertFalse((ROOT / "art" / "hero.svg").exists())

    def test_the_safety_answer_is_whole_and_not_collapsed(self):
        self.assertNotIn("<details", self.readme)
        answer = self.readme.split("### Is the download safe?\n\n")[1].split("\n")[0]
        self.assertEqual(answer, (
            "Plugin archives are not signed, and Daintree does not verify who published them. Each entry in this"
            " catalog pins a sha256, and Daintree checks the download against it when you install from the catalog or"
            " the catalog page. Pasting a `.dntr` link into **Install from URL** skips that check. A match shows the"
            " file is the one listed here, not that its code is safe, so install only from sources you trust."
            " [Trust and capabilities](https://daintree.org/docs/plugins/trust-and-capabilities)"))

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
        faq = lines[start + 1:]   # the last section
        self.assertIn("### I installed the plugin. Why isn't the agent ready?", faq)
        self.assertIn("you also install the agent's own CLI", "\n".join(faq))
        self.assertIn(sum(line.startswith("### ") for line in faq), range(6, 9))
        self.assertNotIn("{", "\n".join(faq))   # an unfilled placeholder

    def test_the_icon_column_has_a_width_on_a_phone(self):   # GitHub shrinks a column with an empty header to 0
        self.assertRegex(self.readme, r"(?m)^\| (&nbsp;){9} \| Agent \|")

    def test_flynn_code_is_first(self):
        self.assertIn("[**Flynn Code**]", self.rows[0])

    def test_counts_only_what_the_catalog_has(self):
        n = len(self.entries)
        listed = any(e["id"] == "digitalfrontier.flynn" for e in self.entries)
        claim = "in the catalog" + ("" if listed else ", plus Flynn Code")
        self.assertIn(f"**{n} agent CLIs {claim}.**", self.readme)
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


class Address(unittest.TestCase):
    """The repo's name is in its Pages address, so a rename moves catalog.json too."""

    def test_the_old_name_is_only_in_the_sentence_that_says_it_keeps_working(self):
        listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        paths = [p for p in listed.split("\0") if p]
        self.assertIn("catalog.json", paths)
        self.assertEqual([p for p in paths if OLD_NAME in p.lower()], [])
        found = [f"{p}: {line.decode('utf-8', 'replace').strip()}" for p in paths
                 for line in (ROOT / p).read_bytes().splitlines() if OLD_NAME.encode() in line.lower()]
        self.assertEqual(found, [
            f"MAINTAINERS.md: The old address, `https://digital-frontier-lda.github.io/{OLD_NAME}/catalog.json`, keeps"
            " working: a small repo with the old name serves a copy of `catalog.json`."])

    def test_every_address_is_the_new_one(self):
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(catalog["baseUrl"] + "/", PAGE)
        repo = "https://github.com/Digital-Frontier-LDA/daintree-plugin-catalog"
        self.assertIn(f'<a href="{repo}" rel="noopener">Repository</a>',
                      (ROOT / "index.html").read_text(encoding="utf-8"))
        maintainers = (ROOT / "MAINTAINERS.md").read_text(encoding="utf-8")
        self.assertIn(f"]({PAGE})", maintainers)
        self.assertIn(f"]({repo}/settings)", maintainers)
        self.assertIn(f"\n{PAGE}catalog.json\n", (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_the_page_has_the_title_of_the_readme(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        titles = re.findall(r"<(title|h1)>(.*?)</\1>", page)
        self.assertEqual([(tag, re.sub(r"<[^>]+>", "", text)) for tag, text in titles],
                         [("title", "Daintree plugin catalog"), ("h1", "Daintree plugin catalog")])

    def test_the_page_names_the_maker_of_every_agent(self):
        """The page says that we make every plugin, and who makes the agent: a new plugin needs its maker."""
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        makers = json.loads((ROOT / "page" / "makers.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(makers), sorted(e["id"] for e in catalog["entries"]))
        for i, maker in makers.items():
            self.assertRegex(maker, r"^\S.{0,58}\S$", i)
        self.assertEqual([i for i, maker in makers.items() if maker == "Digital Frontier"], ["digitalfrontier.flynn"])

    def test_every_file_the_page_loads_is_here(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        local = re.findall(r'(?:src|href)="(?!https://)([^"]+)"', page)
        self.assertIn("page/df-wordmark.png", local)
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        icons = ["agents/" + e["id"].split(".", 1)[1] + ".svg" for e in catalog["entries"]]
        self.assertEqual([p for p in [*local, *icons, "page/makers.json"] if not (ROOT / p).is_file()], [])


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
