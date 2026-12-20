"""Build spec-compliant .dntr archives from build-less plugin repos.

Follows the normative archive spec in daintree (pinned daintree@65dbea3a,
docs/plugins/distribution.md + electron/services/PluginArchive.ts):

  - PKZIP 2.0, DEFLATE level 9
  - plugin.json is entry 0; remaining entries in lexicographic order by raw
    path (JS `<` comparison == Python code-point order for these ASCII paths)
  - fixed DOS timestamps 1980-01-01 00:00:00 local (host packer default)
  - forward-slash relative paths, no directory entries, no path traversal
  - <= 31457280 bytes, <= 4096 entries
  - never ships: node_modules/, .git/, *.ts/tsx, *.js.map, root dev metadata
    (package.json, lockfiles, .dntrignore, tsconfig*, root *.config.*),
    existing *.dntr, dotfiles

Usage: dntr_pack.py <src_repo_dir> <out.dntr> [extra file or dir ...]
"""

from __future__ import annotations

import hashlib
import struct
import sys
import zlib
from pathlib import Path

MAX_DNTR_BYTES = 30 * 1024 * 1024
MAX_DNTR_ENTRIES = 4096
# DOS date/time split fields for 1980-01-01 00:00:00 local (host packer default)
DOS_TIME = 0x0000          # 00:00:00
DOS_DATE = 0x0021          # (1980-1980)<<9 | (1-1)<<5 | 1


def collect(root: Path, extras: list[Path]) -> list[tuple[str, Path]]:
    """Allowlist surface for build-less agent-registration plugins (the shape of the
    known-good pi .dntr): the manifest, its referenced assets, README, LICENSE.
    Dev/audit material (EVIDENCE.md, fixtures/, guard/, test/, docs/) never ships."""
    import json as _json
    manifest = _json.loads((root / "plugin.json").read_text())
    refs: set[str] = set()
    agent = manifest["contributes"]["agents"][0]
    for key in ("iconId", "main"):
        v = manifest.get(key) or agent.get(key)
        if v:
            refs.add(v.lstrip("./"))
    for s in manifest["contributes"].get("skills") or []:
        if s.get("path"):
            refs.add(s["path"].lstrip("./"))

    files: dict[str, Path] = {"plugin.json": root / "plugin.json"}
    want: set[str] = refs | {p.name for p in extras if p.is_file()}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if rel in want or any(rel.startswith(d + "/") for d in ("icons", "skills")):
            files[rel] = p
    missing = [r for r in refs if r not in files]
    if missing:
        raise SystemExit(f"manifest references missing files: {missing}")
    # JS `<` on the path strings; for our ASCII paths == plain code-point sort
    order = sorted(files)
    order = ["plugin.json"] + [k for k in order if k != "plugin.json"]
    return [(k, files[k]) for k in order]


def _dos_time(p: Path) -> tuple[int, int]:
    return DOS_TIME, DOS_DATE


def build(root: Path, out: Path, extras: list[Path]) -> bytes:
    items = collect(root, extras)
    if len(items) > MAX_DNTR_ENTRIES:
        raise SystemExit(f"too many entries: {len(items)} > {MAX_DNTR_ENTRIES}")

    local_hdrs = bytearray()
    central = bytearray()
    offset = 0
    for name, path in items:
        data = path.read_bytes()
        crc = zlib.crc32(data) & 0xFFFFFFFF
        raw = data
        # ZIP DEFLATE (method 8) is RAW deflate — no zlib header/adler32 trailer.
        co = zlib.compressobj(level=9, wbits=-15)
        comp = co.compress(data) + co.flush()
        if len(comp) >= len(raw):
            method, body = 0, raw  # stored
        else:
            method, body = 8, comp
        dtime, ddate = _dos_time(path)
        n = name.encode("utf-8")
        lh = struct.pack(
            "<IHHHHHIIIHH", 0x04034B50, 20, 0, method, dtime, ddate, crc,
            len(body), len(data), len(n), 0
        )
        local_hdrs += lh + n + body
        ch = struct.pack(
            "<IHHHHHHIIIHHHHHII", 0x02014B50, 20, 20, 0, method, dtime, ddate, crc,
            len(body), len(data), len(n), 0, 0, 0, 0, 0, offset
        )
        central += ch + n
        offset += len(lh) + len(n) + len(body)

    eocd = struct.pack(
        "<IHHHHIIH", 0x06054B50, 0, 0, len(items), len(items),
        len(central), len(local_hdrs), 0
    )
    blob = bytes(local_hdrs) + bytes(central) + eocd
    if len(blob) > MAX_DNTR_BYTES:
        raise SystemExit(f"archive {len(blob)} bytes > {MAX_DNTR_BYTES}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)
    return blob


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    root = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()
    extras = [Path(a).resolve() for a in sys.argv[3:]]
    blob = build(root, out, extras)
    print(f"{out.name}: {len(blob)} bytes, sha256 {hashlib.sha256(blob).hexdigest()}")


if __name__ == "__main__":
    main()
