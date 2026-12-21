#!/usr/bin/env python3
"""Generate the catalog's README.md from the real, current source of truth.

Inputs (all read live, nothing hardcoded about versions/urls):
  - catalog.json            published entries: version, archive url, sha256, order
  - each plugin repo's      display name, tagline, per-agent detection, resume,
    plugin.json                interactive + headless launch forms, CLI command
  - each plugin repo's      brand mark SVG (rendered to a PNG tile by sharp)
    icons/*.svg                drawn as a silhouette in the manifest's `color`
Output:
  - agents/*.png            one 160px dark rounded tile per agent
  - art/hero.svg + hero.png    designed hero: Daintree's launch picker holding every agent
  - art/flow.svg + flow.png    the four-step install flow
  - art/featured.svg        the green tag on the featured agent's table row
  - agents/small/*.png      64px version of the same tiles, for the agent table
  - README.md               plain markdown (renders the same on GitHub and in Daintree's
                            markdown preview: no <picture>, no HTML tables)

The "Integration" column is computed, not asserted: an agent is **Full** when its
plugin carries per-agent terminal detection (boot-complete + prompt patterns) AND
session resume AND both launch forms; otherwise **Core** (both launch forms + CLI
registration, Daintree's generic terminal heuristic). Regenerate with:
    python3 tools/gen_readme.py            # README + art + tiles
    python3 tools/gen_readme.py --readme   # README + art (skip the 160px tiles)
    python3 tools/gen_readme.py --catalog PATH   # versions/urls from another catalog.json
                                                 # (e.g. one not merged yet)
"""
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
AGENTS_DIR = REPO_ROOT / "agents"
CATALOG_PATH = (pathlib.Path(sys.argv[sys.argv.index("--catalog") + 1])
                if "--catalog" in sys.argv else REPO_ROOT / "catalog.json")
CATALOG = json.loads(CATALOG_PATH.read_text())

# canonical fleet order (also the hero-grid order); domain -> local plugin repo
REPOS = {
    "auggie": "daintree-plugin-auggie", "cline": "daintree-plugin-cline",
    "continue": "daintree-plugin-continue", "droid": "daintree-plugin-droid-harness-20261212",
    "hermes": "daintree-plugin-hermes", "kilo": "daintree-plugin-kilo-harness-20261212",
    "letta": "daintree-plugin-letta", "mastracode": "daintree-plugin-mastracode",
    "mimo-code": "daintree-plugin-mimo-code", "minimax-code": "daintree-plugin-minimax-code",
    "omp": "daintree-plugin-omp", "openclaw": "daintree-plugin-openclaw",
    "pi": "daintree-plugin-pi", "qoder": "daintree-plugin-qoder",
    "rovo-dev": "daintree-plugin-rovo-dev", "flynn": "daintree-plugin-flynn-code",
}
HOME = pathlib.Path.home()
CODE = HOME / "code"
# icon filename that differs from the domain
ICON_OVERRIDE = {"minimax-code": "mcode", "flynn": "flynn"}
# curated install line per agent (npm/pip/PATH/github) — cross-checked against the
# plugin.json `packages.npm` where the plugin declares one
INSTALL = {
    "auggie": "`npm i -g @augmentcode/auggie`",
    "cline": "`npm i -g cline`",
    "continue": "`npm i -g @continuedev/cli`",
    "droid": "`npm i -g droid`",
    "hermes": "`pip install hermes-agent`",
    "kilo": "`npm i -g @kilocode/cli`",
    "letta": "`npm i -g @letta-ai/letta-code`",
    "mastracode": "`npm i -g mastracode`",
    "mimo-code": "[XiaomiMiMo/MiMo-Code](https://github.com/XiaomiMiMo/MiMo-Code)",
    "minimax-code": "`npm i -g @minimax-ai/code`",
    "omp": "`npm i -g @oh-my-pi/pi-coding-agent`",
    "openclaw": "`npm i -g openclaw`",
    "pi": "`npm i -g @earendil-works/pi-coding-agent`",
    "qoder": "`npm i -g @qoder-ai/qodercli`",
    "rovo-dev": "Atlassian CLI, then `acli rovodev`",
    "flynn": "`npm install -g @digitalfrontier/flynn-code`",
}
FEATURED = "flynn"  # our own agent: first everywhere, with the only green tag


