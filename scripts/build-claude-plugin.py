#!/usr/bin/env python3
"""Assemble the repository's skills and the Vapi MCP connector as a Claude plugin."""

from __future__ import annotations

import argparse
import importlib.util
import os
import stat
import sys
import zipfile
from pathlib import Path
from types import ModuleType
from typing import Dict, Tuple


REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = REPO_ROOT / "claude-plugin"
DEFAULT_OUTPUT = REPO_ROOT / "plugins" / "claude" / "vapi"

PLUGIN_NAME = "vapi"
PLUGIN_VERSION = "1.0.0"
MCP_URL = "https://mcp.vapi.ai/mcp"
ICON_FILE = "vapi-mcp-icon.png"
MAX_FILE_BYTES = 256 * 1024
README_MIN_WORDS = 40
FORBIDDEN_SNIPPETS = (
    b"npx ",
    b"bunx ",
    b"pnpm dlx ",
    b"yarn dlx ",
    b"uvx ",
    b"pipx run ",
    b"uv run ",
    b"claude mcp add",
    b"mcp-remote",
)

UNCONDITIONAL_KEY_COMPATIBILITY = (
    b"compatibility: Requires internet access and a Vapi API key (VAPI_API_KEY).\n"
)
CONNECTOR_COMPATIBILITY = (
    b"compatibility: Requires internet access. Connector actions need no API key; "
    b"VAPI_API_KEY is required only for direct Vapi API operations.\n"
)

PLUGIN_MANIFEST = {
    "name": PLUGIN_NAME,
    "displayName": "Vapi",
    "version": PLUGIN_VERSION,
    "description": (
        "Build, test, and manage Vapi voice AI agents from Claude: the Vapi "
        "connector plus skills for assistants, prompts, tools, calls, campaigns, "
        "squads, phone numbers, webhooks, structured outputs, and simulations."
    ),
    "author": {"name": "Vapi", "url": "https://vapi.ai"},
    "homepage": "https://vapi.ai",
    "repository": "https://github.com/VapiAI/skills",
    "license": "MIT",
    "keywords": ["vapi", "voice-ai", "voice-agents", "telephony", "mcp"],
    "icon": "./.claude-plugin/icon.png",
    "documentationUrl": "https://docs.vapi.ai/sdk/mcp-server",
    "supportUrl": "https://docs.vapi.ai/support",
    "privacyPolicyUrl": "https://vapi.ai/privacy",
    "termsOfServiceUrl": "https://vapi.ai/terms-of-service",
}

MCP_MANIFEST = {
    "mcpServers": {
        "vapi": {
            "type": "http",
            "url": MCP_URL,
        }
    }
}


