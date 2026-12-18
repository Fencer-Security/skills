# Contributing

Thanks for your interest in extending Fencer's skill marketplace.

## Quick start

```bash
# Bootstrap dev tooling (uv, bun, pre-commit)
mise run sync-all

# Scaffold a new plugin
mise run new-plugin my-plugin "What this plugin does, in one line."

# Add an entry for the new plugin to .claude-plugin/marketplace.json
# Then create skills under plugins/my-plugin/skills/<skill-name>/SKILL.md

# Validate + lint before opening a PR
mise run lint
mise run validate
```

## Repo layout

See [AGENTS.md](AGENTS.md) for the full layout and conventions. In brief:

```
plugins/<plugin-name>/
├── .claude-plugin/plugin.json   # Claude Code manifest
├── .codex-plugin/plugin.json    # Codex manifest (same content)
└── skills/<skill-name>/
    ├── SKILL.md                 # the open Agent Skills format
    └── references/              # optional docs the skill reads
```

## Skill authoring rules

1. **`SKILL.md` frontmatter must include `name` and `description`.** Description should read like a
   trigger phrase, third person, and mention when the skill is useful.
2. **No commands in plugin text.** The Claude plugin directory refuses a plugin whose files (README
   and `plugin.json` included) contain install steps, shell commands, package manager names,
   variables, or settings file names. Describe steps in prose and keep setup in the repo-root
   `README.md`. `scripts/validate_manifests.py` checks this; see the plugin directory checks in
   [AGENTS.md](AGENTS.md).
3. **No shipped scripts.** Directory-bound plugins are Markdown only. Write steps the agent can
   follow with its own tools.
4. **Reference files by relative path in prose.** "Read `references/x.md`, relative to this skill's
   directory" works in both Claude Code and Codex.
5. **`allowed-tools` stays at `Read Grep Glob LS`.** No `Bash(...)`, `Write` or `WebFetch(...)`
   grants; the plugin directory rejects them. See the plugin directory checks in
   [AGENTS.md](AGENTS.md).
6. **External tools (`fencer`, `gh`, etc.) are checked, not bundled.** A skill tells the agent to
   check the tool is available and, if not, to link its project page. No setup commands.

## License

By contributing, you agree your contributions are licensed under the
[Apache License, Version 2.0](LICENSE).
