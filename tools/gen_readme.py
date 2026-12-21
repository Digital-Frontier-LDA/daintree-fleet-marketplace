#!/usr/bin/env python3
"""Generate the catalog's README.md from the real, current source of truth.

Inputs (all read live, nothing hardcoded about versions/urls):
  - catalog.json            published entries: version, archive url, sha256, order
  - each plugin repo's      display name, tagline, per-agent detection, resume,
    plugin.json                interactive + headless launch forms, CLI command
  - each plugin repo's      brand mark SVG (rendered to a PNG tile by sharp)
    icons/*.svg
Output:
  - agents/*.png            one 160px light-badge tile per agent (the logo grid)
  - agents.png              the plain logo grid (6 cols)
  - art/hero.svg + hero.png    designed hero: a picker window holding every agent
  - art/flow.svg + flow.png    the four-step install flow
  - agents/small/*.png      64px rounded, transparent-corner tiles for the agent table
  - README.md               plain markdown (renders the same on GitHub and in Daintree's
                            markdown preview: no <picture>, no HTML tables)

The "Integration" column is computed, not asserted: an agent is **Full** when its
plugin carries per-agent terminal detection (boot-complete + prompt patterns) AND
session resume AND both launch forms; otherwise **Core** (both launch forms + CLI
registration, Daintree's generic terminal heuristic). Regenerate with:
    python3 tools/gen_readme.py            # README + tiles + hero grid
    python3 tools/gen_readme.py --readme   # README only (skip re-render)
    python3 tools/gen_readme.py --catalog PATH   # versions/urls from another catalog.json
                                                 # (e.g. one not merged yet)
"""
import json
import pathlib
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
    "flynn": "Digital Frontier's own harness",
}
HOLD = {"flynn"}  # owner-held: public surface not cut yet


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
        "detection": det, "resume": resume, "inter": inter, "head": head,
        "full": full,
    }


def catalog_entry(domain):
    cid = f"digitalfrontier.{domain}"
    for e in CATALOG["entries"]:
        if e["id"] == cid:
            return e
    return None


def render_tiles():
    """Render agents/*.png tiles + agents.png hero grid via sharp (librsvg)."""
    if shutil.which("node") is None:
        print("warn: node not found, skipping tile render", file=sys.stderr)
        return
    js = r"""
const sharp=require(process.env.NMOD+'/sharp'); const fs=require('fs'); const path=require('path');
const H=process.env.HOME, OUT=process.env.OUT, LIGHT={r:246,g:248,b:250,alpha:1};
const repos=@@REPOS@@, icon=@@ICON@@, ORDER=@@ORDER@@;
async function tile(dom,size){
  const repo=repos[dom], name=icon[dom]||dom;
  const dir=H+'/code/'+repo+'/icons';
  const files=fs.readdirSync(dir).filter(f=>f.endsWith('.svg'));
  const buf=fs.readFileSync(path.join(dir, files.sort()[0]));
  await sharp(buf,{density:300}).resize(size,size,{fit:'contain',background:{r:0,g:0,b:0,alpha:0}})
    .flatten({background:LIGHT}).png().toFile(path.join(OUT,dom+'.png'));
}
(async()=>{
  for(const d of ORDER) await tile(d,160);
  const S=160,G=8,COLS=6, rows=Math.ceil(ORDER.length/COLS);
  const W=COLS*S+(COLS-1)*G, Hh=rows*S+(rows-1)*G, comp=[];
  ORDER.forEach((k,i)=>comp.push({input:path.join(OUT,k+'.png'),top:Math.floor(i/COLS)*(S+G),left:(i%COLS)*(S+G)}));
  await sharp({create:{width:W,height:Hh,channels:4,background:{r:255,g:255,b:255,alpha:1}}})
    .composite(comp).png().toFile(path.join(OUT,'..','agents.png'));
  console.log('rendered', ORDER.length, 'tiles + agents.png ('+W+'x'+Hh+')');
})().catch(e=>{console.error('ERR',e.message);process.exit(1)});
""".replace("@@REPOS@@", json.dumps(REPOS)).replace("@@ICON@@", json.dumps(ICON_OVERRIDE)) \
     .replace("@@ORDER@@", json.dumps(list(REPOS.keys())))
    import os
    env = dict(os.environ)
    env["NMOD"] = str(CODE / "flynn-code" / "node_modules")  # sharp (librsvg) lives here
    env["HOME"] = str(HOME)
    env["OUT"] = str(AGENTS_DIR)
    AGENTS_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(["node", "-e", js], env=env, check=True)


