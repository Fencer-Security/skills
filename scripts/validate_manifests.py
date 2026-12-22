#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema>=4.23", "pyyaml>=6"]
# ///
"""Validate marketplace + plugin manifests and SKILL.md frontmatter across the repo."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

REPO = Path(__file__).resolve().parent.parent

MARKETPLACE_SCHEMA: dict = {
    "type": "object",
    "required": ["name", "owner", "plugins"],
    "properties": {
        "name": {"type": "string", "minLength": 1},
        "description": {"type": "string"},
        "owner": {
            "type": "object",
            "required": ["name"],
            "properties": {"name": {"type": "string"}, "url": {"type": "string"}},
        },
        "plugins": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "source"],
                "properties": {
                    "name": {"type": "string", "minLength": 1},
                    "source": {"type": ["string", "object"]},
                    "description": {"type": "string"},
                },
            },
        },
    },
}

PLUGIN_SCHEMA: dict = {
    "type": "object",
    "required": ["name", "description", "version"],
    "properties": {
        "name": {"type": "string", "pattern": "^[a-z0-9][a-z0-9-]*$"},
        "description": {"type": "string", "minLength": 1},
        "version": {"type": "string", "pattern": r"^\d+\.\d+\.\d+"},
        "author": {"type": "object"},
        "homepage": {"type": "string"},
        "repository": {"type": "string"},
        "license": {"type": "string"},
        "keywords": {"type": "array", "items": {"type": "string"}},
    },
}

SKILL_FRONTMATTER_SCHEMA: dict = {
    "type": "object",
    "required": ["name", "description"],
    "properties": {
        "name": {"type": "string", "pattern": "^[a-z0-9][a-z0-9-]*$"},
        "description": {"type": "string", "minLength": 1, "maxLength": 1024},
        "allowed-tools": {"type": "string"},
        "model": {"type": "string"},
    },
}


# The plugin directory refuses image and font files it can't check, and Claude Code ignores `icon`.
# The listing icon is uploaded in the directory instead.
ASSET_SUFFIXES = {
    ".bmp",
    ".gif",
    ".ico",
    ".jpeg",
    ".jpg",
    ".otf",
    ".png",
    ".svg",
    ".ttf",
    ".webp",
    ".woff",
    ".woff2",
}


def find_assets(root: Path) -> list[str]:
    return [
        f"{path}: image or font file in a plugin; the plugin directory refuses these. "
        "Remove it and upload the listing icon in the directory instead."
        for path in sorted(root.glob("plugins/**/*"))
        if path.is_file() and path.suffix.lower() in ASSET_SUFFIXES
    ]


# The Claude plugin directory reads every file in a plugin, README and plugin.json included, and
# refuses a plugin whose text has install steps, download or shell commands, package manager names,
# variables such as a dollar-sign token, or names of settings and credentials files. It matches
# words, so harmless prose trips it too. Keep plugin text free of these; setup steps live in the
# repo-root README, which is not part of any plugin.
DIRECTORY_WORDING: list[tuple[str, re.Pattern[str]]] = [
    ("install or download step", re.compile(r"\b(?:un)?install\w*|\bdownload\w*", re.I)),
    (
        "shell command",
        re.compile(
            r"\b(?:curl|wget|sudo|chmod|git clone|ln -s|command -v|go get)\b"
            r"|(?:^|(?<=[\s`'\"(]))/(?:plugin|reload-plugins|feed)\b",
            re.I,
        ),
    ),
    ("shell code block", re.compile(r"^\s*```(?:bash|sh|shell|zsh|console)\b", re.I)),
    (
        "package manager name",
        re.compile(
            r"\b(?:npm|npx|pnpm|yarn|bun|bunx|pip|pipx|uv|uvx|poetry|conda|cargo|gem|composer"
            r"|nuget|apt|apt-get|apk|rpm|dnf|yum|brew|choco|scoop|winget|mise)\b",
            re.I,
        ),
    ),
    ("variable", re.compile(r"\$[A-Za-z_{]")),
    (
        "settings or credentials file name",
        re.compile(
            r"\.mcp\.json|\bsettings(?:\.local)?\.json|(?<!\w)\.env\b|\.npmrc|\.netrc"
            r"|\bcredentials\.json",
            re.I,
        ),
    ),
    ("download-and-run wording", re.compile(r"\beval\b|#!/usr/bin/env|169\.254\.169\.254", re.I)),
]

# Hits we keep on purpose, as (path relative to the repo, matched text lowercased) -> the reason.
# Each entry is the text of an appeal to the directory. Keep this empty when you can.
APPEALS: dict[tuple[str, str], str] = {}


def find_directory_wording(root: Path) -> list[str]:
    errors: list[str] = []
    for path in sorted(root.glob("plugins/**/*")):
        if not path.is_file() or path.suffix.lower() in ASSET_SUFFIXES:
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(errors="ignore")
        for lineno, line in enumerate(text.splitlines(), 1):
            for label, pattern in DIRECTORY_WORDING:
                for match in pattern.finditer(line):
                    word = match.group(0).strip().lower()
                    if (rel, word) in APPEALS:
                        continue
                    errors.append(
                        f"{rel}:{lineno}: {label} {match.group(0).strip()!r}; the plugin "
                        "directory refuses this text. Describe it in prose instead."
                    )
    return errors


# Plugins whose text holds no web address. The directory sends every changed file that holds one to
# manual review ("Text changed in a plugin with commands"), so such a plugin cites the links its MCP
# tools return instead. Add a plugin here when its next update clears its web addresses.
WEB_ADDRESS_FREE = {"intel"}
# What the directory files under "download, web address, or link": addresses, domain-like names
# (it flagged "endoflife.date"), markdown link syntax, and the words for them (fencer-intel 0.2.3).
WEB_ADDRESS = re.compile(
    r"https?://|\bwww\.|\bmailto:"
    r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:dev|com|org|net|io|app|ai|co|gov|edu|date)\b"
    r"|\]\(|\bweb address|\bfetch\w*",
    re.I,
)
# README.md is for people and .mcp.json is configuration; the directory flagged neither. In
# .claude-plugin/plugin.json the listing fields are read only by the directory, and author.url (the
# only nested "url", indented four spaces) must stay as the live version has it. The directory
# flagged the same fields in .codex-plugin/plugin.json, so that manifest leaves them out.
WEB_ADDRESS_FILES_EXEMPT = {"README.md", ".mcp.json"}
LISTING_FIELDS = re.compile(r'^\s*"(?:privacyPolicyUrl|termsOfServiceUrl|supportUrl|documentationUrl)":|^\s{4}"url":')


def find_web_addresses(root: Path) -> list[str]:
    errors: list[str] = []
    for plugin in sorted(WEB_ADDRESS_FREE):
        base = root / "plugins" / plugin
        for path in sorted(base.glob("**/*")):
            if not path.is_file() or path.suffix.lower() in ASSET_SUFFIXES:
                continue
            if path.name in WEB_ADDRESS_FILES_EXEMPT:
                continue
            rel = path.relative_to(root).as_posix()
            for lineno, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
                if rel.endswith(".claude-plugin/plugin.json") and LISTING_FIELDS.match(line):
                    continue
                match = WEB_ADDRESS.search(line)
                if match:
                    errors.append(
                        f"{rel}:{lineno}: web address {match.group(0)!r}; cite the link field a "
                        "tool returns (url, page, feed) and name the site in words."
                    )
    return errors


def parse_skill_frontmatter(path: Path) -> dict:
    text = path.read_text()
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: missing YAML frontmatter")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError(f"{path}: unterminated YAML frontmatter")
    return yaml.safe_load(text[4:end]) or {}


def _format_error(path: Path, err) -> str:
    location = "/".join(map(str, err.path)) or "<root>"
    return f"{path}: {err.message} (at {location})"


def validate_json(path: Path, schema: dict) -> list[str]:
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        return [f"{path}: invalid JSON: {e}"]
    validator = Draft202012Validator(schema)
    return [_format_error(path, e) for e in validator.iter_errors(data)]


def validate_skill(path: Path) -> list[str]:
    try:
        fm = parse_skill_frontmatter(path)
    except ValueError as e:
        return [str(e)]
    validator = Draft202012Validator(SKILL_FRONTMATTER_SCHEMA)
    return [_format_error(path, e) for e in validator.iter_errors(fm)]


def main() -> int:
    errors: list[str] = []

    marketplace = REPO / ".claude-plugin" / "marketplace.json"
    if marketplace.exists():
        errors += validate_json(marketplace, MARKETPLACE_SCHEMA)
    else:
        errors.append(f"{marketplace}: missing")

    for plugin_json in REPO.glob("plugins/*/.claude-plugin/plugin.json"):
        errors += validate_json(plugin_json, PLUGIN_SCHEMA)
    for plugin_json in REPO.glob("plugins/*/.codex-plugin/plugin.json"):
        errors += validate_json(plugin_json, PLUGIN_SCHEMA)
    for plugin_json in REPO.glob(".cursor-plugin/plugin.json"):
        errors += validate_json(plugin_json, PLUGIN_SCHEMA)

    for skill_md in REPO.glob("plugins/*/skills/*/SKILL.md"):
        errors += validate_skill(skill_md)

    errors += find_assets(REPO)
    errors += find_directory_wording(REPO)
    errors += find_web_addresses(REPO)

    if errors:
        for err in errors:
            print(f"ERROR  {err}", file=sys.stderr)
        print(f"\n{len(errors)} error(s).", file=sys.stderr)
        return 1

    print("All manifests and skills valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