def load_agent(domain):
    repo = CODE / REPOS[domain]
    m = json.loads((repo / "plugin.json").read_text())
    ag = m["contributes"]["agents"][0]
    ipf = ag.get("initialPromptForm", {})
    det = bool(ag.get("detection"))
    res = ag.get("resume")
    resume = bool(res)
    inter = "interactive" in ipf
    head = "headless" in ipf
    full = det and resume and inter and head
    return {
        "domain": domain,
        "display": ag.get("name", domain),
        "cmd": ag.get("command", domain),
        "tagline": m.get("tagline", ""),
        "color": ag.get("color"),
        "detection": det, "resume": resume, "inter": inter, "head": head,
        "full": full,
    }


def catalog_entry(domain):
    cid = f"digitalfrontier.{domain}"
    for e in CATALOG["entries"]:
        if e["id"] == cid:
            return e
    return None


# ---------------------------------------------------------------- design system
# Daintree's own default dark theme (daintree.org): warm near-black surfaces, zinc text, one
# green accent. The README is plain markdown so it reads the same on GitHub and inside
# Daintree: each image is a self-contained dark panel that holds up on light and dark pages,
# rasterized to PNG (SVG stays as the editable source; nested data-URI icons are not trusted
# to GitHub's CSP).
ART_DIR = REPO_ROOT / "art"
SMALL_DIR = AGENTS_DIR / "small"
SANS = ("'DM Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Helvetica, "
        "Arial, sans-serif")
MONO = "'IBM Plex Mono', ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"
GRID, SIDEBAR, CANVAS, CARD, ELEVATED = "#110d0b", "#151211", "#1a1918", "#201f1f", "#2b2b2a"
BORDER = "#292828"
TEXT, TEXT2, MUTED = "#e4e4e7", "#a1a1aa", "#8a8a93"
ACCENT, ACCENT_DIM = "#36CE94", "#163325"


# ---------------------------------------------------------------- agent tint
# Daintree does not paint the manifest's raw `color`: it moves it in OKLCH until it reads on
# every theme surface, then softens it. This is a port of that step (Daintree 0.54, default
# theme), so the art shows the colours the launch picker shows.
def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def _hex(c):
    return "#" + "".join(f"{round(min(255, max(0, v))):02x}" for v in c)


def _mix(a, b, k):
    return _hex([x + (y - x) * k for x, y in zip(_rgb(a), _rgb(b))])


def _linear(h):
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (c / 255 for c in _rgb(h))]


def _contrast(a, b):
    la, lb = (sum(k * v for k, v in zip((0.2126, 0.7152, 0.0722), _linear(h))) for h in (a, b))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _apca(ink, bg):
    """|APCA Lc| of ink on bg."""
    def y(h):
        v = sum(k * (c / 255) ** 2.4 for k, c in zip((0.2126729, 0.7151522, 0.072175), _rgb(h)))
        return v if v > 0.022 else v + (0.022 - v) ** 1.414
    t, b = y(ink), y(bg)
    if abs(b - t) < 5e-4:
        return 0
    d = (b ** 0.56 - t ** 0.57) * 1.14 if b > t else (t ** 0.62 - b ** 0.65) * 1.14
    return 0 if d < 0.1 else (d - 0.027) * 100


def _oklch(h):
    r, g, b = _linear(h)
    l, m, s = (math.cbrt(v) for v in (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
                                      0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
                                      0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    a = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s
    return 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, math.hypot(a, bb), math.atan2(bb, a)


def _from_oklch(L, c, h):
    """OKLCH to hex, reducing chroma until the colour fits sRGB."""
    def lin(c):
        a, b = c * math.cos(h), c * math.sin(h)
        l, m, s = ((L + x * a + y * b) ** 3 for x, y in ((0.3963377774, 0.2158037573),
                                                         (-0.1055613458, -0.0638541728),
                                                         (-0.0894841775, -1.291485548)))
        return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
                -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s)

    def fits(c):
        return all(-1e-4 <= v <= 1.0001 for v in lin(c))
    if not fits(c):
        lo, hi = 0.0, c
        for _ in range(16):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if fits(mid) else (lo, mid)
        c = lo
    return _hex([255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)
                 for v in (min(1, max(0, v)) for v in lin(c))])


