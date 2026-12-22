<p align="center">
  <img src="assets/banner.png" alt="Harness Agent" width="100%">
</p>

<h1 align="center">Harness Agent ☤</h1>

<p align="center">
  <strong>Custom AI agent build with Telegram + Bale bots, full bot control panel, Persian/English bot UI, keyless free models and relay blocking.</strong>
</p>

<p align="center">
  <a href="https://github.com/Mohammad-amin-sabouhi/hermes-agent">GitHub</a> ·
  <a href="https://github.com/Mohammad-amin-sabouhi/hermes-agent/issues">Issues</a> ·
  <a href="LICENSE">MIT</a>
</p>

<p align="center" dir="ltr"><strong>English</strong> · <a href="README.es.md">Español</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ur-pk.md">اردو</a></p>

## توضیحات فارسی

**هارنس ایجنت** یک نسخه کاستوم از پروژه Hermes Agent است که برای کنترل کامل از طریق بات‌های **تلگرام** و **بله** ساخته شده است.

- نصب فقط از همین ریپو انجام می‌شود؛ دستورهای نصب پایین نسخه کاستوم را نصب می‌کنند، نه هرمس اصلی.
- پنل کامل ایجنت داخل بات با دکمه‌های شیشه‌ای رنگی: `/panel` یا `/menu`.
- زبان بات: فارسی و انگلیسی. زبان CLI انگلیسی می‌ماند.
- مدل‌ها و ابزارهای متنی رایگان بدون کلید API: پاک‌سازی، ویرایش، مرتب‌سازی، خلاصه، ترجمه و تبدیل به Markdown.
- اتصال‌های سرورهای واسط (ریلی) به‌صورت پیش‌فرض قطع است.
- بخش‌های ویندوز و اندروید پروژه حذف نشده‌اند.

## Harness customization (this fork)

This build is rebranded and customized as **Harness Agent**:

- **Telegram + Bale bots** with the same full control panel. Bale uses its Telegram-compatible Bot API (`https://tapi.bale.ai`) over long polling: set `BALE_BOT_TOKEN` (from BotFather in Bale) and run the gateway.
- **Control the whole agent from the bot** with colored inline ("glass") buttons: open `/panel` (or `/menu`). Manage models, keyless free models, language, settings, tools, speed, status and defaults.
- **Bot language selector**: Persian (فارسی) and English. Stored in `harness.bot_language`; the CLI stays English-only.
- **Keyless free models**: provider `harness-free` (Kilo AI Gateway free models — no API key, tool calling — plus JarvisClaw, API AI Free, OVHcloud and local Ollama / LM Studio) and quick text tools: `/clean`, `/edit`, `/sort`, `/summary`, `/translate`, `/markdown`. Several lightweight endpoints are raced and the fastest answer wins; clean/sort fall back to instant local logic.
- **Relay connections cut by default**: Nous Research relay/portal/telemetry hosts and the Vercel AI gateway are blocked (outbound guard + disabled Nous provider, update checks and plugin auto-update). Toggle in the bot under Settings if you ever need it.
- **Speed-first defaults**: streaming toggle, fast-mode toggle, local deterministic fallbacks and direct keyless endpoints.
- Windows and Android surfaces from the upstream tree are kept for future use; current focus is Telegram, Bale and server.

Hermes remembers your preferences, searches past conversations, and turns complex tasks into reusable skills. Run it on your laptop or a server and pick up the conversation from your phone.

<details>
<summary><strong>What can Hermes do?</strong></summary>