def load_codex_build() -> ModuleType:
    """Reuse the Codex build's skill allowlist and helpers so both packages agree."""
    path = REPO_ROOT / "scripts" / "build-codex-plugin.py"
    spec = importlib.util.spec_from_file_location("build_codex_plugin", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load build script: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CODEX = load_codex_build()
INCLUDED_SKILLS = CODEX.INCLUDED_SKILLS
EXCLUDED_SKILLS = CODEX.EXCLUDED_SKILLS


def skill_bytes(source: Path) -> bytes:
    """Return the packaged copy of a skill file. Canonical sources stay unchanged."""
    contents = source.read_bytes()
    if source.name != "SKILL.md":
        return contents
    if not contents.startswith(b"---"):
        raise ValueError(f"skill is missing YAML frontmatter: {source}")
    usage = (SOURCE_DIR / "mcp-usage.md").read_bytes()
    frontmatter_end = contents.index(b"\n---", 4) + len(b"\n---")
    frontmatter = contents[:frontmatter_end].replace(
        UNCONDITIONAL_KEY_COMPATIBILITY, CONNECTOR_COMPATIBILITY
    )
    contents = frontmatter + b"\n\n" + usage + contents[frontmatter_end:]
    for block in CODEX.CLAUDE_MCP_BLOCKS:
        contents = contents.replace(block, b"\n")
    return contents


def check_package(files: Dict[Path, Tuple[bytes, int]]) -> None:
    """Fail on anything the Claude directory would block."""
    for relative, (contents, _mode) in files.items():
        if len(contents) > MAX_FILE_BYTES and relative.suffix.lower() != ".png":
            raise ValueError(f"file exceeds 256 KiB: {relative}")
        if relative.suffix.lower() == ".md":
            for snippet in FORBIDDEN_SNIPPETS:
                if snippet in contents:
                    raise ValueError(
                        f"generated file contains {snippet.decode().strip()!r}: {relative}"
                    )
    readme = files[Path("README.md")][0].decode("utf-8")
    prose = []
    in_code = False
    for line in readme.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if not in_code:
            prose.append(line)
    if len(" ".join(prose).split()) < README_MIN_WORDS:
        raise ValueError(f"README.md has fewer than {README_MIN_WORDS} words")


def expected_plugin_files() -> Dict[Path, Tuple[bytes, int]]:
    expected: Dict[Path, Tuple[bytes, int]] = {
        Path(".claude-plugin") / "plugin.json": (CODEX.json_bytes(PLUGIN_MANIFEST), 0o644),
        Path(".mcp.json"): (CODEX.json_bytes(MCP_MANIFEST), 0o644),
        Path("README.md"): ((SOURCE_DIR / "README.md").read_bytes(), 0o644),
    }
    icon = SOURCE_DIR / "assets" / ICON_FILE
    if not icon.is_file():
        raise ValueError(f"plugin icon is missing: {icon}")
    expected[Path(".claude-plugin") / "icon.png"] = (icon.read_bytes(), 0o644)

    for skill_name in INCLUDED_SKILLS:
        skill_dir = REPO_ROOT / skill_name
        if not (skill_dir / "SKILL.md").is_file():
            raise ValueError(f"included skill is missing SKILL.md: {skill_name}")
        for source in CODEX.source_files(skill_dir):
            relative = Path("skills") / skill_name / source.relative_to(skill_dir)
            mode = 0o755 if source.stat().st_mode & stat.S_IXUSR else 0o644
            expected[relative] = (skill_bytes(source), mode)

    check_package(expected)
    return expected


def compare_plugin(plugin_root: Path) -> list[str]:
    expected = expected_plugin_files()
    existing = CODEX.existing_plugin_files(plugin_root)
    errors = []
    for path in sorted(set(expected) - set(existing), key=lambda item: item.as_posix()):
        errors.append(f"missing generated file: {plugin_root / path}")
    for path in sorted(set(existing) - set(expected), key=lambda item: item.as_posix()):
        errors.append(f"stale generated file: {plugin_root / path}")
    for path in sorted(set(expected) & set(existing), key=lambda item: item.as_posix()):
        if existing[path] != expected[path]:
            errors.append(f"out-of-date generated file: {plugin_root / path}")
    return errors


def write_plugin(plugin_root: Path) -> None:
    expected = expected_plugin_files()
    plugin_root.mkdir(parents=True, exist_ok=True)

    existing = CODEX.existing_plugin_files(plugin_root)
    for relative in sorted(set(existing) - set(expected), key=lambda item: item.as_posix()):
        (plugin_root / relative).unlink()

    for relative, (contents, mode) in expected.items():
        destination = plugin_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(contents)
        os.chmod(destination, mode)

    for directory in sorted(
        (path for path in plugin_root.rglob("*") if path.is_dir()),
        key=lambda item: len(item.parts),
        reverse=True,
    ):
        if not any(directory.iterdir()):
            directory.rmdir()


def write_archive(archive_path: Path) -> None:
    """Write a deterministic ZIP for uploading to claude.ai for testing."""
    expected = expected_plugin_files()
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        archive_path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for relative, (contents, mode) in sorted(
            expected.items(), key=lambda item: item[0].as_posix()
        ):
            info = zipfile.ZipInfo(relative.as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(info, contents, compresslevel=9)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if generated files are stale")
    parser.add_argument(
        "--output", type=Path, default=DEFAULT_OUTPUT, help="Plugin output directory"
    )
    parser.add_argument(
        "--archive", type=Path, help="Optional deterministic ZIP archive output path"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    plugin_root = args.output.expanduser().resolve()

    if args.check:
        errors = compare_plugin(plugin_root)
        if errors:
            print("Claude plugin assembly check failed:", file=sys.stderr)
            for error in errors:
                print(f"- {error}", file=sys.stderr)
            raise SystemExit(1)
        print(f"Claude plugin assembly is current: {plugin_root}")
        return

    write_plugin(plugin_root)
    print(f"Built Claude plugin: {plugin_root}")
    if args.archive is not None:
        archive_path = args.archive.expanduser().resolve()
        write_archive(archive_path)
        print(f"Built Claude plugin archive: {archive_path}")


if __name__ == "__main__":
    main()
