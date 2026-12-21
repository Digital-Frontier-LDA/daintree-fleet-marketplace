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
  - agents.png              the hero grid (6 cols)
  - README.md               marketing front page + per-agent logo + status table

The "Integration" column is computed, not asserted: an agent is **Full** when its
plugin carries per-agent terminal detection (boot-complete + prompt patterns) AND
session resume AND both launch forms; otherwise **Core** (both launch forms + CLI
registration, Daintree's generic terminal heuristic). Regenerate with:
    python3 tools/gen_readme.py            # README + tiles + hero grid
    python3 tools/gen_readme.py --readme   # README only (skip re-render)
"""
import json
import pathlib
import shutil
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
AGENTS_DIR = REPO_ROOT / "agents"
CATALOG = json.loads((REPO_ROOT / "catalog.json").read_text())

# canonical fleet order (also the hero-grid order); domain -> local plugin repo
REPOS = {
    "auggie": "daintree-plugin-auggie", "cline": "daintree-plugin-cline",
    "continue": "daintree-plugin-continue", "droid": "daintree-plugin-droid-harness-20261212",
    "hermes": "daintree-plugin-hermes", "kilo": "daintree-plugin-kilo-harness-20261212",
    "letta": "daintree-plugin-letta", "mastracode": "daintree-plugin-mastracode",
    "mimo-code": "daintree-plugin-mimo-code", "minimax-code": "daintree-plugin-minimax-code",
    "musepi": "daintree-plugin-musepi", "omp": "daintree-plugin-omp",
    "openclaw": "daintree-plugin-openclaw", "oyp": "daintree-plugin-oyp",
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
    "mastracode": "[mastra-ai/mastra](https://github.com/mastra-ai/mastra)",
    "mimo-code": "[XiaomiMiMo/MiMo-Code](https://github.com/XiaomiMiMo/MiMo-Code)",
    "minimax-code": "`npm i -g @minimax-ai/code`",
    "musepi": "[MuseLinn/MusePi](https://github.com/MuseLinn/MusePi)",
    "omp": "`npm i -g @oh-my-pi/pi-coding-agent`",
    "openclaw": "`npm i -g openclaw`",
    "oyp": "[Alex1990/oh-your-pi](https://github.com/Alex1990/oh-your-pi)",
    "pi": "`npm i -g @earendil-works/pi-coding-agent`",
    "qoder": "`npm i -g @qoder-ai/qodercli`",
    "rovo-dev": "PATH-only (pre-installed `acli`)",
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


def badge(domain, size=30):
    return f'<img src="./agents/{domain}.png" width="{size}" alt="{load_agent(domain)["display"]}" align="middle">'


def status_cell(a):
    depth = "✅ **Full**" if a["full"] else "⚙️ **Core**"
    held = " · 🔒 held (ships after review merges)" if a["domain"] in HOLD else ""
    return f"{depth}{held}"


def build_readme():
    agents = {d: load_agent(d) for d in REPOS}
    n_full = sum(1 for d, a in agents.items() if a["full"] and d not in HOLD)
    n_core = len(REPOS) - len(HOLD) - n_full
    n_pub = len(CATALOG["entries"])
    base = CATALOG.get("baseUrl", "https://digital-frontier-lda.github.io/daintree-harness-catalog")

    L = []
    L.append("# Digital Frontier · Daintree Agent Catalog")
    L.append("")
    L.append("> **Every agent CLI you already use, registered as a first-class Daintree agent.**")
    L.append("> One catalog, one line to add, eighteen harnesses — running on *your* existing")
    L.append("> config, login and subscription. No proxy, no re-auth, no bundled model.")
    L.append("")
    L.append("![The 18 supported agents](./agents.png)")
    L.append("")
    L.append(f"{n_pub} harnesses are published today; all {len(REPOS)} are packaged and validated.")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## What you get")
    L.append("")
    L.append("- **One click, eighteen agents.** Add the catalog once and every harness below is one")
    L.append("  tap away in your Daintree agent picker — no per-repo installs, no manual `.dntr`")
    L.append("  sideloading.")
    L.append("- **Your setup, untouched.** Each plugin runs the real binary with *your* existing config,")
    L.append("  login and subscription. No proxy in front of it, no bundled model, nothing to re-auth.")
    L.append("- **A pane, not a wrapper.** The plugin registers the CLI, launches it, and hands the")
    L.append("  terminal straight back to the agent — interactive and headless, side by side.")
    L.append("- **State-aware where it counts.** Where a harness exposes real signals, Daintree knows")
    L.append("  when it's ready, when you've typed, and how to resume the session you were in.")
    L.append(f"- **Trusted by default.** Every archive is a versioned release asset in the agent's own")
    L.append("  GitHub repo, **sha256-pinned** in the catalog — you see exactly what you install.")
    L.append("")
    L.append("## Add the catalog")
    L.append("")
    L.append("**Settings → Plugins → *Add a catalog* →**")
    L.append("")
    L.append(f"```")
    L.append(f"{base}/catalog.json")
    L.append(f"```")
    L.append("")
    L.append("That's it. Every install shows its preview first.")
    L.append("")
    L.append("## Why it's a thin plugin")
    L.append("")
    L.append("An entry doesn't wrap or proxy the CLI. It registers the binary on your `PATH`,")
    L.append("declares the launch forms, hands the pane straight back to the agent, and — where")
    L.append("the agent has real state signals — detects when it's ready and how to resume a")
    L.append("session. Packaging is spec-compliant (PKZIP, `plugin.json` entry 0, lexicographic,")
    L.append("DOS-epoch) per Daintree's `distribution.md` + `PluginArchive.ts`.")
    L.append("")
    L.append("## The 18 agents")
    L.append("")
    L.append("| Agent | CLI | Install the CLI | Integration |")
    L.append("|---|---|---|---|")
    for d in REPOS:
        a = agents[d]
        L.append(f"| {badge(d)} **{a['display']}** | `{a['cmd']}` | {INSTALL[d]} | {status_cell(a)} |")
    L.append("")
    L.append("**Integration** = how deeply Daintree understands the agent:")
    L.append("")
    L.append("- **Full** — per-agent terminal detection (boot-complete + prompt patterns),")
    L.append("  session resume, and both interactive & headless launch forms.")
    L.append("- **Core** — both launch forms + CLI/PATH registration, using Daintree's generic")
    L.append("  terminal heuristic for readiness (the agent exposes no reliable ready/resume signal).")
    L.append("")
    L.append("### Flynn Code — the reference integration")
    L.append("")
    L.append("**Flynn Code** is the catalog author's own harness: a branded Pi fork whose default")
    L.append("inference backend is the Flynn gateway (`api.flynn.digitalfrontier.so`), so it is the")
    L.append("reference for routing any of these agents through Flynn. It is owner-held and ships to")
    L.append("the public catalog after its review PR merges.")
    L.append("")
    L.append("## Where they live")
    L.append("")
    L.append("All eighteen plugin repos live under")
    L.append("[`Digital-Frontier-LDA`](https://github.com/Digital-Frontier-LDA). The catalog, the")
    L.append("per-plugin `.dntr` archives, and the brand grid above are generated by")
    L.append("`harness2-factory` and rebuilt by `tools/build_fleet.py`, `tools/dntr_pack.py` and")
    L.append("this file, `tools/gen_readme.py` — edit the source of truth, regenerate the page.")
    L.append("")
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