Use any model you want — [Nous Portal](https://portal.nousresearch.com), OpenRouter, OpenAI, your own endpoint, and [many others](https://hermesagent.com/docs/integrations/providers). Switch with `hermes model` — no code changes, no lock-in.

<table>
<tr><td><b>A real terminal interface</b></td><td>Full TUI with multiline editing, slash-command autocomplete, conversation history, interrupt-and-redirect, and streaming tool output.</td></tr>
<tr><td><b>Lives where you do</b></td><td>Telegram, Discord, Slack, WhatsApp, Signal, and CLI — all from a single gateway process. Voice memo transcription, cross-platform conversation continuity.</td></tr>
<tr><td><b>A closed learning loop</b></td><td>Agent-curated memory with periodic nudges. Autonomous skill creation after complex tasks. Skills self-improve during use. FTS5 session search with LLM summarization for cross-session recall. <a href="https://github.com/plastic-labs/honcho">Honcho</a> dialectic user modeling. Compatible with the <a href="https://agentskills.io">agentskills.io</a> open standard.</td></tr>
<tr><td><b>Scheduled automations</b></td><td>Built-in cron scheduler with delivery to any platform. Daily reports, nightly backups, weekly audits — all in natural language, running unattended.</td></tr>
<tr><td><b>Delegates and parallelizes</b></td><td>Spawn isolated subagents for parallel workstreams. In Desktop, choose their provider, model, and limits under Settings → Model → Subagents, then Apply the complete route. Write Python scripts that call tools via RPC, collapsing multi-step pipelines into zero-context-cost turns.</td></tr>
<tr><td><b>Runs anywhere, not just your laptop</b></td><td>Six built-in terminal backends — local, Docker, SSH, Modal, Daytona, and Vercel Sandbox — plus plugin backends such as Singularity/Apptainer. Daytona and Modal offer serverless persistence — your agent's environment hibernates when idle and wakes on demand, costing nearly nothing between sessions. Run it on a $5 VPS or a GPU cluster.</td></tr>
<tr><td><b>Research-ready</b></td><td>Batch trajectory generation, trajectory compression for training the next generation of tool-calling models.</td></tr>
</table>

</details>

## Quick Install (Harness Agent fork)

These commands install **Harness Agent from this repository**, not the upstream Hermes build.

#### Linux, macOS, WSL2

```bash
curl -fsSL https://raw.githubusercontent.com/Mohammad-amin-sabouhi/hermes-agent/main/scripts/install.sh | bash
```

#### Windows (native, PowerShell)

Run this in PowerShell:

```powershell
iex (irm https://raw.githubusercontent.com/Mohammad-amin-sabouhi/hermes-agent/main/scripts/install.ps1)
```

The installer clones `https://github.com/Mohammad-amin-sabouhi/hermes-agent.git` on the `main` branch and follows this fork for updates.
Native Windows installs under `%LOCALAPPDATA%\hermes`; Linux, macOS and WSL2 install under `~/.hermes`.

#### Direct run from a clone (no installer)

```bash
git clone https://github.com/Mohammad-amin-sabouhi/hermes-agent.git
cd hermes-agent
bash setup-hermes.sh
source ./activate
harness gateway setup
harness gateway run
```

After the one-line installer finishes:

```bash
source ~/.bashrc    # reload shell (or: source ~/.zshrc)
harness             # start chatting
harness gateway run # start Telegram/Bale bots
```

The `hermes` command stays available as a compatibility alias. The new `harness` command starts this custom build.

### Connect the bots

```bash
# Telegram
hermes config set gateway.platforms.telegram.enabled true
export TELEGRAM_BOT_TOKEN="your-token"

# Bale (https://tapi.bale.ai)
export BALE_BOT_TOKEN="your-token"

# Optional: restrict Bale access
export BALE_ALLOWED_USERS="123456789"

harness gateway run
```

Send `/panel` or `/menu` to the bot. Use `/lang` to switch the bot UI between Persian and English.

### Troubleshooting

#### Windows Defender or antivirus flags `uv.exe` as malware

If your antivirus (Bitdefender, Windows Defender, etc.) quarantines `uv.exe` from the Hermes `bin` folder (`%LOCALAPPDATA%\hermes\bin\uv.exe`), this is a **false positive**. The file is Astral's `uv` — the Rust Python package manager Hermes bundles to manage its Python environment. ML-based antivirus engines commonly flag unsigned Rust binaries that download and install packages.

**To verify your copy is authentic:**

```powershell
# Install GitHub CLI if needed
winget install --id GitHub.cli

# Login to GitHub
gh auth login

# Run verification
$uv = "$env:LOCALAPPDATA\hermes\bin\uv.exe"
$ver = (& $uv --version).Split(' ')[1]
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$zip = "$env:TEMP\uv.zip"
Invoke-WebRequest "https://github.com/astral-sh/uv/releases/download/$ver/uv-x86_64-pc-windows-msvc.zip" -OutFile $zip -UseBasicParsing
gh attestation verify $zip --repo astral-sh/uv
Expand-Archive $zip "$env:TEMP\uv_x" -Force
(Get-FileHash "$env:TEMP\uv_x\uv.exe").Hash -eq (Get-FileHash $uv).Hash
```

If attestation says "Verification succeeded" and the last line prints `True`, you're good.

**To whitelist Hermes:**
- **Windows Defender:** Run PowerShell as Admin → `Add-MpPreference -ExclusionPath "$env:LOCALAPPDATA\hermes\bin"`
- **Bitdefender:** Add an exception in the Bitdefender console (Protection > Antivirus > Settings > Manage Exceptions)
- Whitelist the **folder**, not the file hash — Hermes updates `uv` and the hash changes every version

For more context, see the upstream Astral reports: [astral-sh/uv#13553](https://github.com/astral-sh/uv/issues/13553), [astral-sh/uv#15011](https://github.com/astral-sh/uv/issues/15011), [astral-sh/uv#10079](https://github.com/astral-sh/uv/issues/10079).

---

## Getting Started

```bash
harness              # Interactive CLI — start a conversation
harness model        # Choose your LLM provider and model
harness tools        # Configure which tools are enabled
harness config set   # Set individual config values
harness config get   # Print individual config values
harness gateway      # Start the messaging gateway (Telegram, Bale, etc.)
harness setup        # Run the full setup wizard (configures everything at once)
harness update       # Update from this fork's main branch
harness doctor       # Diagnose any issues
```

📖 **[Source and issues →](https://github.com/Mohammad-amin-sabouhi/hermes-agent)**

---

## Free models without API keys

Harness Agent includes the `harness-free` provider and text tools that need no API key:

- **Cloud**: Kilo AI Gateway (`https://ai-gateway.kilo.ai/api/v1`, model `kilo-auto/free`), JarvisClaw (`https://api.jarvisclaw.ai/v1`), API AI Free (`https://api.apiaifree.com/v1`), OVHcloud (`https://oai.endpoints.kepler.ai.cloud.ovh.net/v1`)
- **Local**: Ollama (`http://127.0.0.1:11434/v1`) and LM Studio (`http://127.0.0.1:1234/v1`)
- **Bot tools**: `/clean`, `/edit`, `/sort`, `/summary`, `/translate`, `/markdown`

Several lightweight endpoints are tried in parallel and the fastest answer wins. Clean and sort use instant local logic first.

Choose the provider in the bot panel under Models, or from the CLI:

```bash
harness model
```

Relay connections (Nous portal, telemetry and Vercel AI gateway) are blocked by default. You can toggle them in the bot panel under Settings.

---

## CLI vs Messaging Quick Reference

Hermes has two entry points: start the terminal UI with `hermes`, or run the gateway and talk to it from Telegram, Discord, Slack, WhatsApp, Signal, or Email. Once you're in a conversation, many slash commands are shared across both interfaces.

| Action                         | CLI                                           | Messaging platforms                                                              |
| ------------------------------ | --------------------------------------------- | -------------------------------------------------------------------------------- |
| Start chatting                 | `hermes`                                      | Run `hermes gateway setup` + `hermes gateway start`, then send the bot a message |
| Start fresh conversation       | `/new` or `/reset`                            | `/new` or `/reset`                                                               |
| Change model                   | `/model [provider:model]`                     | `/model [provider:model]`                                                        |
| Set a personality              | `/personality [name]`                         | `/personality [name]`                                                            |
| Retry or undo the last turn    | `/retry`, `/undo`                             | `/retry`, `/undo`                                                                |
| Compress context / check usage | `/compress`, `/usage`, `/insights [--days N]` | `/compress`, `/usage`, `/insights [days]`                                        |
| Browse skills                  | `/skills` or `/<skill-name>`                  | `/<skill-name>`                                                                  |
| Interrupt current work         | `Ctrl+C` or send a new message                | `/stop` or send a new message                                                    |
| Platform-specific status       | `/platforms`                                  | `/status`, `/sethome`                                                            |

For the full command lists, see the [CLI guide](https://hermesagent.com/docs/user-guide/cli) and the [Messaging Gateway guide](https://hermesagent.com/docs/user-guide/messaging).

---

## Documentation

All documentation lives at **[hermesagent.com/docs](https://hermesagent.com/docs/)**:

| Section                                                                                             | What's Covered                                             |
| --------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| [Quickstart](https://hermesagent.com/docs/getting-started/quickstart)                 | Install → setup → first conversation in 2 minutes          |
| [CLI Usage](https://hermesagent.com/docs/user-guide/cli)                              | Commands, keybindings, personalities, sessions             |
| [Configuration](https://hermesagent.com/docs/user-guide/configuration)                | Config file, providers, models, all options                |
| [Messaging Gateway](https://hermesagent.com/docs/user-guide/messaging)                | Telegram, Discord, Slack, WhatsApp, Signal, Home Assistant |
| [Security](https://hermesagent.com/docs/user-guide/security)                          | Command approval, DM pairing, container isolation          |
| [Tools & Toolsets](https://hermesagent.com/docs/user-guide/features/tools)            | 40+ tools, toolset system, terminal backends               |
| [Skills System](https://hermesagent.com/docs/user-guide/features/skills)              | Procedural memory, Skills Hub, creating skills             |
| [Memory](https://hermesagent.com/docs/user-guide/features/memory)                     | Persistent memory, user profiles, best practices           |
| [MCP Integration](https://hermesagent.com/docs/user-guide/features/mcp)               | Connect any MCP server for extended capabilities           |
| [Cron Scheduling](https://hermesagent.com/docs/user-guide/features/cron)              | Scheduled tasks with platform delivery                     |
| [Context Files](https://hermesagent.com/docs/user-guide/features/context-files)       | Project context that shapes every conversation             |
| [Architecture](https://hermesagent.com/docs/developer-guide/architecture)             | Project structure, agent loop, key classes                 |
| [Contributing](https://hermesagent.com/docs/developer-guide/contributing)             | Development setup, PR process, code style                  |
| [CLI Reference](https://hermesagent.com/docs/reference/cli-commands)                  | All commands and flags                                     |
| [Environment Variables](https://hermesagent.com/docs/reference/environment-variables) | Complete env var reference                                 |

---

## Migrating from OpenClaw or another agent

If you're coming from OpenClaw, Claude Code, Codex CLI or Cursor, Hermes can import your settings, memories and skills (and, for OpenClaw, API keys when you ask for them).

**During setup:** `hermes setup` asks whether to import from another agent, pre-selects the ones it finds (`~/.openclaw`, `~/.claude`, `~/.codex`, `~/.cursor`), installs the official `agent-importers` plugin and runs the import with a preview first.

**Anytime after install:**

```bash
hermes plugins install agent-importers          # once per profile
hermes import-agent openclaw                    # interactive migration (full preset)
hermes import-agent openclaw --dry-run          # preview what would be migrated
hermes import-agent openclaw --migrate-secrets  # also bring allowlisted API keys
hermes import-agent claude-code                 # or codex / cursor
```

What gets imported from OpenClaw:

- **SOUL.md** — persona file
- **Memories** — MEMORY.md and USER.md entries
- **Skills** — user-created skills → `~/.hermes/skills/openclaw-imports/`
- **Command allowlist** — approval patterns
- **Messaging settings** — platform configs, allowed users, working directory
- **API keys** — allowlisted secrets (Telegram, OpenRouter, OpenAI, Anthropic, ElevenLabs), only with `--migrate-secrets`
- **TTS assets** — workspace audio files
- **Workspace instructions** — AGENTS.md (with `--workspace-target`)

`hermes claw migrate` still works as the older spelling. See the [OpenClaw migration guide](https://hermesagent.com/docs/guides/migrate-from-openclaw) and [Import from Other Agents](https://hermesagent.com/docs/user-guide/import-from-other-agents).

---

## Contributing

We welcome contributions! See the [Contributing Guide](https://hermesagent.com/docs/developer-guide/contributing) for development setup, code style, and PR process.

Start with the [PM developer workflow](apps/docs/content/en/reference/package-management.md#developer-workflow)
for activation, daily use, dependency changes, and leaving the environment.
[Development Setup](CONTRIBUTING.md#development-setup) covers the separate test environment and verification commands.

---

## Community

- 🐛 [Issues](https://github.com/Mohammad-amin-sabouhi/hermes-agent/issues)
- 📚 [Source](https://github.com/Mohammad-amin-sabouhi/hermes-agent)

---

## License

MIT — see [LICENSE](LICENSE).

Harness Agent is a customized fork of Hermes Agent (MIT). Upstream attribution and license terms are kept in this repository.