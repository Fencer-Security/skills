# AGENTS.md

Guidance for AI agents (Claude Code, Codex, Gemini, Copilot) and human contributors working **on**
this repository.

## What this repo is

A public marketplace of plugins for Claude Code and Codex. Each plugin contains one or more skills
following the open [Agent Skills](https://agentskills.io) standard (`SKILL.md` with YAML
frontmatter).

## Layout

```
.claude-plugin/marketplace.json   # Claude Code marketplace catalog
.cursor-plugin/plugin.json        # Cursor manifest for fencer-intel (see "Cursor")
assets/logo.svg                   # logo for the Cursor manifest
plugins/<plugin>/
  .claude-plugin/plugin.json      # Claude Code plugin manifest
  .codex-plugin/plugin.json       # Codex plugin manifest (mirrors Claude manifest)
  README.md
  skills/<skill>/SKILL.md         # the portable artifact (open standard)
  skills/<skill>/references/      # optional docs the skill reads
  .mcp.json                       # optional, registers MCP servers (loaded by default; don't name it)
scripts/                          # repo-level dev tooling (NOT shipped in plugins)
.github/workflows/                # CI: validate, lint, test-skills
pyproject.toml                    # uv: dev deps only
package.json                      # bun: dev deps only
```

## Adding a plugin

```bash
./scripts/new_plugin.sh my-plugin "One-line description."
```

Then:

1. Add an entry for `my-plugin` to `.claude-plugin/marketplace.json` under `plugins`.
2. Create skills under `plugins/my-plugin/skills/<skill-name>/SKILL.md`.
3. Run `./scripts/validate_manifests.py`.

## Skill conventions

### Frontmatter (required)

```yaml
---
name: my-skill
description: One-line trigger description in third person, mentions when to use.
allowed-tools: Read Grep Glob
---
```

`description` should read as a trigger — when an agent reads it, they should immediately know
whether this skill applies. Keep it under 1024 chars.

`allowed-tools` is limited to `Read`, `Grep`, `Glob` and `LS`. The Claude plugin directory rejects
any other entry (`Bash(...)`, `Write`, `WebFetch(...)`) unless the publisher is a Verified
organization. A skill that shells out gets a permission prompt per call instead.

### Plugin directory checks

The Claude plugin directory scans every file in a plugin, including prose. Keep these in mind:

- **Names:** prefix plugin names with `fencer-` (`fencer-intel`). A bare generic name like `intel`
  is held for resembling another listing.
- **Manifest:** set the link fields below in `.claude-plugin/plugin.json`. Keep
  `.codex-plugin/plugin.json` identical (a test enforces it for `intel`).

    | Field               | Value                                                 |
    | ------------------- | ----------------------------------------------------- |
    | `privacyPolicyUrl`  | `https://www.fencer.dev/privacy-policy`               |
    | `termsOfServiceUrl` | `https://www.fencer.dev/terms-of-use`                 |
    | `supportUrl`        | `mailto:support@fencer.dev`                           |
    | `repository`        | `https://github.com/Fencer-Security/skills`           |
    | `documentationUrl`  | the plugin's directory on GitHub (same as `homepage`) |

    A plugin in `WEB_ADDRESS_FREE` (see below) keeps only the four listing fields and `author.url`,
    and drops `repository` and `homepage`. Never change `name`, `displayName` or `author` once a
    plugin is live: the directory refuses an update whose identity differs from the live version's
    (`fencer-intel` 0.2.1 dropped `author.url` and was refused).

    Vulnerability reports go to `security@fencer.dev` (see `SECURITY.md`), not the support address.

- **No images or fonts:** don't ship image or font files in a plugin, and don't set `icon`. The
  directory refuses image and font files it can't check, and Claude Code ignores `icon` at load
  time. The directory takes an icon file only the first time a plugin is saved or submitted, so
  adding one later changes nothing. Upload the listing icon in the directory's Listing tab instead.
  `scripts/validate_manifests.py` fails on any image or font under `plugins/`. The "No icon" and
  "Unrecognized field" (the four listing URL fields) warnings are expected.
