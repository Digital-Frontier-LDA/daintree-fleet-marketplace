<div align="center">

# Digital Frontier harness catalog for Daintree

Plugins that add coding-agent CLIs to [Daintree](https://daintree.org). Add the catalog once, then install any agent from inside Daintree.

![in the catalog: 16](https://img.shields.io/badge/in%20the%20catalog-16-163325?style=flat-square&labelColor=292828) ![Daintree: ≥ 0.54](https://img.shields.io/badge/Daintree-%E2%89%A5%200.54-163325?style=flat-square&labelColor=292828) ![archives: sha256 pinned](https://img.shields.io/badge/archives-sha256%20pinned-163325?style=flat-square&labelColor=292828)

[Catalog page](https://digital-frontier-lda.github.io/daintree-harness-catalog/) · [Add the catalog](#add-the-catalog) · [Agents](#the-agents) · [FAQ](#faq)

[![The catalog page: a searchable list of agents, each with an Install in Daintree button](./art/catalog-page.png)](https://digital-frontier-lda.github.io/daintree-harness-catalog/)

</div>

**[Browse and install plugins one click at a time →](https://digital-frontier-lda.github.io/daintree-harness-catalog/)** Search every plugin on the catalog page, see its SHA-256 checksum, and click **Install in Daintree**: Daintree opens with a preview for you to confirm.

## Add the catalog

In Daintree, open **Settings → Plugins → Add a catalog** and paste:

```
https://digital-frontier-lda.github.io/daintree-harness-catalog/catalog.json
```

Every install shows its preview first. Nothing runs until you pick an agent.

![Add the catalog, pick an agent, verified install, your CLI in a pane](./art/flow.svg)

## What you get

**16 agent CLIs in the catalog.** Each plugin launches the real CLI with your own config, login and subscription: no proxy, no re-auth, no bundled model.

- **One catalog.** Add one URL and install any plugin it lists. No per-repo installs, no sideloading `.dntr` files by hand.
- **A pane, not a wrapper.** The plugin registers the binary and how to launch it, then hands the terminal straight to the agent.
- **State-aware where it counts.** Full agents ship per-agent detection (boot-complete and prompt patterns) plus session resume.
- **Verifiable installs.** Every archive in the catalog is a versioned release asset in the plugin's own repo, sha256-pinned in [`catalog.json`](./catalog.json). [Is the download safe?](#is-the-download-safe)

## The agents

**Full** (4): Daintree knows when the agent is ready and resumes your last session. **Core** (12): launch and register, with Daintree's generic readiness check. A version link is the plugin archive this catalog installs.

| &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | Agent | Command | Install the CLI | Integration |
|:-:|---|---|---|---|
| ![](./agents/flynn.svg) | [**Flynn Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-flynn-code) | `flynn` | `npm install -g @digitalfrontier/flynn-code` | **Full** · [v0.2.0](https://github.com/Digital-Frontier-LDA/daintree-plugin-flynn-code/releases/download/v0.2.0/digitalfrontier.flynn-0.2.0.dntr) |
| ![](./agents/auggie.svg) | [**Auggie**](https://github.com/Digital-Frontier-LDA/daintree-plugin-auggie) | `auggie` | `npm i -g @augmentcode/auggie` | Core · [v0.6.2](https://github.com/Digital-Frontier-LDA/daintree-plugin-auggie/releases/download/v0.6.2/digitalfrontier.auggie-0.6.2.dntr) |
| ![](./agents/cline.svg) | [**Cline**](https://github.com/Digital-Frontier-LDA/daintree-plugin-cline) | `cline` | `npm i -g cline` | Core · [v0.5.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-cline/releases/download/v0.5.1/digitalfrontier.cline-0.5.1.dntr) |
| ![](./agents/continue.svg) | [**Continue CLI**](https://github.com/Digital-Frontier-LDA/daintree-plugin-continue) | `cn` | `npm i -g @continuedev/cli` | Core · [v0.4.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-continue/releases/download/v0.4.1/digitalfrontier.continue-0.4.1.dntr) |
| ![](./agents/droid.svg) | [**Factory Droid**](https://github.com/Digital-Frontier-LDA/daintree-plugin-droid) | `droid` | `npm i -g droid` | Core · [v0.5.2](https://github.com/Digital-Frontier-LDA/daintree-plugin-droid/releases/download/v0.5.2/digitalfrontier.droid-0.5.2.dntr) |
| ![](./agents/hermes.svg) | [**Hermes**](https://github.com/Digital-Frontier-LDA/daintree-plugin-hermes) | `hermes` | `pip install hermes-agent` | **Full** · [v0.4.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-hermes/releases/download/v0.4.1/digitalfrontier.hermes-0.4.1.dntr) |
| ![](./agents/kilo.svg) | [**Kilo**](https://github.com/Digital-Frontier-LDA/daintree-plugin-kilo) | `kilo` | `npm i -g @kilocode/cli` | Core · [v0.6.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-kilo/releases/download/v0.6.1/digitalfrontier.kilo-0.6.1.dntr) |
| ![](./agents/letta.svg) | [**Letta Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-letta) | `letta` | `npm i -g @letta-ai/letta-code` | Core · [v0.5.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-letta/releases/download/v0.5.1/digitalfrontier.letta-0.5.1.dntr) |
| ![](./agents/mastracode.svg) | [**Mastra Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-mastracode) | `mastracode` | `npm i -g mastracode` | Core · [v0.5.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-mastracode/releases/download/v0.5.1/digitalfrontier.mastracode-0.5.1.dntr) |
| ![](./agents/mimo-code.svg) | [**MiMo Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-mimo-code) | `mimo` | [XiaomiMiMo/MiMo-Code](https://github.com/XiaomiMiMo/MiMo-Code) | Core · [v0.5.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-mimo-code/releases/download/v0.5.1/digitalfrontier.mimo-code-0.5.1.dntr) |
| ![](./agents/minimax-code.svg) | [**MiniMax Code**](https://github.com/Digital-Frontier-LDA/daintree-plugin-minimax-code) | `mcode` | `npm i -g @minimax-ai/code` | Core · [v0.5.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-minimax-code/releases/download/v0.5.1/digitalfrontier.minimax-code-0.5.1.dntr) |
| ![](./agents/omp.svg) | [**Oh My Pi**](https://github.com/Digital-Frontier-LDA/daintree-plugin-omp) | `omp` | `npm i -g @oh-my-pi/pi-coding-agent` | **Full** · [v0.5.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-omp/releases/download/v0.5.1/digitalfrontier.omp-0.5.1.dntr) |
| ![](./agents/openclaw.svg) | [**OpenClaw**](https://github.com/Digital-Frontier-LDA/daintree-plugin-openclaw) | `openclaw` | `npm i -g openclaw` | Core · [v0.4.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-openclaw/releases/download/v0.4.1/digitalfrontier.openclaw-0.4.1.dntr) |
| ![](./agents/pi.svg) | [**Pi**](https://github.com/Digital-Frontier-LDA/daintree-plugin-pi) | `pi` | `npm i -g @earendil-works/pi-coding-agent` | **Full** · [v0.3.2](https://github.com/Digital-Frontier-LDA/daintree-plugin-pi/releases/download/v0.3.2/digitalfrontier.pi-0.3.2.dntr) |
| ![](./agents/qoder.svg) | [**Qoder**](https://github.com/Digital-Frontier-LDA/daintree-plugin-qoder) | `qoder` | `npm i -g @qoder-ai/qodercli` | Core · [v0.4.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-qoder/releases/download/v0.4.1/digitalfrontier.qoder-0.4.1.dntr) |
| ![](./agents/rovo-dev.svg) | [**Rovo Dev**](https://github.com/Digital-Frontier-LDA/daintree-plugin-rovo-dev) | `acli` | Atlassian CLI, then `acli rovodev` | Core · [v0.5.1](https://github.com/Digital-Frontier-LDA/daintree-plugin-rovo-dev/releases/download/v0.5.1/digitalfrontier.rovo-dev-0.5.1.dntr) |

## FAQ

### I installed the plugin. Why isn't the agent ready?

The plugin only adds the agent to Daintree; you also install the agent's own CLI: follow the **Install the CLI** column above. Until Daintree finds a CLI it can run, it shows the agent as **Not installed** or **Needs setup**. If it still says **Not installed** after that, open **Settings → CLI agents** and select **Re-check**. If that doesn't help, check that the CLI is on your PATH, the list of folders your computer searches for commands: open a new terminal and type the agent's command from the table. If the terminal can't find it, reinstall the CLI. Then restart Daintree. [Agent status](https://daintree.org/docs/agents/installing-and-launching) · [Troubleshooting](https://daintree.org/docs/troubleshooting)

### How do I install a plugin?

Add the catalog as shown above, then open the Plugin Manager in Daintree, select **Browse** and pick the plugin. You can also select **Install in Daintree** on the [catalog page](https://digital-frontier-lda.github.io/daintree-harness-catalog/), or paste a `.dntr` link from the table into **Install plugin → Install from URL**. [Installing a plugin](https://daintree.org/docs/plugins)

### Where do I find the agent after I install it?

In Daintree's launcher, which opens from the toolbar or from the dock's **+** button. Type the agent's name to find it; if its row is marked **Setup**, select it to see what is missing. [Launching an agent](https://daintree.org/docs/agents/installing-and-launching)

### Why does the agent ask me to sign in?

Each CLI has its own account or API key, separate from Daintree. Sign in the way that CLI asks you to. [Installing agents](https://daintree.org/docs/agents/installing-and-launching)

### How do I update?

Plugins never update on their own: in the Plugin Manager, select **Update all**, or select one plugin and click its refresh button. The agent's CLI is separate, so update it the way its maker describes; Daintree picks up the new version without a restart. [Plugin updates](https://daintree.org/docs/plugins) · [Agent CLI updates](https://daintree.org/docs/updates)

### How do I remove a plugin?

Select it in the Plugin Manager and uninstall it. Its settings and stored data are kept unless you tick **Also delete its settings, connected accounts, and stored data**. [Uninstall](https://daintree.org/docs/plugins)

### Is the download safe?

Plugin archives are not signed, and Daintree does not verify who published them. Each entry in this catalog pins a sha256, and Daintree checks the download against it when you install from the catalog or the catalog page. Pasting a `.dntr` link into **Install from URL** skips that check. A match shows the file is the one listed here, not that its code is safe, so install only from sources you trust. [Trust and capabilities](https://daintree.org/docs/plugins/trust-and-capabilities)
