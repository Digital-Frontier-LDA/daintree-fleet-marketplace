"""The public README carries no maintainer content, and Flynn Code leads the agents, unlabelled.

    python3 -m unittest tools/test_gen_readme.py

Checks the committed README.md and art, and a freshly generated copy of both. Generating needs the plugin repos
under ~/code (as gen_readme.py does), so that half is skipped where they are missing. Nothing
in the checkout is written: the art step is stubbed out.
"""
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gen_readme


class ReadmeChecks:
    def test_no_maintainers_section(self):
        self.assertNotIn("for maintainers", self.readme.lower())
        self.assertNotIn("MAINTAINERS.md", self.readme)

    def test_no_gateway_hostname(self):
        self.assertNotIn("api.flynn", self.readme.lower())

    def test_no_tools_commands(self):
        self.assertNotIn("tools/", self.readme)

    def test_flynn_code_is_the_first_agent_row(self):
        rows = [line for line in self.readme.splitlines() if line.startswith("| ![](./agents/small/")]
        self.assertEqual(len(rows), len(gen_readme.REPOS))
        self.assertIn("[**Flynn Code**]", rows[0])

    def test_no_soon_label(self):
        self.assertNotIn("Soon", self.readme)

    def test_no_featured_label(self):
        self.assertNotIn("featured", self.readme.lower())
        self.assertTrue(self.art)
        for name, svg in self.art.items():
            self.assertNotIn("featured", (name + svg).lower(), name)

    def test_flynn_code_is_first_in_the_hero(self):
        self.assertIn('aria-label="Flynn Code, ', self.art["hero.svg"])


class CommittedReadme(ReadmeChecks, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = (gen_readme.REPO_ROOT / "README.md").read_text()
        cls.art = {p.name: p.read_text() for p in gen_readme.ART_DIR.glob("*.svg")}


class GeneratedReadme(ReadmeChecks, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = [r for r in gen_readme.REPOS.values()
                   if not (gen_readme.CODE / r / "plugin.json").is_file()]
        if missing:
            raise unittest.SkipTest("plugin repos not under ~/code: " + ", ".join(missing))
        with mock.patch.object(gen_readme, "render_art"):
            cls.readme = gen_readme.build_readme()
        order = gen_readme.fleet_order({d: gen_readme.load_agent(d) for d in gen_readme.REPOS})
        cls.art = {"hero.svg": gen_readme.hero_svg(order), "flow.svg": gen_readme.flow_svg()}


if __name__ == "__main__":
    unittest.main()