# ---------------------------------------------------------------- design system
# "Engineering datasheet": cobalt title strip, white, black, pale cobalt zones.
# The README is plain markdown so it reads the same on GitHub and inside Daintree: one
# hero and one flow image that hold up on light and dark pages, rasterized to PNG (SVG
# stays as the editable source; nested data-URI icons are not trusted to GitHub's CSP).
ART_DIR = REPO_ROOT / "art"
SMALL_DIR = AGENTS_DIR / "small"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"
THEMES = {
    "light": dict(strip="#1240e0", stripInk="#ffffff", stripSub="#c8d3ff",
                  zone="#eef2ff", win="#ffffff", winEdge="#d5ddf7", bar="#f5f7ff",
                  tile="#ffffff", tileEdge="#e3e8f7", ink="#0b0f1a", sub="#5b6478",
                  chip="#f4f6fb", full="#1240e0", fullInk="#ffffff", core="#5b6478",
                  shadow="#1240e0", shadowOp="0.10", arrow="#1240e0"),
    "dark": dict(strip="#1240e0", stripInk="#ffffff", stripSub="#c8d3ff",
                 zone="#0a0d18", win="#121828", winEdge="#26304a", bar="#171e31",
                 tile="#182035", tileEdge="#26304a", ink="#eef2ff", sub="#97a2bd",
                 chip="#f4f6fb", full="#5b7cff", fullInk="#ffffff", core="#97a2bd",
                 shadow="#000000", shadowOp="0.45", arrow="#5b7cff"),
}
HERO_THEME, FLOW_THEME = "dark", "light"   # both read well on a light or a dark page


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
    """Alphabetical by display name; held (not yet published) agents go last."""
    return sorted(agents.values(), key=lambda a: (a["domain"] in HOLD, a["display"].lower()))


def pill(x, y, label, t, kind):
    w = 12 + len(label) * 7.4
    if kind == "full":
        return (f'<rect x="{x - w / 2:.1f}" y="{y}" width="{w:.1f}" height="20" rx="10" fill="{t["full"]}"/>'
                f'<text x="{x}" y="{y + 14}" text-anchor="middle" font-family="{SANS}" font-size="12" '
                f'font-weight="600" fill="{t["fullInk"]}">{label}</text>')
    dash = ' stroke-dasharray="3 3"' if kind == "held" else ""
    return (f'<rect x="{x - w / 2:.1f}" y="{y + 0.5}" width="{w:.1f}" height="19" rx="9.5" fill="none" '
            f'stroke="{t["core"]}"{dash}/>'
            f'<text x="{x}" y="{y + 14}" text-anchor="middle" font-family="{SANS}" font-size="12" '
            f'font-weight="600" fill="{t["core"]}">{label}</text>')


