#!/usr/bin/env python3
"""Generate the catalog's README.md, art/ and agents/*.svg from files in this repo.

Inputs:
  - catalog.json                 published entries: version, archive url, sha256, count
  - agents/src/<agent>/          plugin.json and icon.svg, the exact released files
  - agents/src/sources.json      where each of those came from, and its sha256
Output:
  - README.md                    plain markdown (no <picture>, no HTML tables)
  - art/hero.svg, art/flow.svg   the launch picker holding every agent; the install steps
  - agents/<agent>.svg           one 64px tile per agent, for the table
Not generated here: art/catalog-page.png, the screenshot of the catalog page at the top of the README,
and art/social-preview.png, which tools/gen_social_preview.py makes.

Generating needs only the standard library (Python 3.11+) and no network. It stops if a vendored
file does not match its sha256, or comes from another archive than the one catalog.json pins.
After catalog.json changes, refresh the vendored files first:

    python3 tools/gen_readme.py --vendor   # download the pinned archives, then generate
    python3 tools/gen_readme.py            # generate

The "Integration" column is computed: an agent is **Full** when its plugin carries per-agent
terminal detection AND session resume AND both launch forms; otherwise **Core**.
The README is the public page: maintainer notes live in MAINTAINERS.md, which it does not
link. tools/test_gen_readme.py checks that, and that the committed files match a fresh run.
"""
import hashlib
import io
import json
import math
import pathlib
import re
import sys
import urllib.error
import urllib.request
import zipfile
from urllib.parse import urlsplit

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "agents" / "src"
CATALOG = json.loads((REPO_ROOT / "catalog.json").read_text(encoding="utf-8"))
ENTRIES = {e["id"].split(".", 1)[1]: e for e in CATALOG["entries"]}

# Agents the README lists before their plugin has a release: their files are pinned to a commit.
# Once catalog.json has the agent, its entry is used instead.
UNRELEASED = {}
# curated install line per agent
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
PINNED_FIRST = ["flynn"]  # these lead the hero and the table, in this order; no label
# --vendor downloads over https from these hosts only; GitHub redirects a release asset to the last.
DOWNLOAD_HOSTS = {"github.com", "raw.githubusercontent.com", "release-assets.githubusercontent.com"}


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def domains():
    return sorted({*ENTRIES, *UNRELEASED})


def origin(domain):
    """What the vendored files of an agent must come from."""
    if domain in ENTRIES:
        return {"archive": ENTRIES[domain]["url"], "archiveSha256": ENTRIES[domain]["sha256"]}
    return {k: UNRELEASED[domain][k] for k in ("repo", "commit")}


