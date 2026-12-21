![18 agent CLIs as Daintree agents: Auggie, Cline, Continue CLI, Factory Droid, Hermes, Kilo, Letta Code, Mastra Code, MiMo Code, MiniMax Code, MusePi, Oh My Pi, Oh Your Pi, OpenClaw, Pi, Qoder, Rovo Dev, Flynn Code](./art/hero.png)

![agents: 17 live · 1 soon](https://img.shields.io/badge/agents-17%20live%20%C2%B7%201%20soon-1240e0?style=flat-square) ![Daintree: ≥ 0.54](https://img.shields.io/badge/Daintree-%E2%89%A5%200.54-0b0f1a?style=flat-square) ![archives: sha256 pinned](https://img.shields.io/badge/archives-sha256%20pinned-0b0f1a?style=flat-square)

**17 agent CLIs you already use, one click away in Daintree** (Flynn Code next). Each plugin launches the real CLI with your own config, login and subscription: no proxy, no re-auth, no bundled model.

## Add the catalog

![Add the catalog, pick an agent, verified install, your CLI in a pane](./art/flow.png)

In Daintree, open **Settings → Plugins → Add a catalog** and paste:

```
https://digital-frontier-lda.github.io/daintree-harness-catalog/catalog.json
```

Every install shows its preview first. Nothing runs until you pick an agent.

## The 18 agents

**Full** (5): Daintree knows when the agent is ready and resumes your last session. **Core** (12): launch and register, with Daintree's generic readiness check. **Soon** (1): packaged and validated, published after review.

| | Agent | Command | Install the CLI | Integration |
|:-:|---|---|---|---|
| ![](./agents/small/auggie.png) | [**Auggie**](https://github.com/Digital-Frontier-LDA/daintree-plugin-auggie) | `auggie` | `npm i -g @augmentcode/auggie` | Core · [v0.6.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-auggie/releases/download/v0.6.0/digitalfrontier.auggie-0.6.0.dntr) |
| ![](./agents/small/cline.png) | [**Cline**](https://github.com/Digital-Frontier-LDA/daintree-plugin-cline) | `cline` | `npm i -g cline` | Core · [v0.5.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-cline/releases/download/v0.5.0/digitalfrontier.cline-0.5.0.dntr) |
| ![](./agents/small/continue.png) | [**Continue CLI**](https://github.com/Digital-Frontier-LDA/daintree-plugin-continue) | `cn` | `npm i -g @continuedev/cli` | Core · [v0.4.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-continue/releases/download/v0.4.0/digitalfrontier.continue-0.4.0.dntr) |
| ![](./agents/small/droid.png) | [**Factory Droid**](https://github.com/Digital-Frontier-LDA/daintree-plugin-droid) | `droid` | `npm i -g droid` | Core · [v0.5.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-droid/releases/download/v0.5.0/digitalfrontier.droid-0.5.0.dntr) |
| ![](./agents/small/hermes.png) | [**Hermes**](https://github.com/Digital-Frontier-LDA/daintree-plugin-hermes) | `hermes` | `pip install hermes-agent` | **Full** · [v0.4.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-hermes/releases/download/v0.4.0/digitalfrontier.hermes-0.4.0.dntr) |
| ![](./agents/small/kilo.png) | [**Kilo**](https://github.com/Digital-Frontier-LDA/daintree-plugin-kilo) | `kilo` | `npm i -g @kilocode/cli` | Core · [v0.6.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-kilo/releases/download/v0.6.0/digitalfrontier.kilo-0.6.0.dntr) |
| ![](./agents/small/letta.png) | [**Letta Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-letta) | `letta` | `npm i -g @letta-ai/letta-code` | Core · [v0.5.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-letta/releases/download/v0.5.0/digitalfrontier.letta-0.5.0.dntr) |
| ![](./agents/small/mastracode.png) | [**Mastra Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-mastracode) | `mastracode` | `npm i -g mastracode` | Core · [v0.5.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-mastracode/releases/download/v0.5.0/digitalfrontier.mastracode-0.5.0.dntr) |
| ![](./agents/small/mimo-code.png) | [**MiMo Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-mimo-code) | `mimo` | [XiaomiMiMo/MiMo-Code](https://github.com/XiaomiMiMo/MiMo-Code) | Core · [v0.4.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-mimo-code/releases/download/v0.4.0/digitalfrontier.mimo-code-0.4.0.dntr) |
| ![](./agents/small/minimax-code.png) | [**MiniMax Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-minimax-code) | `mcode` | `npm i -g @minimax-ai/code` | Core · [v0.4.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-minimax-code/releases/download/v0.4.0/digitalfrontier.minimax-code-0.4.0.dntr) |
| ![](./agents/small/musepi.png) | [**MusePi**](https://github.com/Digital-Frontier-LDA/daintree-plugin-musepi) | `musepi` | [MuseLinn/MusePi](https://github.com/MuseLinn/MusePi) | **Full** · [v0.3.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-musepi/releases/download/v0.3.0/digitalfrontier.musepi-0.3.0.dntr) |
| ![](./agents/small/omp.png) | [**Oh My Pi**](https://github.com/Digital-Frontier-LDA/daintree-plugin-omp) | `omp` | `npm i -g @oh-my-pi/pi-coding-agent` | **Full** · [v0.4.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-omp/releases/download/v0.4.0/digitalfrontier.omp-0.4.0.dntr) |
| ![](./agents/small/oyp.png) | [**Oh Your Pi**](https://github.com/Digital-Frontier-LDA/daintree-plugin-oyp) | `oyp` | [Alex1990/oh-your-pi](https://github.com/Alex1990/oh-your-pi) | **Full** · [v0.6.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-oyp/releases/download/v0.6.0/digitalfrontier.oyp-0.6.0.dntr) |
| ![](./agents/small/openclaw.png) | [**OpenClaw**](https://github.com/Digital-Frontier-LDA/daintree-plugin-openclaw) | `openclaw` | `npm i -g openclaw` | Core · [v0.4.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-openclaw/releases/download/v0.4.0/digitalfrontier.openclaw-0.4.0.dntr) |
| ![](./agents/small/pi.png) | [**Pi**](https://github.com/Digital-Frontier-LDA/daintree-plugin-pi) | `pi` | `npm i -g @earendil-works/pi-coding-agent` | **Full** · [v0.3.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-pi/releases/download/v0.3.0/digitalfrontier.pi-0.3.0.dntr) |
| ![](./agents/small/qoder.png) | [**Qoder**](https://github.com/Digital-Frontier-LDA/daintree-plugin-qoder) | `qoder` | `npm i -g @qoder-ai/qodercli` | Core · [v0.4.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-qoder/releases/download/v0.4.0/digitalfrontier.qoder-0.4.0.dntr) |
| ![](./agents/small/rovo-dev.png) | [**Rovo Dev**](https://github.com/Digital-Frontier-LDA/daintree-plugin-rovo-dev) | `acli` | Atlassian CLI, then `acli rovodev` | Core · [v0.5.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-rovo-dev/releases/download/v0.5.0/digitalfrontier.rovo-dev-0.5.0.dntr) |
| ![](./agents/small/flynn.png) | [**Flynn Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-flynn-code) | `flynn` | Digital Frontier's own harness | Soon |

## What you get

- **One catalog, every agent.** Add one URL and each harness shows up in the agent picker. No per-repo installs, no sideloading `.dntr` files by hand.
- **A pane, not a wrapper.** The plugin registers the binary, declares interactive and headless launch forms, and hands the terminal straight to the agent.
- **State-aware where it counts.** Full agents ship per-agent detection (boot-complete and prompt patterns) plus session resume.
- **Verifiable installs.** Every archive is a versioned release asset in the plugin's own repo, sha256-pinned in [`catalog.json`](./catalog.json).

## For maintainers

All plugin repos live under [`Digital-Frontier-LDA`](https://github.com/Digital-Frontier-LDA). Archives follow Daintree's spec: PKZIP, `plugin.json` as entry 0, lexicographic order, DOS-epoch timestamps.

**Flynn Code** is the reference integration: Digital Frontier's own branded Pi fork, whose default inference backend is the Flynn gateway (`api.flynn.digitalfrontier.so`). It is the template for routing any agent here through Flynn, and joins the public catalog once its review merges.

This page, `art/` and `agents/` are generated from each plugin's `plugin.json` and brand icon by `harness2-factory` via `tools/gen_readme.py` (with `tools/build_fleet.py` and `tools/dntr_pack.py`). Edit the source, then regenerate:

```sh
python3 tools/gen_readme.py            # README, art and tiles
python3 tools/gen_readme.py --readme   # README and art only
```

