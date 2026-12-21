# Digital Frontier · Daintree Agent Catalog

> **Every agent CLI you already use, registered as a first-class Daintree agent.**
> One catalog, one line to add, eighteen harnesses — running on *your* existing
> config, login and subscription. No proxy, no re-auth, no bundled model.

![The 18 supported agents](./agents.png)

17 harnesses are published today; all 18 are packaged and validated.

---

## What you get

- **One click, eighteen agents.** Add the catalog once and every harness below is one
  tap away in your Daintree agent picker — no per-repo installs, no manual `.dntr`
  sideloading.
- **Your setup, untouched.** Each plugin runs the real binary with *your* existing config,
  login and subscription. No proxy in front of it, no bundled model, nothing to re-auth.
- **A pane, not a wrapper.** The plugin registers the CLI, launches it, and hands the
  terminal straight back to the agent — interactive and headless, side by side.
- **State-aware where it counts.** Where a harness exposes real signals, Daintree knows
  when it's ready, when you've typed, and how to resume the session you were in.
- **Trusted by default.** Every archive is a versioned release asset in the agent's own
  GitHub repo, **sha256-pinned** in the catalog — you see exactly what you install.

## Add the catalog

**Settings → Plugins → *Add a catalog* →**

```
https://digital-frontier-lda.github.io/daintree-harness-catalog/catalog.json
```

That's it. Every install shows its preview first.

## Why it's a thin plugin

An entry doesn't wrap or proxy the CLI. It registers the binary on your `PATH`,
declares the launch forms, hands the pane straight back to the agent, and — where
the agent has real state signals — detects when it's ready and how to resume a
session. Packaging is spec-compliant (PKZIP, `plugin.json` entry 0, lexicographic,
DOS-epoch) per Daintree's `distribution.md` + `PluginArchive.ts`.

## The 18 agents

| Agent | CLI | Install the CLI | Integration |
|---|---|---|---|
| <img src="./agents/auggie.png" width="30" alt="Auggie" align="middle"> **Auggie** | `auggie` | `npm i -g @augmentcode/auggie` | ⚙️ **Core** |
| <img src="./agents/cline.png" width="30" alt="Cline" align="middle"> **Cline** | `cline` | `npm i -g cline` | ⚙️ **Core** |
| <img src="./agents/continue.png" width="30" alt="Continue CLI" align="middle"> **Continue CLI** | `cn` | `npm i -g @continuedev/cli` | ⚙️ **Core** |
| <img src="./agents/droid.png" width="30" alt="Factory Droid" align="middle"> **Factory Droid** | `droid` | `npm i -g droid` | ⚙️ **Core** |
| <img src="./agents/hermes.png" width="30" alt="Hermes" align="middle"> **Hermes** | `hermes` | `pip install hermes-agent` | ✅ **Full** |
| <img src="./agents/kilo.png" width="30" alt="Kilo" align="middle"> **Kilo** | `kilo` | `npm i -g @kilocode/cli` | ⚙️ **Core** |
| <img src="./agents/letta.png" width="30" alt="Letta Code" align="middle"> **Letta Code** | `letta` | `npm i -g @letta-ai/letta-code` | ⚙️ **Core** |
| <img src="./agents/mastracode.png" width="30" alt="Mastra Code" align="middle"> **Mastra Code** | `mastracode` | [mastra-ai/mastra](https://github.com/mastra-ai/mastra) | ⚙️ **Core** |
| <img src="./agents/mimo-code.png" width="30" alt="MiMo Code" align="middle"> **MiMo Code** | `mimo` | [XiaomiMiMo/MiMo-Code](https://github.com/XiaomiMiMo/MiMo-Code) | ⚙️ **Core** |
| <img src="./agents/minimax-code.png" width="30" alt="MiniMax Code" align="middle"> **MiniMax Code** | `mcode` | `npm i -g @minimax-ai/code` | ⚙️ **Core** |
| <img src="./agents/musepi.png" width="30" alt="MusePi" align="middle"> **MusePi** | `musepi` | [MuseLinn/MusePi](https://github.com/MuseLinn/MusePi) | ✅ **Full** |
| <img src="./agents/omp.png" width="30" alt="Oh My Pi" align="middle"> **Oh My Pi** | `omp` | `npm i -g @oh-my-pi/pi-coding-agent` | ✅ **Full** |
| <img src="./agents/openclaw.png" width="30" alt="OpenClaw" align="middle"> **OpenClaw** | `openclaw` | `npm i -g openclaw` | ⚙️ **Core** |
| <img src="./agents/oyp.png" width="30" alt="Oh Your Pi" align="middle"> **Oh Your Pi** | `oyp` | [Alex1990/oh-your-pi](https://github.com/Alex1990/oh-your-pi) | ✅ **Full** |
| <img src="./agents/pi.png" width="30" alt="Pi" align="middle"> **Pi** | `pi` | `npm i -g @earendil-works/pi-coding-agent` | ✅ **Full** |
| <img src="./agents/qoder.png" width="30" alt="Qoder" align="middle"> **Qoder** | `qoder` | `npm i -g @qoder-ai/qodercli` | ⚙️ **Core** |
| <img src="./agents/rovo-dev.png" width="30" alt="Rovo Dev" align="middle"> **Rovo Dev** | `acli` | PATH-only (pre-installed `acli`) | ⚙️ **Core** |
| <img src="./agents/flynn.png" width="30" alt="Flynn Code" align="middle"> **Flynn Code** | `flynn` | Digital Frontier's own harness | ✅ **Full** · 🔒 held (ships after review merges) |

**Integration** = how deeply Daintree understands the agent:

- **Full** — per-agent terminal detection (boot-complete + prompt patterns),
  session resume, and both interactive & headless launch forms.
- **Core** — both launch forms + CLI/PATH registration, using Daintree's generic
  terminal heuristic for readiness (the agent exposes no reliable ready/resume signal).

### Flynn Code — the reference integration

**Flynn Code** is the catalog author's own harness: a branded Pi fork whose default
inference backend is the Flynn gateway (`api.flynn.digitalfrontier.so`), so it is the
reference for routing any of these agents through Flynn. It is owner-held and ships to
the public catalog after its review PR merges.

## Where they live

All eighteen plugin repos live under
[`Digital-Frontier-LDA`](https://github.com/Digital-Frontier-LDA). The catalog, the
per-plugin `.dntr` archives, and the brand grid above are generated by
`harness2-factory` and rebuilt by `tools/build_fleet.py`, `tools/dntr_pack.py` and
this file, `tools/gen_readme.py` — edit the source of truth, regenerate the page.

