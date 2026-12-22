# Fencer Skills

Public marketplace of [Claude Code](https://code.claude.com) and [Codex](https://developers.openai.com/codex) plugins from Fencer.

## Plugins

| Plugin | Directory | Description |
| --- | --- | --- |
| `vibe-app-audit` | [`plugins/vibe-app-audit`](plugins/vibe-app-audit/) | Security audit skills for AI-generated web apps (Lovable, v0, Bolt, Cursor output). |
| `fencer-compliance` | [`plugins/compliance`](plugins/compliance/) | SOC 2 vendor diligence and related compliance review skills. |
| `fencer-intel` | [`plugins/intel`](plugins/intel/) | Vulnerabilities, malicious packages, vendor breaches and outages from the public Fencer Intel feed. |

## Setup

Plugin folders don't carry setup steps: the Claude plugin directory refuses plugin text with
commands in it. Setup lives here instead.

### Claude Code

```
/plugin marketplace add https://github.com/Fencer-Security/skills
/plugin install <plugin-name>@fencer
/reload-plugins
```

Use the name from the **Plugin** column, not the directory name. For example, `/plugin install fencer-intel@fencer`.

`fencer-intel` connects the public Fencer Intel MCP server (`https://intel.fencer.dev/mcp`) when it is enabled. Run `/mcp` to check it is connected. It needs no API key.

### Codex

Codex reads this repo's marketplace catalog directly:

```bash
codex plugin marketplace add Fencer-Security/skills
codex plugin add <plugin-name>@fencer
```

`fencer-intel` brings its MCP server with it; `codex mcp list` shows it. Older Codex builds without
`codex plugin` can add the server by hand:

```bash
codex mcp add fencer-intel --url https://intel.fencer.dev/mcp
```

The `SKILL.md` files also conform to the open [Agent Skills](https://agentskills.io) standard, so
you can drop one into `~/.agents/skills/` for Codex CLI, Claude Code, Gemini CLI, or Copilot.

### Cursor

The Cursor manifest in [`.cursor-plugin/plugin.json`](.cursor-plugin/plugin.json) packages
`fencer-intel` only: its six skills and its MCP server. To use the server without the plugin, add
the config below to `~/.cursor/mcp.json`.

### Other MCP clients

To use the Fencer Intel server without the skills, add them to your client's MCP config:

```json
{
  "mcpServers": {
    "fencer-intel": { "type": "http", "url": "https://intel.fencer.dev/mcp" }
  }
}
```

## License

Licensed under the [Apache License, Version 2.0](LICENSE). See [NOTICE](NOTICE) for attribution and trademark terms — "Fencer" is a trademark and is not licensed for use beyond attribution.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to add a new plugin or skill. See [AGENTS.md](AGENTS.md) for guidance when working on this repo with an agent (Claude Code, Codex, etc.).