def hero_svg(agents, theme, n_pub):
    t = THEMES[theme]
    W, COLS = 1280, 6
    wx, wy, ww = 56, 196, 1168
    pad, gap, th = 24, 14, 150
    tw = (ww - 2 * pad - (COLS - 1) * gap) / COLS
    rows = -(-len(agents) // COLS)
    wh = 52 + pad + rows * th + (rows - 1) * gap + pad
    H = wy + wh + 40
    n_held = len(agents) - n_pub
    sub = (f"{n_pub} coding agents ready to install{', Flynn Code next' if n_held else ''}"
           " — on your own binary, login and subscription.")
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="{esc(", ".join(a["display"] for a in agents))}">',
         '<defs><filter id="s" x="-10%" y="-10%" width="120%" height="130%">'
         f'<feDropShadow dx="0" dy="18" stdDeviation="22" flood-color="{t["shadow"]}" flood-opacity="{t["shadowOp"]}"/>'
         '</filter></defs>',
         f'<rect width="{W}" height="{H}" fill="{t["zone"]}"/>',
         f'<rect width="{W}" height="280" fill="{t["strip"]}"/>',
         f'<text x="{W - 56}" y="138" text-anchor="end" font-family="{MONO}" font-size="120" font-weight="700" '
         f'fill="#ffffff" fill-opacity="0.08">&gt;_</text>',
         f'<text x="56" y="92" font-family="{SANS}" font-size="48" font-weight="700" fill="{t["stripInk"]}" '
         f'letter-spacing="-1" textLength="860" lengthAdjust="spacingAndGlyphs">Every agent CLI, one Daintree catalog</text>',
         f'<text x="56" y="134" font-family="{SANS}" font-size="21" fill="{t["stripSub"]}">{esc(sub)}</text>',
         f'<text x="56" y="168" font-family="{MONO}" font-size="16" fill="{t["stripSub"]}">'
         f'Settings → Plugins → Add a catalog</text>',
         f'<g filter="url(#s)"><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="16" fill="{t["win"]}" '
         f'stroke="{t["winEdge"]}"/></g>',
         f'<path d="M{wx} {wy + 16}a16 16 0 0 1 16-16h{ww - 32}a16 16 0 0 1 16 16v36H{wx}z" fill="{t["bar"]}"/>',
         f'<line x1="{wx}" y1="{wy + 52}" x2="{wx + ww}" y2="{wy + 52}" stroke="{t["winEdge"]}"/>']
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        o.append(f'<circle cx="{wx + 26 + i * 20}" cy="{wy + 26}" r="6" fill="{c}"/>')
    o.append(f'<text x="{wx + ww / 2}" y="{wy + 32}" text-anchor="middle" font-family="{SANS}" font-size="15" '
             f'font-weight="600" fill="{t["ink"]}">New agent</text>')
    o.append(f'<text x="{wx + ww - 24}" y="{wy + 32}" text-anchor="end" font-family="{SANS}" font-size="13" '
             f'fill="{t["sub"]}">{n_pub} published · sha256-pinned</text>')
    for i, a in enumerate(agents):
        r, c = divmod(i, COLS)
        x = wx + pad + c * (tw + gap)
        y = wy + 52 + pad + r * (th + gap)
        cx = x + tw / 2
        o.append(f'<rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="{th}" rx="12" fill="{t["tile"]}" '
                 f'stroke="{t["tileEdge"]}"/>')
        o.append(f'<rect x="{cx - 30:.1f}" y="{y + 12}" width="60" height="60" rx="14" fill="{t["chip"]}"/>')
        o.append(f'<image x="{cx - 21:.1f}" y="{y + 21}" width="42" height="42" '
                 f'href="{icon_data_uri(a["domain"])}" preserveAspectRatio="xMidYMid meet"/>')
        o.append(f'<text x="{cx:.1f}" y="{y + 94}" text-anchor="middle" font-family="{SANS}" font-size="16" '
                 f'font-weight="700" fill="{t["ink"]}">{esc(a["display"])}</text>')
        o.append(f'<text x="{cx:.1f}" y="{y + 113}" text-anchor="middle" font-family="{MONO}" font-size="13" '
                 f'fill="{t["sub"]}">{esc(a["cmd"])}</text>')
        kind = "held" if a["domain"] in HOLD else ("full" if a["full"] else "core")
        label = {"held": "Soon", "full": "Full", "core": "Core"}[kind]
        o.append(pill(cx, y + 122, label, t, kind))
    o.append("</svg>")
    return "\n".join(o) + "\n"


FLOW = [
    ("Add the catalog", "Paste one URL in", "Settings → Plugins"),
    ("Pick an agent", "Every CLI appears in", "your agent picker"),
    ("Verified install", "Versioned .dntr, checked", "against its sha256"),
    ("Your CLI, in a pane", "The real binary, with", "your own config"),
]