def brand_ink(color, surfaces=(GRID, SIDEBAR, CANVAS, CARD, ELEVATED), neutral=TEXT2):
    """The colour Daintree's launch picker gives an agent whose manifest says `color`."""
    if not re.fullmatch(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})", color or ""):
        return neutral
    if len(color) == 4:
        color = "#" + "".join(c * 2 for c in color[1:])
    L, C, H = _oklch(color)
    if C < 0.02:   # a grey mark takes the theme's secondary text colour
        return neutral
    pairs = [(s, _mix(s, "#ffffff", 0.06)) for s in surfaces]   # each surface at rest and hovered
    flat = [s for p in pairs for s in p]
    base = max(surfaces, key=lambda s: _contrast(s, "#000000"))
    base_l = _oklch(base)[0]

    def bisect(ok, good, bad):
        for _ in range(16):
            mid = (good + bad) / 2
            good, bad = (mid, bad) if ok(mid) else (good, mid)
        return good

    def reads(h, lc=35):
        return min(_contrast(h, s) for s in flat) >= 3.02 and min(_apca(h, s) for s in flat) >= lc

    def reach(end, lc=35):
        ok = lambda l: reads(_from_oklch(l, C, H), lc)
        return bisect(ok, end, L) if ok(end) else None

    active = color.lower()
    if not reads(active):
        ends = [(abs(l - L), l, e) for e in (0, 1) if (l := reach(e)) is not None]
        if not ends:
            return neutral
        dist, l, _ = min(ends)
        if dist > 0.15:
            far = reach(1 if l > L else 0, 60)
            l = l if far is None else far
        active = _from_oklch(l, C, H)

    # the resting tint: 0.07 OKLab away from the active one, no louder than secondary text + 11 Lc
    aL, aC, _ = _oklch(active)
    sign = 1 if aL >= base_l else -1
    floor = aC * 0.2
    l = min(1, max(0, aL + sign * math.sqrt(max(0, 0.07 ** 2 - floor ** 2))))
    cap = _apca(neutral, base) + 11
    drop = lambda l: min(aC, max(floor, math.sqrt(max(0, 0.07 ** 2 - (aL - l) ** 2))))
    c = aC - drop(l)
    for _ in range(2):
        if _apca(_from_oklch(l, c, H), base) <= cap:
            break
        l = bisect(lambda v: _apca(_from_oklch(v, c, H), base) <= cap, base_l, l)
        c = aC - drop(l)
    at = lambda k: _from_oklch(aL + (l - aL) * k, aC + (c - aC) * k, H)
    steps = [i / 8 for i in range(9)]

    def holds(k):   # still reads at every point of the hover transition
        return all(_contrast(_mix(at(k), active, i), _mix(r, a, j)) >= 3.02
                   for r, a in pairs for i in steps for j in steps)
    return at(1) if holds(1) else at(bisect(holds, 0, 1))


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def icon_data_uri(domain):
    """The agent's own brand SVG, embedded so each art file is self-contained."""
    import base64
    d = CODE / REPOS[domain] / "icons"
    svgs = sorted(p for p in d.iterdir() if p.suffix == ".svg")
    want = ICON_OVERRIDE.get(domain, domain) + ".svg"
    pick = next((p for p in svgs if p.name == want), svgs[0])
    return "data:image/svg+xml;base64," + base64.b64encode(pick.read_bytes()).decode()


def rasterize(jobs):
    """[(svg_path, png_path, density)] -> PNGs via sharp (librsvg renders the nested icons)."""
    import os
    js = ("const s=require(process.env.NMOD+'/sharp');const j=JSON.parse(process.env.JOBS);"
          "(async()=>{for(const [i,o,d] of j) await s(i,{density:d}).png().toFile(o);})()"
          ".catch(e=>{console.error('ERR',e.message);process.exit(1)})")
    env = dict(os.environ, NMOD=str(CODE / "flynn-code" / "node_modules"),
               JOBS=json.dumps([[str(a), str(b), c] for a, b, c in jobs]))
    subprocess.run(["node", "-e", js], env=env, check=True)


def fleet_order(agents):
    """The featured agent, then alphabetical by display name."""
    return sorted(agents.values(), key=lambda a: (a["domain"] != FEATURED, a["display"].lower()))


def featured_tag(x, y, w=74, h=22):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="{h / 2}" fill="{ACCENT}"/>'
            f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + 4.5:.1f}" text-anchor="middle" font-family="{SANS}" '
            f'font-size="13" font-weight="600" fill="{GRID}">Featured</text>')


