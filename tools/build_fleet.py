"""Build the Digital Frontier Daintree plugin marketplace.

For each supported harness repo under ~/code:
  1. validate its plugin.json against the PINNED daintree schema
     (daintree@65dbea3a / v0.54.0 — NOT daintree-parity, whose 2026-10-21 schema
     is stale and rejects packages/nativePaths/executableNames/initialPromptForm)
  2. pack a spec .dntr (plugin.json first, lexicographic, DEFLATE-9, 1980 epoch)
  3. record it in the marketplace index

Writes:
  dist/{publisher}.{name}-{version}.dntr
  index.json        — the catalog: every plugin, its archive, install URL, deep link
  marketplace.json  — Claude-Code-style machine index (precedent shape)
  index.html        — browse page: one row per plugin with a daintree:// deep link

Usage: build_fleet.py [--skip-existing]
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dntr_pack  # noqa: E402

CODE = Path.home() / "code"
OUT = HERE.parent / "dist"
PINNED_SCHEMA = Path("/tmp/pinned-schema.json")
# public base URL of the served catalog (GitHub Pages). dist/ archives are not
# published there: each one is a release asset of its plugin's own repo.
BASE_URL = "https://digital-frontier-lda.github.io/daintree-harness-catalog"
RELEASE_URL = "https://github.com/Digital-Frontier-LDA/daintree-plugin-{harness}/releases/download/v{version}/{archive}"

# harness -> source repo (canonical: dated *-harness-20261212 variants are
# README-only shells; the grounded repos are the base ones, except droid/kilo).
FLEET: list[tuple[str, str]] = [
    ("auggie", "daintree-plugin-auggie"),
    ("cline", "daintree-plugin-cline"),
    ("continue", "daintree-plugin-continue"),
    ("droid", "daintree-plugin-droid-harness-20261212"),
    ("hermes", "daintree-plugin-hermes"),
    ("kilo", "daintree-plugin-kilo-harness-20261212"),
    ("letta", "daintree-plugin-letta"),
    ("mastracode", "daintree-plugin-mastracode"),
    ("mimo-code", "daintree-plugin-mimo-code"),
    ("minimax-code", "daintree-plugin-minimax-code"),
    ("musepi", "daintree-plugin-musepi"),
    ("omp", "daintree-plugin-omp"),
    ("openclaw", "daintree-plugin-openclaw"),
    ("oyp", "daintree-plugin-oyp"),
    ("pi", "daintree-plugin-pi"),
    ("qoder", "daintree-plugin-qoder"),
    ("rovo-dev", "daintree-plugin-rovo-dev"),
]
# build-less plugin repos ship exactly these beyond the manifest
EXTRAS = ["README.md", "LICENSE"]

try:
    import jsonschema
except ImportError:
    jsonschema = None
PINNED = json.loads(PINNED_SCHEMA.read_text())


def validate_manifest(manifest: dict, label: str) -> None:
    if jsonschema is None:
        print(f"  [warn] {label}: jsonschema not available — skipped")
        return
    v = jsonschema.Draft202012Validator(PINNED)
    errs = sorted(v.iter_errors(manifest), key=lambda e: list(e.path))
    for e in errs:
        print(f"  [SCHEMA-FAIL] {label}: {list(e.path)}: {e.message[:160]}")
    if errs:
        raise SystemExit(f"{label} failed pinned-schema validation")


def main() -> None:
    skip_existing = "--skip-existing" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    plugins = []
    for harness, repo in FLEET:
        src = CODE / repo
        manifest = json.loads((src / "plugin.json").read_text())
        name = manifest["name"]
        version = manifest["version"]
        agent = manifest["contributes"]["agents"][0]
        skills = manifest["contributes"].get("skills") or []

        print(f"{harness}: {name} v{version}")
        validate_manifest(manifest, name)

        archive_name = f"{name}-{version}.dntr"
        archive = OUT / archive_name
        extras = [src / e for e in EXTRAS if (src / e).is_file()]
        if archive.is_file() and skip_existing:
            blob = archive.read_bytes()
            print(f"  [skip] {archive.name} exists")
        else:
            blob = dntr_pack.build(src, archive, extras)
            print(f"  [pack] {archive.name} {len(blob)} bytes")

        # every path the manifest references must be inside the archive
        ref_paths = [agent.get("iconId", "").lstrip("./")]
        ref_paths += [s.get("path", "").lstrip("./") for s in skills]
        ref_paths += [manifest.get("main", "")]
        with __import__("zipfile").ZipFile(archive) as z:
            names = set(z.namelist())
        missing = [r for r in ref_paths if r and r not in names]
        if missing:
            raise SystemExit(f"{name}: manifest references missing archive paths: {missing}")

        url = RELEASE_URL.format(harness=harness, version=version, archive=archive_name)
        plugins.append({
            "harness": harness,
            "name": name,
            "version": version,
            "displayName": manifest.get("displayName", agent.get("name", harness)),
            "tagline": manifest.get("tagline") or manifest.get("description", "")[:160],
            "category": manifest.get("category", "ai"),
            "command": agent.get("command"),
            "packages": agent.get("packages"),
            "skills": [s.get("id") for s in skills],
            "repo": repo,
            "archive": archive_name,
            "url": url,
            "sha256": hashlib.sha256(blob).hexdigest(),
            "deepLink": f"daintree://plugin/install?url={quote(url, safe='')}",
            "engines": manifest.get("engines"),
        })

    index = {
        "publisher": "digitalfrontier",
        "generated": date.today().isoformat(),
        "schemaPin": "daintreehq/daintree@65dbea3a (v0.54.0) — schemas/plugin.schema.json",
        "baseUrl": BASE_URL,
        "install": {
            "url": "Settings → Plugins → Plugin manager → Install plugin → Install from URL (public https only; Daintree refuses private/loopback hosts)",
            "file": "Install from file (any .dntr, e.g. from dist/)",
            "sideload": "~/.daintree/plugins/{publisher}.{name}/",
            "cli": "daintree-plugin install <path-or-url>",
            "deepLink": "daintree://plugin/install?url=<url> (opens the Install-from-URL dialog pre-filled)",
        },
        "count": len(plugins),
        "plugins": plugins,
    }
    (HERE.parent / "index.json").write_text(json.dumps(index, indent=2) + "\n")

    # Claude-Code-style machine index (precedent shape, minimal fields)
    mc = {
        "name": "digitalfrontier-marketplace",
        "owner": {"name": "Digital Frontier"},
        "metadata": {
            "description": "Digital Frontier Daintree plugin marketplace — the supported agent CLIs, each wrapped as an installable Daintree plugin",
            "version": "0.1.0",
            "homepage": BASE_URL,
        },
        "plugins": [
            {
                "name": p["name"],
                "version": p["version"],
                "description": p["tagline"],
                "source": p["archive"],
                "homepage": p["url"],
            }
            for p in plugins
        ],
    }
    (HERE.parent / "marketplace.json").write_text(json.dumps(mc, indent=2) + "\n")

    rows = "\n".join(
        f"""      <tr>
        <td><a href="{BASE_URL}/dist/{p['archive']}" download>{p['archive']}</a></td>
        <td><code>{p['name']}</code></td>
        <td>{p['harness']}</td>
        <td>{p['version']}</td>
        <td>{p['category']}</td>
        <td><code>{p['command'] or ''}</code></td>
        <td>{p['packages'] or '—'}</td>
        <td><a href="{p['deepLink']}">install</a></td>
      </tr>"""
        for p in plugins
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Digital Frontier — Daintree plugin marketplace</title>
<style>
  body {{ font: 14px/1.5 -apple-system, system-ui, sans-serif; margin: 2rem auto; max-width: 1080px; padding: 0 1rem; color: #111; }}
  h1 {{ font-size: 1.4rem; }} code {{ background: #f2f2f2; padding: .1rem .3rem; border-radius: 4px; }}
  table {{ border-collapse: collapse; width: 100%; }} th, td {{ text-align: left; padding: .45rem .6rem; border-bottom: 1px solid #ddd; }}
  th {{ background: #fafafa; }} .muted {{ color: #666; }}
</style>
</head>
<body>
  <h1>Digital Frontier — Daintree plugin marketplace</h1>
  <p class="muted">Generated {index['generated']} · schema pin {index['schemaPin']}</p>
  <p>Install from URL: <code>Settings → Plugins → Plugin manager → Install plugin → Install from URL</code>, then paste a row's archive URL (public https required). The <a href="{BASE_URL}/index.json">index.json</a> lists every plugin with SHA-256.</p>
  <table>
    <tr><th>archive</th><th>plugin</th><th>harness</th><th>version</th><th>category</th><th>command</th><th>packages</th><th></th></tr>
{rows}
  </table>
</body>
</html>
"""
    (HERE.parent / "index.html").write_text(html)
    print(f"\nmarketplace: {len(plugins)} plugins → index.json, marketplace.json, index.html")


if __name__ == "__main__":
    main()