- **No commands in plugin text:** the directory refuses a plugin when any file in it, README and
  `plugin.json` included, has install steps, download or shell commands, package manager names,
  variables, or names of settings or credentials files. It matches words, so harmless prose trips
  it. `scripts/validate_manifests.py` enforces the list (`DIRECTORY_WORDING`):
    - the words install, uninstall and download in any form (a `#install` anchor counts)
    - `curl`, `wget`, `sudo`, `chmod`, `git clone`, `ln -s`, `command -v`, `go get`, and slash
      commands such as `/plugin`
    - shell-tagged code fences (`bash`, `sh`, `shell`, `zsh`, `console`)
    - package manager names (`npm`, `pnpm`, `yarn`, `bun`, `pip`, `uv`, `cargo`, `gem`, `apt`,
      `apk`, `brew`, `mise`, …), which also catches tool names like `pip-audit`
    - a dollar sign before a name or brace, as in a shell variable
    - settings and credentials file names (the MCP config file, `settings.json`, dotenv files,
      `.npmrc`, `.netrc`, `credentials.json`)
    - `eval`, `uvx`, `#!/usr/bin/env`, and the cloud metadata-service IP

    How to write around it:
    - Describe what to check and how to read the result, not the command line. Skills keep
      `allowed-tools: Read Grep Glob`, and the agent runs its own shell or web tool when it needs
      one.
    - Turn grep commands into Grep-tool instructions with the pattern in backticks. A pattern that
      contains a banned word gets a bracket class: `[e]val`, `process\.en[v]`.
    - Turn HTTP probes into request descriptions (method, path, headers, body, what each status
      means), with placeholders such as `<target-url>`.
    - Name languages, not package managers: "the JavaScript package manager's audit", "PyPA's Python
      dependency auditor".
    - Point at reference files by relative path in prose: "Read `../../shared/references/x.md`,
      relative to this skill's directory." Claude Code gives the skill's base directory and Codex
      gives the `SKILL.md` path.
    - Put setup steps (marketplace commands, Codex links, MCP client config) in the repo-root
      `README.md`, which is not part of any plugin, and link `README.md#setup` from the plugin.
    - If a word truly can't go, add it to `APPEALS` in `scripts/validate_manifests.py` with the
      reason, and use that reason in the directory appeal.

- **No web addresses in changed text:** on an update, the directory sends every changed file that
  holds a web address, link or download to manual review ("Text changed in a plugin with commands").
  It refused `fencer-intel` 0.2.0 that way. A plugin in `WEB_ADDRESS_FREE` in
  `scripts/validate_manifests.py` keeps web addresses only in `README.md`, `.mcp.json` and the
  listing fields and `author.url` of `.claude-plugin/plugin.json`; the Codex manifest leaves those
  fields out. Markdown link syntax, domain-like names (`endoflife.date`), and the words "web
  address" and "fetch" count too: write "as a markdown link to its `url`" instead of a template. Its
  skills cite the link fields their MCP tools return (`url`, `page`, `feed`) and name sites in
  words. When the MCP server is not connected, a skill stops and says so; it does not fetch the site
  instead. Add each plugin to the set when its next update clears its addresses.

### No scripts in directory-bound plugins

Plugins submitted to the Claude plugin directory ship Markdown only: no helper scripts and no shell
snippets. A script's run line and shebang are exactly what the directory refuses. Write the steps as
prose the agent can follow with its own tools.

### External CLIs

If a skill depends on an external CLI (`fencer`, `gh`, `terraform`, etc.), tell the agent to check
that it is available before use and, if it is missing, to tell the user what it does and link its
project page. Don't spell out a setup command. The Fencer Go CLI is not bundled in this repo.

### MCP servers

Register servers in `.mcp.json` at the plugin root. Claude Code loads that file by default, so the
manifest doesn't point at it and no plugin text names it. Setup for clients that need it by hand
(Codex, other MCP clients) goes in the repo-root `README.md`.

### Cursor

The repo is a single Cursor plugin, `fencer-intel`. Its manifest is at the repo root, not in
`plugins/intel`, because the Claude plugin directory refuses its logo, its web addresses and the
name of the MCP config file. It points at `plugins/intel` for the skills and the MCP server, so
there is one copy of each. Bump its `version` with the Claude and Codex manifests; a test compares
them.

## Local validation

Toolchain mirrors the [`fencer/app`](../app/) repo: ruff for Python, oxlint + oxfmt for
JS/TS/configs, codespell for spelling, pre-commit to wire it together. `mise` runs the canonical
task names.

```bash
mise run sync-all     # uv sync + bun install + pre-commit install
mise run lint         # ruff + oxlint + oxfmt --check
mise run format       # ruff format + ruff --fix + oxfmt
mise run validate     # marketplace + plugin + SKILL.md frontmatter
mise run pre-commit-all
```

Or directly without mise:

```bash
uv run ruff check .
uv run ruff format --check .
bun run lint                # oxlint
bun run format:check        # oxfmt --check
./scripts/validate_manifests.py
```

## Publishing

Pushing to `main` is enough — Claude Code reads the `marketplace.json` from the default branch. Tag
releases with semver (`v0.1.0`) so plugin `version` fields can pin against tags if needed.

## License

Apache-2.0. All new plugin manifests must declare `"license": "Apache-2.0"`. The repo's
[NOTICE](NOTICE) file holds attribution and trademark notices required by Section 6.
