"""scripts/validate_manifests.py flags text the Claude plugin directory refuses."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location("validate_manifests", ROOT / "scripts" / "validate_manifests.py")
assert spec and spec.loader
validate_manifests = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_manifests)


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_flags_variables_settings_files_and_shell_blocks(tmp_path: Path) -> None:
    _write(tmp_path, "plugins/demo/skills/x/SKILL.md", "Send $TOKEN.\n\n```bash\nls\n```\n")
    _write(tmp_path, "plugins/demo/.claude-plugin/plugin.json", '{"mcpServers": "./.mcp.json"}\n')
    errors = validate_manifests.find_directory_wording(tmp_path)
    assert len(errors) == 3, errors
    assert any("'$T'" in e for e in errors)
    assert any("'.mcp.json'" in e for e in errors)
    assert any("'```bash'" in e for e in errors)


def test_allows_urls_env_access_and_plain_prose(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "plugins/demo/README.md",
        "Watch https://intel.fencer.dev/outages/p/<provider>/feed and read process.env.API_URL.\n"
        "The pipeline gems are fine, and so is Ubuntu.\n",
    )
    assert validate_manifests.find_directory_wording(tmp_path) == []


def test_repository_plugins_are_clean() -> None:
    assert validate_manifests.find_directory_wording(ROOT) == []
