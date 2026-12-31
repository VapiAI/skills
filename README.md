# Vapi Skills

Agent skills for [Vapi](https://vapi.ai) — the developer platform for building voice AI agents. These skills follow the [Agent Skills specification](https://agentskills.io/specification) and can be used with any compatible AI coding assistant including Claude Code, Cursor, VS Code Copilot, Gemini CLI, and more.

## Installation

### Option 1: npx skills (works with all agents)

```bash
npx skills add VapiAI/skills
```

Install specific skills:

```bash
npx skills add VapiAI/skills --skill create-assistant
npx skills add VapiAI/skills --skill create-tool
npx skills add VapiAI/skills --skill create-campaign
```

Install for a specific agent:

```bash
npx skills add VapiAI/skills -a claude-code
npx skills add VapiAI/skills -a cursor
```

### Option 2: Claude plugin (native integration)

The `vapi` plugin bundles ten of the production skills (all but `create-campaign`) with the hosted Vapi connector at `https://mcp.vapi.ai/mcp`. You sign in to Vapi over OAuth, so connector actions need no API key. The connector is available for US Vapi accounts only. The marketplace lives at `VapiAI/skills`. How you add the plugin depends on where you use Claude.

If you installed `vapi-voice-ai` before, uninstall it and install `vapi`.

**Claude Code in a terminal:** run inside a `claude` session:

```
/plugin marketplace add VapiAI/skills
/plugin install vapi@vapi-skills
```

**Claude Desktop: Chat or Cowork**

1. Open **Customize → Plugins**.
2. Choose **Add → Add marketplace** and enter `VapiAI/skills`.
3. Find **vapi** in the list and click **Install**.
4. On the plugin's page, connect Vapi under **Connectors** and sign in.

**Claude Desktop: Code tab:** the `/plugin` commands above don't run in the Code tab, and it has no control for adding a marketplace. Register the marketplace once from your shell with the [Claude Code CLI](https://code.claude.com/docs/en/setup); the Code tab reads the same settings:

```bash
claude plugin marketplace add VapiAI/skills
claude plugin install vapi@vapi-skills
```

Start a new Code tab session to pick up the skills. To manage the plugin afterwards, use **+ → Plugins** in the prompt box.

> Chat/Cowork plugins sync through your claude.ai account, while the CLI and the Code tab share `~/.claude` on your machine. Installing on one side does not install on the other.

### Option 3: ChatGPT and Codex plugin

The checked-in Codex plugin is assembled from the canonical skill directories, so the
Claude and `npx skills` layouts remain unchanged:

```bash
python3 scripts/build-codex-plugin.py
python3 scripts/build-codex-plugin.py --check
python3 scripts/build-codex-plugin.py --archive /tmp/vapi-voice-ai-connected.zip
codex plugin marketplace add .
codex plugin add vapi-voice-ai-connected@vapi-skills
```

The generated portable package contains the eleven production skills and the hosted Vapi MCP
connection at `https://mcp.vapi.ai/mcp`. Sign in to Vapi over OAuth and choose an organization;
no API key is needed for connected MCP operations. Direct SDK and REST examples still require
a private API key on a trusted backend. Live capabilities depend on the discovered tool catalog.
The package uses root `plugin.json` and `mcp.json` manifests. Its source and build scripts
live in this skills repository; the hosted server implementation lives in
[`VapiAI/mcp-server`](https://github.com/VapiAI/mcp-server), which is also linked
in the plugin listing metadata.

For public updates, upload the ZIP to the existing `vapi-voice-ai-connected` **With MCP**
submission. Keep the original skills-only listing separate. See the [submission guide](https://developers.openai.com/plugins/deploy/submission).
The assembly step normalizes provider-specific frontmatter and adds OpenAI skill interface
settings under each generated `skills/<name>/agents/openai.yaml`; canonical skill directories
remain unchanged.
Copy-ready public listing metadata, reviewer tests, asset provenance, release notes, and the
remaining account-owner decisions are recorded in
[`codex-plugin/submission-materials.json`](./codex-plugin/submission-materials.json).

### Option 4: Manual installation

Copy any skill directory into your project's `.claude/skills/` (for Claude Code), `.cursor/skills/` (for Cursor), or the equivalent skills directory for your agent.

## Vapi Documentation Server (MCP)

This repository includes configuration for the [Vapi documentation MCP server](https://docs.vapi.ai), which gives your AI agent access to the full Vapi knowledge base via RAG. It activates automatically in agents that support MCP.

The skills cover common workflows. The MCP docs server fills in the gaps — advanced configuration, troubleshooting, SDK details, and more.

### Supported agents

| Agent | Config File | Auto-detected |
|-------|------------|---------------|
| Claude Code | `.mcp.json` | Yes |
| Cursor | `.cursor/mcp.json` | Yes |
| VS Code Copilot | `.vscode/mcp.json` | Yes |

**Requires:** Node.js (for `npx`). Uses [`mcp-remote`](https://www.npmjs.com/package/mcp-remote) to bridge the remote server. No API key needed for the docs server.

### Manual setup

If your agent doesn't auto-detect MCP configs:

**Claude Code:**
```bash
claude mcp add vapi-docs -- npx -y mcp-remote https://docs.vapi.ai/_mcp/server
```

**Any agent (JSON config):**
```json
{
  "mcpServers": {
    "vapi-docs": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://docs.vapi.ai/_mcp/server"]
    }
  }
}
```

## Available Skills

| Skill | Description |
|-------|-------------|
| [setup-api-key](./setup-api-key) | Guide through obtaining and configuring a Vapi API key |
| [create-assistant](./create-assistant) | Create voice AI assistants with models, voices, transcribers, tools, and hooks |
| [create-structured-output](./create-structured-output) | Create, attach, run, and verify reusable post-call data extraction |
| [vapi-prompt-builder](./vapi-prompt-builder) | Create, improve, or audit production-ready Vapi voice agent and Squad system prompts |
| [create-tool](./create-tool) | Build custom tools for assistants — function calls, transfers, integrations |
| [create-call](./create-call) | Initiate outbound phone calls, web calls, and batch calls |
| [create-campaign](./create-campaign) | Create, schedule, monitor, duplicate, and manage outbound campaigns |
| [create-squad](./create-squad) | Build multi-assistant squads with handoff workflows |
| [create-phone-number](./create-phone-number) | Set up phone numbers from Twilio, Vonage, Telnyx, or Vapi |
| [setup-webhook](./setup-webhook) | Configure server URLs to receive real-time call events |
| [simulations](./simulations) | Design, run, and maintain realistic chat and voice simulation suites |

## Experimental Reference Workflows

Experimental workflows are not included in the standard Claude and ChatGPT plugins and are not the recommended path for ordinary Vapi builds. Install one explicitly only when you want to reproduce or adapt that particular architecture.

- [vapi-bootstrap-framework](./vapi-bootstrap-framework) — An opt-in recreation of the Bun + TypeScript framework used to build Vapi's landing-page agents from a `ROUGH_DRAFT.md`
- [vapi-demo](./vapi-demo) — Build a Vapi-branded live demo dashboard for an assistant or squad that already works: streaming transcript, tool calls, and a use-case panel, deployed to Railway

Install one directly with:

```bash
npx skills add https://github.com/VapiAI/skills/tree/main/vapi-bootstrap-framework
npx skills add https://github.com/VapiAI/skills/tree/main/vapi-demo
```

## Configuration

For direct Vapi API operations, set a private API key as an environment variable.
Planning and drafting require no key; the hosted MCP plugin uses OAuth instead:

```bash
export VAPI_API_KEY="your-api-key"
```

Get your API key from the [Vapi Dashboard](https://dashboard.vapi.ai/org/api-keys) or use the `setup-api-key` skill.

## SDK Support

API-focused skills pair a conceptual JSON payload with separate implementation examples:

- **TypeScript Server SDK** — `npm install @vapi-ai/server-sdk` when the current docs expose the resource method
- **Python Server SDK** — `pip install vapi_server_sdk` when the current docs expose the resource method
- **TypeScript or Python REST** — direct API examples when an SDK resource method is not documented
- **cURL** — direct REST calls and shell-based verification

The skills do not invent SDK methods. Revalidate language-specific syntax against the current Vapi documentation before producing final implementation code.

## Quick Start

1. **Get an API key**: Use the `setup-api-key` skill or visit https://dashboard.vapi.ai/org/api-keys
2. **Create an assistant**: Use the `create-assistant` skill to build a voice AI agent
3. **Add a phone number**: Use `create-phone-number` to get a phone number
4. **Make a call**: Use `create-call` to test your assistant

## API Reference

- **Base URL**: `https://api.vapi.ai`
- **Authentication**: Bearer token via `Authorization: Bearer $VAPI_API_KEY`
- **Full API Docs**: https://docs.vapi.ai
- **MCP Docs Server**: `https://docs.vapi.ai/_mcp/server` (auto-configured via `.mcp.json`)
- **API Swagger**: https://api.vapi.ai/api

## Validation

Validate every skill with the repository's dependency-free validator:

```bash
python3 scripts/validate-agent-skills.py
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/build-codex-plugin.py --check
python3 scripts/build-claude-plugin.py --check
```

Pass skill directory names to validate only selected skills. Packaging uses the same validator, so a skill cannot be packaged after failing validation.

## Plugin versions and releases

Edit the canonical skills and plugin sources. The **Plugin releases** workflow compares each generated package with its version on the PR base. The same change always yields the same version, even after another push. A campaign-only edit affects ChatGPT/Codex alone because Claude excludes that skill.

| Change to a package | Version |
| --- | --- |
| No change, including version-only edits | Keep the base version |
| Fix, wording, asset, or other compatible update | Patch |
| New skill or a feature marked `release:minor` | Minor |
| Breaking change approved with `release:major` | Major |

Labels apply to every changed package. Reserve `release:major` for breaking changes. A removal, skill rename, or plugin name change stops the build until restored or explicitly approved. Reviewers must identify other incompatibilities such as changed authentication requirements. A major label takes precedence over minor.

On same-repository PRs the bot commits the generated changes. Each builder's `PLUGIN_VERSION` is the source for its manifests, including the Claude marketplace entry. The marketplace's own version stays independent. For ChatGPT, add release notes under the target version in `codex-plugin/submission-materials.json`. Missing entries get a neutral version summary. Notes alone do not trigger a bump. GitHub may ask a maintainer to [approve workflow runs on the bot commit](https://docs.github.com/en/actions/concepts/security/github_token).

For forks, or to preview locally, update your branch from main and run the following. Add `--level minor` or `--level major` to match the PR label. Omit `--write` for a read-only check.

```bash
git fetch origin main
python3 scripts/plugin_versions.py --base origin/main --write
```

Commit the results or apply the workflow's `plugin-update` artifact with `git apply release.patch`. Forks never receive a bot push. Repository admins should require **Plugin versions** on main with up-to-date branches so concurrent PRs cannot reuse a version.

After a merge, download the versioned ZIPs from the main workflow run. Publication in each directory is manual.

## Building the Claude plugin

The `vapi` Claude plugin in `plugins/claude/vapi` is generated. Don't edit files there. Edit the canonical skill directories at the repository root, or these sources in `claude-plugin/`:

- `mcp-usage.md`: connector guidance that the build inserts after the frontmatter of each packaged `SKILL.md`
- `README.md`: the plugin README, which is also the Claude directory listing description
- `assets/`: the plugin icon

The build also removes the `npx` docs-server setup blocks from the packaged skills and rewrites unconditional API-key `compatibility` lines, so canonical skills used by other distributions stay unchanged. Plugin metadata, such as the version and description, lives in `scripts/build-claude-plugin.py`.

After changing any of these, rebuild the plugin and check it:

```bash
python3 scripts/build-claude-plugin.py
python3 scripts/build-claude-plugin.py --check
claude plugin validate ./plugins/claude/vapi
claude plugin validate .
```

`--check` fails if the checked-in plugin doesn't match its sources, and the tests run the same check.

To test in Claude before merging, build a ZIP with `python3 scripts/build-claude-plugin.py --archive <path>.zip` and upload it in Claude under **Customize → Plugins → Add → Upload plugin**. An uploaded plugin is visible only in your own account.

The plugin is submitted to the Claude directory as a plugin bundle with the plugin path `plugins/claude/vapi` and the `main` branch, and it is paired with the existing Vapi MCP connector listing. Merging to `main` publishes changes to this repository's marketplace right away. See [Plugin versions and releases](#plugin-versions-and-releases) for automatic bumps.

## License

MIT