def flow_svg(theme):
    t = THEMES[theme]
    W, H, n, gap = 1280, 200, len(FLOW), 56
    bw = (W - 2 * 4 - (n - 1) * gap) / n
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         'aria-label="Add the catalog, pick an agent, verified install, your CLI in a pane">']
    for i, (title, l1, l2) in enumerate(FLOW):
        x = 4 + i * (bw + gap)
        last = i == n - 1
        fill = t["strip"] if last else t["tile"]
        ink = "#ffffff" if last else t["ink"]
        sub = t["stripSub"] if last else t["sub"]
        o.append(f'<rect x="{x:.1f}" y="4" width="{bw:.1f}" height="{H - 8}" rx="14" fill="{fill}" '
                 f'stroke="{t["strip"] if last else t["tileEdge"]}" stroke-width="1.5"/>')
        o.append(f'<circle cx="{x + 40:.1f}" cy="50" r="18" fill="{"#ffffff" if last else t["full"]}"/>')
        o.append(f'<text x="{x + 40:.1f}" y="56" text-anchor="middle" font-family="{SANS}" font-size="16" '
                 f'font-weight="700" fill="{t["strip"] if last else "#ffffff"}">{i + 1}</text>')
        o.append(f'<text x="{x + 24:.1f}" y="112" font-family="{SANS}" font-size="21" font-weight="700" '
                 f'fill="{ink}">{esc(title)}</text>')
        o.append(f'<text x="{x + 24:.1f}" y="142" font-family="{SANS}" font-size="16" fill="{sub}">{esc(l1)}</text>')
        o.append(f'<text x="{x + 24:.1f}" y="164" font-family="{SANS}" font-size="16" fill="{sub}">{esc(l2)}</text>')
        if not last:
            ax = x + bw + 12
            o.append(f'<path d="M{ax:.1f} {H / 2}h{gap - 30}m-9 -8l9 8l-9 8" fill="none" stroke="{t["arrow"]}" '
                     'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def small_tile_svg(domain):
    """64px tile: the icon on a rounded light chip, transparent outside (no white squares on dark)."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
            f'<rect x="2" y="2" width="60" height="60" rx="14" fill="#f4f6fb" stroke="#dfe4f0"/>'
            f'<image x="12" y="12" width="40" height="40" href="{icon_data_uri(domain)}" '
            f'preserveAspectRatio="xMidYMid meet"/></svg>')


def render_art(agents, n_pub):
    import tempfile
    ART_DIR.mkdir(parents=True, exist_ok=True)
    SMALL_DIR.mkdir(parents=True, exist_ok=True)
    for p in [*AGENTS_DIR.glob("*.png"), *SMALL_DIR.glob("*.png")]:
        if p.stem not in agents:   # tile of an agent that left the fleet
            p.unlink()
    (ART_DIR / "hero.svg").write_text(hero_svg(fleet_order(agents), HERO_THEME, n_pub))
    (ART_DIR / "flow.svg").write_text(flow_svg(FLOW_THEME))
    jobs = [(ART_DIR / "hero.svg", ART_DIR / "hero.png", 144), (ART_DIR / "flow.svg", ART_DIR / "flow.png", 144)]
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="gen_readme_"))
    for d in agents:
        (tmp / f"{d}.svg").write_text(small_tile_svg(d))
        jobs.append((tmp / f"{d}.svg", SMALL_DIR / f"{d}.png", 72))
    rasterize(jobs)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"wrote art/hero.{{svg,png}}, art/flow.{{svg,png}}, agents/small/*.png ({len(agents)} agents)")


# ---------------------------------------------------------------- README
GH = "https://github.com/Digital-Frontier-LDA"
BT = "\x60"


def plugin_repo(d):
    e = catalog_entry(d)
    return (e or {}).get("repo") or f"{GH}/daintree-plugin-{'flynn-code' if d == 'flynn' else d}"


def build_readme():
    agents = {d: load_agent(d) for d in REPOS}
    n_all = len(REPOS)
    n_pub = len(CATALOG["entries"])
    n_held = n_all - n_pub
    n_full = sum(1 for d, a in agents.items() if a["full"] and d not in HOLD)
    n_core = n_all - len(HOLD) - n_full
    held_names = " and ".join(agents[d]["display"] for d in REPOS if d in HOLD)
    base = CATALOG.get("baseUrl", "https://digital-frontier-lda.github.io/daintree-harness-catalog")
    url = f"{base}/catalog.json"
    render_art(agents, n_pub)
    order = fleet_order(agents)

    def badge(label, msg, color):
        q = lambda s: s.replace("-", "--").replace(" ", "%20").replace("≥", "%E2%89%A5").replace("·", "%C2%B7")
        return f"![{label}: {msg}](https://img.shields.io/badge/{q(label)}-{q(msg)}-{color}?style=flat-square)"

    live = f"{n_pub} live" + (f" · {n_held} soon" if n_held else "")
    L = [
        f"![{n_all} agent CLIs as Daintree agents: " + ", ".join(a["display"] for a in order) + "](./art/hero.png)",
        "",
        " ".join([badge("agents", live, "1240e0"), badge("Daintree", "≥ 0.54", "0b0f1a"),
                  badge("archives", "sha256 pinned", "0b0f1a")]),
        "",
        f"**{n_pub} agent CLIs you already use, one click away in Daintree**"
        + (f" ({held_names} next)." if n_held else ".")
        + " Each plugin launches the real CLI with your own config, login and subscription:"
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
        f"**Core** ({n_core}): launch and register, with Daintree's generic readiness check."
        + (f" **Soon** ({n_held}): packaged and validated, published after review." if n_held else ""),
        "",
        "| | Agent | Command | Install the CLI | Integration |",
        "|:-:|---|---|---|---|",
    ]
    for a in order:
        d = a["domain"]
        e = catalog_entry(d)
        if d in HOLD:
            depth = "Soon"
        else:
            depth = ("**Full**" if a["full"] else "Core") + (f" · [v{e['version']}]({e['url']})" if e else "")
        L.append(f"| ![](./agents/small/{d}.png) | [**{a['display']}**]({plugin_repo(d)}) | "
                 f"{BT}{a['cmd']}{BT} | {INSTALL[d]} | {depth} |")
    L += [
        "",
        "## What you get",
        "",
        "- **One catalog, every agent.** Add one URL and each harness shows up in the agent picker."
        f" No per-repo installs, no sideloading {BT}.dntr{BT} files by hand.",
        "- **A pane, not a wrapper.** The plugin registers the binary, declares interactive and headless"
        " launch forms, and hands the terminal straight to the agent.",
        "- **State-aware where it counts.** Full agents ship per-agent detection (boot-complete and prompt"
        " patterns) plus session resume.",
        "- **Verifiable installs.** Every archive is a versioned release asset in the plugin's own repo,"
        f" sha256-pinned in [{BT}catalog.json{BT}](./catalog.json).",
        "",
        "## For maintainers",
        "",
        f"All plugin repos live under [{BT}Digital-Frontier-LDA{BT}]({GH}). Archives follow Daintree's spec:"
        f" PKZIP, {BT}plugin.json{BT} as entry 0, lexicographic order, DOS-epoch timestamps.",
        "",
        f"**Flynn Code** is the reference integration: Digital Frontier's own branded Pi fork, whose default"
        f" inference backend is the Flynn gateway ({BT}api.flynn.digitalfrontier.so{BT}). It is the template for"
        " routing any agent here through Flynn, and joins the public catalog once its review merges.",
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
    skip_render = "--readme" in sys.argv[1:]
    if not skip_render:
        render_tiles()
    out = build_readme()
    (REPO_ROOT / "README.md").write_text(out)
    print(f"wrote README.md ({len(out.splitlines())} lines)")


if __name__ == "__main__":
    main()