def featured_svg():
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="74" height="22" viewBox="0 0 74 22" role="img" '
            f'aria-label="Featured">{featured_tag(0, 0)}</svg>\n')


def silhouette(a, x, y, size):
    """The agent's mark as Daintree draws it: its alpha only, filled with one tint."""
    fid = "tint-" + a["domain"]
    return (f'<filter id="{fid}" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">'
            f'<feFlood flood-color="{brand_ink(a["color"])}"/><feComposite in2="SourceAlpha" operator="in"/></filter>'
            f'<image x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" filter="url(#{fid})" '
            f'href="{icon_data_uri(a["domain"])}" preserveAspectRatio="xMidYMid meet"/>')


def hero_svg(agents):
    W, COLS = 1280, 2
    px, py, pw = 56, 204, 1168          # the picker panel
    inset, gap, rh = 16, 24, 50
    cw = (pw - 2 * inset - gap) / COLS
    rows = -(-len(agents) // COLS)
    top = py + 166                      # first row
    ph = top - py + rows * rh + inset
    H = py + ph + 56
    sub = f"{len(agents)} coding agents, on your own binary, login and subscription."

    def text(x, y, s, size, fill, font=SANS, extra=""):
        return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}"{extra}>{esc(s)}</text>'

    end = ' text-anchor="end"'
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="{esc(", ".join(a["display"] for a in agents))}">',
         f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="20" fill="{GRID}" stroke="{BORDER}" '
         'stroke-width="1.5"/>',
         text(px, 92, "Your agent CLIs, in Daintree", 48, TEXT, extra=' font-weight="700" letter-spacing="-1"'),
         text(px, 134, sub, 22, TEXT2),
         f'<circle cx="{px + 5}" cy="166" r="5" fill="{ACCENT}"/>',
         text(px + 22, 172, "Settings → Plugins → Add a catalog", 17, ACCENT, MONO),
         f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{SIDEBAR}" stroke="{BORDER}" stroke-width="1.5"/>',
         text(px + 20, py + 33, "Launch in grid", 17, TEXT2),
         text(px + pw - 20, py + 33, f"{len(agents)} agents", 16, MUTED, extra=end),
         f'<rect x="{px + 20}" y="{py + 50}" width="{pw - 40}" height="50" rx="7" fill="{CANVAS}" stroke="{MUTED}" '
         'stroke-opacity="0.6" stroke-width="1.5"/>',
         f'<g fill="none" stroke="{TEXT2}" stroke-width="2" stroke-linecap="round"><circle cx="{px + 47}" cy="{py + 74}" r="8"/>'
         f'<path d="M{px + 53} {py + 80}l5 5"/></g>',
         text(px + 72, py + 81, "Search agents, panels, and recipes", 19, MUTED),
         f'<line x1="{px}" y1="{py + 116}" x2="{px + pw}" y2="{py + 116}" stroke="{BORDER}" stroke-width="1.5"/>']
    for c in range(COLS):
        o.append(text(px + inset + c * (cw + gap) + 14, py + 148, "AGENTS", 14, MUTED, extra=' letter-spacing="1.4"'))
    for i, a in enumerate(agents):
        c, r = divmod(i, rows)          # reads down each column, like the picker
        x, y = px + inset + c * (cw + gap), top + r * rh
        base = y + rh / 2 + 7
        if i == 0:                      # the picker's selected row
            o.append(f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{rh}" rx="6" fill="{CARD}"/>')
        o.append(silhouette(a, x + 16, y + (rh - 26) / 2, 26))
        o.append(text(x + 58, base, a["display"], 21, TEXT))
        o.append(text(x + 250, base, a["cmd"], 16, MUTED, MONO))
        label = "Full" if a["full"] else "Core"
        o.append(text(x + cw - 18, base, label, 17, TEXT if label == "Full" else MUTED, extra=end))
        if a["domain"] == FEATURED:
            o.append(featured_tag(x + cw - 144, y + (rh - 22) / 2))
    o.append("</svg>")
    return "\n".join(o) + "\n"


FLOW = [
    ("Add the catalog", "Paste one URL in", "Settings → Plugins"),
    ("Pick an agent", "Choose its plugin", "from the catalog"),
    ("Verified install", "Versioned .dntr, checked", "against its sha256"),
    ("Your CLI, in a pane", "The real binary, with", "your own config"),
]


def flow_svg():
    W, H, n, pad, gap = 1280, 236, len(FLOW), 24, 52
    bw = (W - 2 * pad - (n - 1) * gap) / n
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         'aria-label="Add the catalog, pick an agent, verified install, your CLI in a pane">',
         f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="20" fill="{GRID}" stroke="{BORDER}" '
         'stroke-width="1.5"/>']
    for i, (title, l1, l2) in enumerate(FLOW):
        x = pad + i * (bw + gap)
        last = i == n - 1
        o.append(f'<rect x="{x:.1f}" y="{pad}" width="{bw:.1f}" height="{H - 2 * pad}" rx="12" '
                 f'fill="{ACCENT_DIM if last else CARD}" stroke="{ACCENT if last else BORDER}" '
                 f'stroke-opacity="{0.45 if last else 1}" stroke-width="1.5"/>')
        o.append(f'<circle cx="{x + 40:.1f}" cy="66" r="18" fill="{ACCENT if last else ACCENT_DIM}"/>')
        o.append(f'<text x="{x + 40:.1f}" y="72" text-anchor="middle" font-family="{MONO}" font-size="17" '
                 f'font-weight="700" fill="{GRID if last else ACCENT}">{i + 1}</text>')
        o.append(f'<text x="{x + 22:.1f}" y="126" font-family="{SANS}" font-size="22" font-weight="700" '
                 f'fill="{TEXT}">{esc(title)}</text>')
        for y, line in ((157, l1), (180, l2)):
            o.append(f'<text x="{x + 22:.1f}" y="{y}" font-family="{SANS}" font-size="17" fill="{TEXT2}">{esc(line)}</text>')
        if not last:
            o.append(f'<path d="M{x + bw + 13:.1f} {H / 2}h{gap - 26}m-9 -8l9 8l-9 8" fill="none" stroke="{ACCENT}" '
                     'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def tile_svg(a):
    """64px tile: the tinted silhouette on a dark rounded square, transparent outside."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
            f'<rect x="1" y="1" width="62" height="62" rx="14" fill="{CANVAS}" stroke="{BORDER}" stroke-width="1.5"/>'
            f'{silhouette(a, 13, 13, 38)}</svg>')


def render_art(agents, big_tiles):
    import tempfile
    ART_DIR.mkdir(parents=True, exist_ok=True)
    SMALL_DIR.mkdir(parents=True, exist_ok=True)
    for p in [*AGENTS_DIR.glob("*.png"), *SMALL_DIR.glob("*.png")]:
        if p.stem not in agents:   # tile of an agent that left the fleet
            p.unlink()
    (ART_DIR / "hero.svg").write_text(hero_svg(fleet_order(agents)))
    (ART_DIR / "flow.svg").write_text(flow_svg())
    (ART_DIR / "featured.svg").write_text(featured_svg())
    jobs = [(ART_DIR / "hero.svg", ART_DIR / "hero.png", 144), (ART_DIR / "flow.svg", ART_DIR / "flow.png", 144)]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="gen_readme_"))
    for d, a in agents.items():
        (tmp / f"{d}.svg").write_text(tile_svg(a))
        jobs.append((tmp / f"{d}.svg", SMALL_DIR / f"{d}.png", 72))
        if big_tiles:
            jobs.append((tmp / f"{d}.svg", AGENTS_DIR / f"{d}.png", 180))
    rasterize(jobs)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"wrote art/hero.{{svg,png}}, art/flow.{{svg,png}}, art/featured.svg, agents/small/*.png{', agents/*.png' if big_tiles else ''} "
          f"({len(agents)} agents)")


# ---------------------------------------------------------------- README
GH = "https://github.com/Digital-Frontier-LDA"
BT = "\x60"


def plugin_repo(d):
    e = catalog_entry(d)
    return (e or {}).get("repo") or f"{GH}/daintree-plugin-{'flynn-code' if d == 'flynn' else d}"


def build_readme(big_tiles=True):
    agents = {d: load_agent(d) for d in REPOS}
    n_all = len(REPOS)
    n_full = sum(1 for a in agents.values() if a["full"])
    n_core = n_all - n_full
    base = CATALOG.get("baseUrl", "https://digital-frontier-lda.github.io/daintree-harness-catalog")
    url = f"{base}/catalog.json"
    render_art(agents, big_tiles)
    order = fleet_order(agents)

    def badge(label, msg):
        q = lambda s: s.replace("-", "--").replace(" ", "%20").replace("≥", "%E2%89%A5").replace("·", "%C2%B7")
        return f"![{label}: {msg}](https://img.shields.io/badge/{q(label)}-{q(msg)}-{ACCENT_DIM[1:]}?style=flat-square&labelColor={BORDER[1:]})"

    L = [
        f"![{n_all} agent CLIs as Daintree agents: " + ", ".join(a["display"] for a in order) + "](./art/hero.png)",
        "",
        " ".join([badge("agents", str(n_all)), badge("Daintree", "≥ 0.54"),
                  badge("archives", "sha256 pinned")]),
        "",
        f"**{n_all} agent CLIs as Daintree agents.**"
        " Each plugin launches the real CLI with your own config, login and subscription:"
        " no proxy, no re-auth, no bundled model.",
        "",
        "## Add the catalog",
        "",
        "![Add the catalog, pick an agent, verified install, your CLI in a pane](./art/flow.png)",
        "",
        "In Daintree, open **Settings → Plugins → Add a catalog** and paste:",
        "",
        BT * 3,
        url,
        BT * 3,
        "",
        "Every install shows its preview first. Nothing runs until you pick an agent.",
        "",
        f"## The {n_all} agents",
        "",
        f"**Full** ({n_full}): Daintree knows when the agent is ready and resumes your last session. "
        f"**Core** ({n_core}): launch and register, with Daintree's generic readiness check. "
        "A version link is the plugin archive this catalog installs.",
        "",
        "| | Agent | Command | Install the CLI | Integration |",
        "|:-:|---|---|---|---|",
    ]
    for a in order:
        d = a["domain"]
        e = catalog_entry(d)
        depth = "**Full**" if a["full"] else "Core"
        depth = depth + f" · [v{e['version']}]({e['url']})" if e else f"[{depth}]({plugin_repo(d)})"
        tag = " ![Featured](./art/featured.svg)" if d == FEATURED else ""
        L.append(f"| ![](./agents/small/{d}.png) | [**{a['display']}**]({plugin_repo(d)}){tag} | "
                 f"{BT}{a['cmd']}{BT} | {INSTALL[d]} | {depth} |")
    L += [
        "",
        "## What you get",
        "",
        "- **One catalog.** Add one URL and install any plugin it lists."
        f" No per-repo installs, no sideloading {BT}.dntr{BT} files by hand.",
        "- **A pane, not a wrapper.** The plugin registers the binary, declares interactive and headless"
        " launch forms, and hands the terminal straight to the agent.",
        "- **State-aware where it counts.** Full agents ship per-agent detection (boot-complete and prompt"
        " patterns) plus session resume.",
        "- **Verifiable installs.** Every archive in the catalog is a versioned release asset in the plugin's own repo,"
        f" sha256-pinned in [{BT}catalog.json{BT}](./catalog.json).",
        "",
        "## For maintainers",
        "",
        f"All plugin repos live under [{BT}Digital-Frontier-LDA{BT}]({GH}). Archives follow Daintree's spec:"
        f" PKZIP, {BT}plugin.json{BT} as entry 0, lexicographic order, DOS-epoch timestamps.",
        "",
        f"**Flynn Code** is the reference integration: Digital Frontier's own branded Pi fork, whose default"
        f" inference backend is the Flynn gateway ({BT}api.flynn.digitalfrontier.so{BT}). It is the template for"
        " routing any agent here through Flynn."
        + ("" if catalog_entry(FEATURED) else f" Its plugin has no release yet, so it is not in {BT}catalog.json{BT}."),
        "",
        f"This page, {BT}art/{BT} and {BT}agents/{BT} are generated from each plugin's {BT}plugin.json{BT} and"
        f" brand icon by {BT}harness2-factory{BT} via {BT}tools/gen_readme.py{BT} (with {BT}tools/build_fleet.py{BT}"
        f" and {BT}tools/dntr_pack.py{BT}). Edit the source, then regenerate:",
        "",
        BT * 3 + "sh",
        "python3 tools/gen_readme.py            # README, art and tiles",
        "python3 tools/gen_readme.py --readme   # README and art only",
        BT * 3,
        "",
    ]
    return "\n".join(L) + "\n"


def main():
    out = build_readme(big_tiles="--readme" not in sys.argv[1:])
    (REPO_ROOT / "README.md").write_text(out)
    print(f"wrote README.md ({len(out.splitlines())} lines)")


if __name__ == "__main__":
    main()
