"""Pack every Daintree plugin of the fleet from its local repo.

For each supported harness repo under ~/code:
  1. validate its plugin.json against the PINNED daintree schema
     (daintree@65dbea3a / v0.54.0 — NOT daintree-parity, whose 2026-10-21 schema
     is stale and rejects packages/nativePaths/executableNames/initialPromptForm)
  2. pack a spec .dntr (plugin.json first, lexicographic, DEFLATE-9, 1980 epoch)

Writes dist/{publisher}.{name}-{version}.dntr (git-ignored). The only catalog is
catalog.json, which this does not write.

Usage: build_fleet.py [--skip-existing]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dntr_pack  # noqa: E402

CODE = Path.home() / "code"
OUT = HERE.parent / "dist"
PINNED_SCHEMA = Path("/tmp/pinned-schema.json")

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
    ("omp", "daintree-plugin-omp"),
    ("openclaw", "daintree-plugin-openclaw"),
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

    print(f"\npacked {len(FLEET)} plugins into {OUT}")


if __name__ == "__main__":
    main()