def check_url(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in DOWNLOAD_HOSTS:   # netloc: no port, no user
        raise SystemExit(f"refusing to download {url}: not https on {', '.join(sorted(DOWNLOAD_HOSTS))}")


class CheckedRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def get(url):
    check_url(url)
    try:
        with urllib.request.build_opener(CheckedRedirects).open(url, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:   # also how urllib itself refuses a redirect to file:
        raise SystemExit(f"refusing to download {url}: {e}")


def vendor():
    """Download each agent's plugin.json and icon, check them, and write agents/src/."""
    sources, files = {}, {}
    for d in domains():
        src = origin(d)
        if d in ENTRIES:
            blob = get(src["archive"])
            if sha256(blob) != src["archiveSha256"]:
                raise SystemExit(f"{d}: {src['archive']} does not match the sha256 in catalog.json")
            read = zipfile.ZipFile(io.BytesIO(blob)).read
        else:
            raw = src["repo"].replace("https://github.com/", "https://raw.githubusercontent.com/")
            read = lambda path: get(f"{raw}/{src['commit']}/{path}")
        manifest = read("plugin.json")
        icon_path = json.loads(manifest)["contributes"]["agents"][0]["iconId"].removeprefix("./")
        icon = read(icon_path)
        if d not in ENTRIES and sha256(icon) != UNRELEASED[d]["iconSha256"]:
            raise SystemExit(f"{d}: {icon_path} does not match the pinned sha256")
        files[d] = {"plugin.json": manifest, "icon.svg": icon}
        sources[d] = {**src, "files": {"plugin.json": {"path": "plugin.json", "sha256": sha256(manifest)},
                                       "icon.svg": {"path": icon_path, "sha256": sha256(icon)}}}
    for old in SRC_DIR.glob("*/*"):
        if old.parent.name not in files:   # an agent that left the catalog
            old.unlink()
    for d, blobs in files.items():
        (SRC_DIR / d).mkdir(parents=True, exist_ok=True)
        for name, blob in blobs.items():
            (SRC_DIR / d / name).write_bytes(blob)
    (SRC_DIR / "sources.json").write_text(json.dumps(sources, indent=2) + "\n", encoding="utf-8")
    print(f"vendored {len(files)} agents into agents/src/")


def load_agents():
    sources = json.loads((SRC_DIR / "sources.json").read_text(encoding="utf-8"))
    return {d: load_agent(d, sources.get(d, {})) for d in domains()}


def load_agent(domain, source):
    if {k: v for k, v in source.items() if k != "files"} != origin(domain):
        raise SystemExit(f"{domain}: agents/src/ is not from the pinned source; run with --vendor")
    blobs = {}
    for name, f in source["files"].items():
        blobs[name] = (SRC_DIR / domain / name).read_bytes()
        if sha256(blobs[name]) != f["sha256"]:
            raise SystemExit(f"agents/src/{domain}/{name} does not match its sha256 in sources.json")
    m = json.loads(blobs["plugin.json"])
    ag = m["contributes"]["agents"][0]
    return {
        "domain": domain,
        "display": ag["name"],
        "cmd": ag["command"],
        "color": ag.get("color"),
        "icon": blobs["icon.svg"].decode("utf-8"),
        "daintree": m.get("engines", {}).get("daintree"),
        "full": bool(ag.get("detection") and ag.get("resume")
                     and {"interactive", "headless"} <= set(ag.get("initialPromptForm", {}))),
    }


# ---------------------------------------------------------------- design system
# Daintree's own default dark theme (daintree.org): warm near-black surfaces, zinc text, one
# green accent. The README is plain markdown so it reads the same on GitHub and inside
# Daintree: each image is a self-contained dark SVG panel that holds up on light and dark pages.
# The marks are inlined as vectors: no nested image, no data URI, no external reference.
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


def inline_icon(a, x, y, size):
    """The agent's own brand SVG as a nested <svg>, its ids prefixed so marks can share a file."""
    svg = a["icon"]
    if re.search(r"<(?:script|image|foreignObject|style|use)\b|\son\w+=|href=", svg):
        raise SystemExit(f"{a['domain']}: the icon has content that cannot be inlined")
    tag = re.search(r"<svg\b([^>]*)>", svg)
    attrs = re.sub(r'\s(?:xmlns|x|y|width|height|preserveAspectRatio)="[^"]*"', "", tag.group(1)).strip()
    if "viewBox=" not in attrs:
        raise SystemExit(f"{a['domain']}: the icon has no viewBox")
    body = svg[tag.end():svg.rindex("</svg>")].strip()
    body = re.sub(r'(\sid="|url\(#)', lambda m: m.group(1) + a["domain"] + "-", body)
    return f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" {attrs}>{body}</svg>'


def fleet_order(agents):
    """The pinned agents, then alphabetical by display name."""
    pin = {d: i for i, d in enumerate(PINNED_FIRST)}
    return sorted(agents.values(), key=lambda a: (pin.get(a["domain"], len(pin)), a["display"].lower()))


def silhouette(a, x, y, size):
    """The agent's mark as Daintree draws it: its alpha only, filled with one tint."""
    fid = "tint-" + a["domain"]
    return (f'<filter id="{fid}" filterUnits="userSpaceOnUse" x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" '
            f'color-interpolation-filters="sRGB"><feFlood flood-color="{brand_ink(a["color"])}"/>'
            f'<feComposite in2="SourceAlpha" operator="in"/></filter>'
            f'<g filter="url(#{fid})">{inline_icon(a, x, y, size)}</g>')


def catalog_count(agents, noun):
    """'15 <noun> in the catalog, plus Flynn Code': agents without an entry are not counted."""
    extra = [a["display"] for a in agents if a["domain"] not in ENTRIES]
    return f"{len(ENTRIES)} {noun} in the catalog" + (", plus " + " and ".join(extra) if extra else "")


def hero_svg(agents):
    W, COLS = 1280, 2
    px, py, pw = 56, 204, 1168          # the picker panel
    inset, gap, rh = 16, 24, 50
    cw = (pw - 2 * inset - gap) / COLS
    rows = -(-len(agents) // COLS)
    top = py + 166                      # first row
    ph = top - py + rows * rh + inset
    H = py + ph + 56
    sub = catalog_count(agents, "coding agents") + ". Your own binary, login and subscription."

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
            f'{silhouette(a, 13, 13, 38)}</svg>\n')


# ---------------------------------------------------------------- FAQ
# Every claim about Daintree here is from the docs page its answer links; check that page before an edit.
DOCS = "https://daintree.org/docs"
FAQ = [
    ("I installed the plugin. Why isn't the agent ready?",
     "The plugin only adds the agent to Daintree; you also install the agent's own CLI: follow the"
     " **Install the CLI** column above. Until Daintree finds a CLI it can run, it shows the agent as"
     " **Not installed** or **Needs setup**. If it still says **Not installed** after that, open"
     " **Settings → CLI agents** and select **Re-check**. If that doesn't help, check that the CLI is on your PATH, the"
     " list of folders your computer searches for commands: open a new terminal and type the agent's command from the"
     " table. If the terminal can't find it, reinstall the CLI. Then restart Daintree."
     f" [Agent status]({DOCS}/agents/installing-and-launching) ·"
     f" [Troubleshooting]({DOCS}/troubleshooting)"),
    ("How do I install a plugin?",
     "Add the catalog as shown above, then open the Plugin Manager in Daintree, select **Browse** and pick the plugin."
     " You can also select **Install in Daintree** on the [catalog page]({page}), or paste a {bt}.dntr{bt} link from the"
     f" table into **Install plugin → Install from URL**. [Installing a plugin]({DOCS}/plugins)"),
    ("Where do I find the agent after I install it?",
     "In Daintree's launcher, which opens from the toolbar or from the dock's **+** button. Type the agent's name to"
     " find it; if its row is marked **Setup**, select it to see what is missing."
     f" [Launching an agent]({DOCS}/agents/installing-and-launching)"),
    ("Why does the agent ask me to sign in?",
     "Each CLI has its own account or API key, separate from Daintree. Sign in the way that CLI asks you to."
     f" [Installing agents]({DOCS}/agents/installing-and-launching)"),
    ("How do I update?",
     "Plugins never update on their own: in the Plugin Manager, select **Update all**, or select one plugin and click"
     " its refresh button. The agent's CLI is separate, so update it the way its maker describes; Daintree picks up the"
     f" new version without a restart. [Plugin updates]({DOCS}/plugins) · [Agent CLI updates]({DOCS}/updates)"),
    ("How do I remove a plugin?",
     "Select it in the Plugin Manager and uninstall it. Its settings and stored data are kept unless you tick"
     f" **Also delete its settings, connected accounts, and stored data**. [Uninstall]({DOCS}/plugins)"),
    ("Is the download safe?",
     "Plugin archives are not signed, and Daintree does not verify who published them. Each entry in this catalog pins"
     " a sha256, and Daintree checks the download against it when you install from the catalog or the catalog page."
     " Pasting a {bt}.dntr{bt} link into **Install from URL** skips that check. A match shows the file is"
     " the one listed here, not that its code is safe, so install only from sources you trust."
     f" [Trust and capabilities]({DOCS}/plugins/trust-and-capabilities)"),
]


# ---------------------------------------------------------------- README
GH = "https://github.com/Digital-Frontier-LDA"
PAGE_SHOT = "art/catalog-page.png"   # committed by hand; MAINTAINERS.md says how to retake it
PREVIEW = "art/social-preview.png"   # made by tools/gen_social_preview.py
BT = "\x60"


def plugin_repo(d):
    return (ENTRIES.get(d) or UNRELEASED[d])["repo"]


def daintree_floor(agents):
    """The lowest Daintree version that satisfies every plugin's engines range."""
    floors = [re.fullmatch(r">=(\d+)\.(\d+)\.(\d+)", a["daintree"]) for a in agents if a["daintree"]]
    if None in floors:
        raise SystemExit("a plugin's engines.daintree is not a plain >=x.y.z range")
    major, minor, patch = max(tuple(map(int, f.groups())) for f in floors)
    return f"{major}.{minor}" + (f".{patch}" if patch else "")


def build_readme(order):
    listed = [a for a in order if a["domain"] in ENTRIES]
    n_full = sum(a["full"] for a in listed)
    n_core = len(listed) - n_full
    extra = {full: "".join(f", plus {a['display']}" for a in order
                           if a["domain"] not in ENTRIES and a["full"] == full) for full in (True, False)}
    page = CATALOG["baseUrl"] + "/"
    url = page + "catalog.json"

    def badge(label, msg):
        q = lambda s: s.replace("-", "--").replace(" ", "%20").replace("≥", "%E2%89%A5").replace("·", "%C2%B7")
        return f"![{label}: {msg}](https://img.shields.io/badge/{q(label)}-{q(msg)}-{ACCENT_DIM[1:]}?style=flat-square&labelColor={BORDER[1:]})"

    L = [
        f"## [Browse and install plugins one click at a time →]({page})",
        "",
        "Search every plugin on the catalog page, see its SHA-256 checksum, and click **Install in Daintree**:"
        " Daintree opens with a preview for you to confirm.",
        "",
        f"[![The catalog page: a searchable list of agents, each with an Install in Daintree button](./{PAGE_SHOT})]({page})",
        "",
        f"![{catalog_count(order, 'agent CLIs')}: " + ", ".join(a["display"] for a in order) + "](./art/hero.svg)",
        "",
        " ".join([badge("in the catalog", str(len(ENTRIES))), badge("Daintree", "≥ " + daintree_floor(order)),
                  badge("archives", "sha256 pinned")]),
        "",
        f"**{catalog_count(order, 'agent CLIs')}.**"
        " Each plugin launches the real CLI with your own config, login and subscription:"
        " no proxy, no re-auth, no bundled model.",
        "",
        "## Add the catalog",
        "",
        "![Add the catalog, pick an agent, verified install, your CLI in a pane](./art/flow.svg)",
        "",
        "In Daintree, open **Settings → Plugins → Add a catalog** and paste:",
        "",
        BT * 3,
        url,
        BT * 3,
        "",
        "Every install shows its preview first. Nothing runs until you pick an agent.",
        "",
        "## The agents",
        "",
        f"**Full** ({n_full}{extra[True]}): Daintree knows when the agent is ready and resumes your last session. "
        f"**Core** ({n_core}{extra[False]}): launch and register, with Daintree's generic readiness check. "
        "A version link is the plugin archive this catalog installs.",
        "",
        "| | Agent | Command | Install the CLI | Integration |",
        "|:-:|---|---|---|---|",
    ]
    for a in order:
        d = a["domain"]
        e = ENTRIES.get(d)
        depth = "**Full**" if a["full"] else "Core"
        depth = depth + f" · [v{e['version']}]({e['url']})" if e else \
            f"{depth} · Its catalog entry arrives with its first plugin release."
        L.append(f"| ![](./agents/{d}.svg) | [**{a['display']}**]({plugin_repo(d)}) | "
                 f"{BT}{a['cmd']}{BT} | {INSTALL[d]} | {depth} |")
    L += ["", "## FAQ"]
    for question, answer in FAQ:
        L += ["", f"### {question}", "", answer.replace("{page}", page).replace("{bt}", BT)]
    L += [
        "",
        "## What you get",
        "",
        "- **One catalog.** Add one URL and install any plugin it lists."
        f" No per-repo installs, no sideloading {BT}.dntr{BT} files by hand.",
        "- **A pane, not a wrapper.** The plugin registers the binary and how to launch it, then hands the"
        " terminal straight to the agent.",
        "- **State-aware where it counts.** Full agents ship per-agent detection (boot-complete and prompt"
        " patterns) plus session resume.",
        "- **Verifiable installs.** Every archive in the catalog is a versioned release asset in the plugin's own repo,"
        f" sha256-pinned in [{BT}catalog.json{BT}](./catalog.json).",
    ]
    return "\n".join(L) + "\n"


def generate():
    """{path in the repo: content} of every generated file."""
    order = fleet_order(load_agents())
    return {"README.md": build_readme(order), "art/hero.svg": hero_svg(order), "art/flow.svg": flow_svg(),
            **{f"agents/{a['domain']}.svg": tile_svg(a) for a in order}}


def main():
    if "--vendor" in sys.argv[1:]:
        vendor()
    files = generate()
    for d in ("art", "agents"):
        (REPO_ROOT / d).mkdir(exist_ok=True)
        for p in (REPO_ROOT / d).glob("*.*"):
            if f"{d}/{p.name}" not in {*files, PAGE_SHOT, PREVIEW}:   # e.g. the tile of an agent that left the catalog
                p.unlink()
    for path, content in files.items():
        (REPO_ROOT / path).write_bytes(content.encode("utf-8"))
    print(f"wrote README.md, art/ and agents/ ({len(files)} files)")


if __name__ == "__main__":
    main()
