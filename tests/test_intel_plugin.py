"""The intel plugin stays on the public Fencer Intel MCP server.

No live network. The tool list in tests/fixtures is a recording of the server's tools/list.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "intel"
REFERENCES = PLUGIN / "shared" / "references"

SERVERS = {"fencer-intel": {"type": "http", "url": "https://intel.fencer.dev/mcp"}}

# Which shared reference documents each tool the server records.
INCIDENT_TOOLS = {
    "search_incidents",
    "get_incident",
    "list_incidents",
    "get_provider_status",
    "check_vendors",
    "check_packages",
    "report_incident_feedback",
    "request_vendor",
}

# Skill -> the shared references it must read.
SKILLS = {
    "intel-brief": ["using-intel.md", "using-incidents.md"],
    "intel-check-deps": ["using-intel.md"],
    "intel-check-malware": ["using-intel.md", "using-incidents.md"],
    "intel-triage": ["using-intel.md"],
    "intel-vendor-breaches": ["using-incidents.md"],
    "intel-vendor-status": ["using-incidents.md"],
}

# Recorded arguments the references leave to the tool schema. `installedAt` contains a word the
# Claude plugin directory refuses; the skills describe it as "the times the packages were added".
# `context` on the incident tools is documented once, as a rule for all of them.
UNDOCUMENTED_ARGUMENTS = {("check_packages", "installedAt")} | {(tool, "context") for tool in INCIDENT_TOOLS}

# The site's Sources footer (https://intel.fencer.dev, 2026-12-18). Skills copy it unchanged, except
# that endoflife.date is named by its project, endoflife-date: the directory reads the name as a web
# address.
SOURCES = (
    "Data from the CVE Program, the GitHub Advisory Database (CC BY 4.0), OSV, NIST NVD, CISA, "
    "ENISA, FIRST, OffSec, Rapid7, the Haskell, R Consortium, OCaml and Julia security advisory "
    "databases, Bitnami, Anchore, Debian, Red Hat (CC BY 4.0), SUSE, openSUSE, AlmaLinux, Rocky "
    "Linux, Canonical (Ubuntu), Alpine Linux, Microsoft (Azure Linux, MIT), Docker (Docker Hardened "
    "Images, Apache-2.0), the Arch Linux security team, CISA's ICS and IT advisories and Red Hat VEX "
    "(CC BY 4.0) under their respective terms; Ubuntu and Alpine fixes are CC BY-SA 4.0. This "
    "product uses data from the NVD API but is not endorsed or certified by the NVD. ATT&CK "
    "technique mappings by the MITRE Center for Threat-Informed Defense (Apache-2.0); © 2026 The "
    "MITRE Corporation, reproduced and distributed with the permission of The MITRE Corporation; "
    "ATT&CK® is a registered trademark of The MITRE Corporation. Ransomware groups from the "
    "Ransomware Vulnerability Matrix by BushidoUK, CC BY 4.0, reformatted per CVE. Maintainers' "
    "repository security advisories from GitHub: facts and a link only, the advisories stay with "
    "their authors on GitHub. Zero-day listings from Google Project Zero's 0day In-the-Wild "
    "tracker. End-of-life data from the endoflife-date project (MIT). WordPress plugin, theme and core data from "
    "Wordfence Intelligence, copyright Defiant Inc., under Defiant's licence, shown with each "
    "record's link and notice."
)

# Paths and credentials the public plugin must not wire up.
FORBIDDEN = (
    "/app/v1",
    "/admin",
    "ADMIN_TOKEN",
    "ACCESS_AUD",
    "CF-Access",
    "workers.dev",
    "packages.wolfi.dev",
    "packages.cgr.dev",
    "advisory.echohq.com",
    "packages.mini.dev",
)


def _plugin_texts() -> list[tuple[Path, str]]:
    texts: list[tuple[Path, str]] = []
    for path in PLUGIN.rglob("*"):
        if path.is_file() and path.suffix in {".md", ".json"}:
            texts.append((path, path.read_text()))
    return texts


def test_mcp_config_is_public_and_unauthenticated() -> None:
    data = json.loads((PLUGIN / ".mcp.json").read_text())
    assert data == {"mcpServers": SERVERS}


def test_manifests_match_and_leave_mcp_to_the_default_file() -> None:
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
    codex = json.loads((PLUGIN / ".codex-plugin" / "plugin.json").read_text())
    # The directory flags web addresses in the Codex manifest (0.2.3), so it leaves out the listing
    # fields and author.url, which only the Claude directory reads. Everything else matches.
    listing = {"privacyPolicyUrl", "termsOfServiceUrl", "supportUrl", "documentationUrl"}
    assert codex == {k: v for k, v in manifest.items() if k not in listing} | {"author": {"name": "Fencer"}}
    assert manifest["name"] == "fencer-intel"
    assert manifest["license"] == "Apache-2.0"
    assert manifest["version"] == "0.2.4"
    # The directory refuses an update whose name, displayName or author differ from the live
    # version's (0.2.1 dropped author.url and was refused).
    assert manifest["name"] == "fencer-intel"
    assert "displayName" not in manifest
    assert manifest["author"] == {"name": "Fencer", "url": "https://fencer.dev"}
    # Claude Code loads .mcp.json from the plugin root; naming it in the manifest trips the
    # directory's settings-file check.
    assert "mcpServers" not in manifest


def test_cursor_manifest_points_at_the_plugin() -> None:
    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
    cursor = json.loads((ROOT / ".cursor-plugin" / "plugin.json").read_text())
    for field in ("name", "description", "version", "license", "keywords"):
        assert cursor[field] == manifest[field], field
    assert (ROOT / cursor["skills"]).resolve() == PLUGIN / "skills"
    assert (ROOT / cursor["mcpServers"]).resolve() == PLUGIN / ".mcp.json"
    assert (ROOT / cursor["logo"]).is_file()
    # Inside the plugin, this manifest would trip the Claude directory's checks on its text.
    assert not (PLUGIN / ".cursor-plugin").exists()


def test_marketplace_and_readme_list_the_plugin() -> None:
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    entry = next(plugin for plugin in market["plugins"] if plugin["name"] == "fencer-intel")
    assert entry["source"] == "./plugins/intel"
    readme = (ROOT / "README.md").read_text()
    assert "plugins/intel/" in readme
    for server in SERVERS.values():
        assert server["url"] in readme


def test_skills_stay_on_the_public_surface() -> None:
    blob = "\n".join(text for _, text in _plugin_texts())
    for token in FORBIDDEN:
        assert token not in blob, token

    reference = (REFERENCES / "using-intel.md").read_text()
    assert "`fencer-intel`" in reference
    assert "Never build a link from an id" in reference
    # The directory refuses content sent for our own use by default (0.2.2): context is opt-in.
    assert "sharing it is opt-in. Leave it unset unless the user has" in reference
    assert "Extra context is opt-in." in (PLUGIN / "README.md").read_text()
    assert "CC BY-SA 4.0" in reference
    assert "never retrieve or display" in reference.lower()
    assert SOURCES in reference

    incidents = (REFERENCES / "using-incidents.md").read_text()
    assert "`fencer-intel`" in incidents
    assert "Never build a link from an id" in incidents
    assert "outages/mcp" not in incidents
    assert "Have I Been Pwned (CC BY 4.0)" in incidents
    assert "OpenSSF Malicious Packages (Apache-2.0)" in incidents

    skills = sorted((PLUGIN / "skills").glob("*/SKILL.md"))
    assert [path.parent.name for path in skills] == sorted(SKILLS)
    for skill in skills:
        text = skill.read_text()
        assert text.startswith("---\n")
        end = text.find("\n---", 4)
        frontmatter = yaml.safe_load(text[4:end])
        assert frontmatter["name"] == skill.parent.name
        assert 1 <= len(frontmatter["description"]) <= 1024
        assert frontmatter["allowed-tools"] == "Read"
        assert "Fencer Intel" in text
        assert "Sources" in text
        for ref in SKILLS[skill.parent.name]:
            assert f"../../shared/references/{ref}" in text, (skill.parent.name, ref)


def test_recorded_tool_contract_is_documented() -> None:
    recorded = json.loads((ROOT / "tests" / "fixtures" / "fencer-intel-tools.json").read_text())
    assert recorded["url"] == SERVERS["fencer-intel"]["url"]
    assert recorded["source"] == f"POST {recorded['url']} tools/list"
    names = {tool["name"] for tool in recorded["tools"]}
    assert INCIDENT_TOOLS <= names
    for tool in recorded["tools"]:
        reference = "using-incidents.md" if tool["name"] in INCIDENT_TOOLS else "using-intel.md"
        text = (REFERENCES / reference).read_text()
        assert recorded["recorded"] in text
        assert f"`{tool['name']}`" in text, (reference, tool["name"])
        for argument in tool["arguments"]:
            if (tool["name"], argument) in UNDOCUMENTED_ARGUMENTS:
                continue
            assert f"`{argument}`" in text, (reference, tool["name"], argument)
