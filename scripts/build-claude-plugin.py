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
        "connector plus skills for assistants, prompts, tools, calls, squads, "
        "phone numbers, webhooks, structured outputs, and simulations. Calls through "
        "the connector need your approval and open by saying an AI assistant is "
        "calling on your behalf; the skills tell Claude to do the same for direct "
        "API calls and to tell people when a call is recorded."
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
# The Claude directory does not list bulk or scheduled calling, so the Claude
# plugin leaves out the campaign skill that the Codex package ships.
CLAUDE_ONLY_EXCLUDED_SKILLS = ("create-campaign",)
INCLUDED_SKILLS = tuple(
    skill for skill in CODEX.INCLUDED_SKILLS if skill not in CLAUDE_ONLY_EXCLUDED_SKILLS
)
EXCLUDED_SKILLS = tuple(CODEX.EXCLUDED_SKILLS) + CLAUDE_ONLY_EXCLUDED_SKILLS


# Claude-only edits to packaged skills, keyed by skill name. The Claude directory
# does not list bulk, scheduled, or unattended calling, so the Claude copy of
# create-call covers one call at a time. Each `old` must appear exactly once.
CALL_SAFEGUARDS = b"""
## Call safeguards

An outbound phone call reaches a real person. Follow these rules for every call, whether you place it through the Vapi connector or directly through the API:

1. Place one call at a time, with the user present. Don't call a list of numbers, and don't set a call to run later.
2. Ask the user who the call is on behalf of.
3. Show the user the destination number and the assistant, and place the call only after they approve it.
4. Open every phone call by saying an AI is calling: "This is an AI assistant calling on behalf of {name}."
   - Through the connector: `create_call` adds the disclosure itself. It plays before the assistant's first message, or at the start of the recording consent message if the assistant has a recording consent plan. Don't add it again.
   - Directly through the API: if the assistant has no recording consent plan, start `assistantOverrides.firstMessage` with the disclosure and set `assistantOverrides.firstMessageMode` to `assistant-speaks-first`. If it has one, the consent message plays first, so start `assistantOverrides.compliancePlan.recordingConsentPlan.message` with the disclosure instead, and keep the plan's `type`.
5. Recording is on by default (`artifactPlan.recordingEnabled`), and Vapi doesn't announce it on its own. If recording is on, tell the person:
   - If the assistant has a recording consent plan (`compliancePlan.recordingConsentPlan`), its consent message tells them.
   - Otherwise, say "This call may be recorded." right after the AI disclosure. Through the connector, start the `firstMessage` greeting with it. In a direct API call, put it right after the disclosure in `assistantOverrides.firstMessage`.
   - If recording is off, leave it out.

For example, a direct API call for Jordan Lee, recorded, with no recording consent plan:

```json
{
  "assistantId": "assistant-id",
  "phoneNumberId": "phone-number-id",
  "customer": { "number": "+11234567890" },
  "assistantOverrides": {
    "firstMessageMode": "assistant-speaks-first",
    "firstMessage": "This is an AI assistant calling on behalf of Jordan Lee. This call may be recorded. Hi, I'm calling about your appointment tomorrow."
  }
}
```
"""

SKILL_REPLACEMENTS: Dict[str, Tuple[Tuple[bytes, bytes], ...]] = {
    "create-call": (
        (
            b"description: Create one-off outbound phone calls, web calls, scheduled calls, "
            b"and simple batch calls using the Vapi API. Use when making or testing "
            b"individual calls or initiating a bounded /call request programmatically. "
            b"Use create-campaign for a persistent multi-contact Campaign with lifecycle, "
            b"reporting, cancellation, duplication, or campaign webhooks.\n",
            b"description: Create one-off outbound phone calls and web calls using the "
            b"Vapi API. Place one outbound call at a time after user approval; open phone "
            b"calls with an AI disclosure and a recording notice when recording is "
            b"enabled. Use when making or testing an individual call or initiating a "
            b"single /call request programmatically.\n",
        ),
        (
            b"Initiate outbound phone calls, web calls, and batch calls using Vapi's API.",
            b"Initiate one-off outbound phone calls and web calls using Vapi's API.",
        ),
        (
            b"Review TCPA consent requirements before launching automated call campaigns.",
            b"Review TCPA consent requirements before placing calls.",
        ),
        (
            b"> **Setup:** Ensure `VAPI_API_KEY` is set. See the `setup-api-key` skill if needed.\n",
            b"> **Setup:** Ensure `VAPI_API_KEY` is set. See the `setup-api-key` skill if needed.\n"
            + CALL_SAFEGUARDS,
        ),
    ),
}
# Every runnable phone-call example in the Claude copy of create-call opens
# with the AI disclosure and the recording notice (recording is on by default).
OPENER = (
    b"This is an AI assistant calling on behalf of Jordan Lee. "
    b"This call may be recorded."
)
CREATE_CALL_EXAMPLE_EDITS: Tuple[Tuple[bytes, bytes], ...] = (
    (
        b"## Quick Start \xe2\x80\x94 Outbound Phone Call\n",
        b"## Quick Start \xe2\x80\x94 Outbound Phone Call\n\n"
        b"Each phone-call example below assumes the assistant has no recording consent "
        b"plan. It opens with the AI disclosure and, because recording is on by "
        b"default, the recording notice. If the assistant has a recording consent "
        b"plan, its consent message plays first, so put the disclosure there instead, "
        b"as rule 4 of the call safeguards above describes. Replace Jordan Lee with "
        b"the name the user gives.\n",
    ),
    (
        b'    "customer": {\n      "number": "+11234567890"\n    }\n  }\'\n',
        b'    "customer": {\n      "number": "+11234567890"\n    },\n'
        b'    "assistantOverrides": {\n'
        b'      "firstMessageMode": "assistant-speaks-first",\n'
        b'      "firstMessage": "' + OPENER + b' Hi, this is a test call."\n'
        b"    }\n  }'\n",
    ),
    (
        b'  customer: {\n    number: "+11234567890",\n  },\n});\n',
        b'  customer: {\n    number: "+11234567890",\n  },\n'
        b"  assistantOverrides: {\n"
        b'    firstMessageMode: "assistant-speaks-first",\n'
        b'    firstMessage: "' + OPENER + b' Hi, this is a test call.",\n'
        b"  },\n});\n",
    ),
    (
        b'        "customer": {"number": "+11234567890"},\n    },\n)\n',
        b'        "customer": {"number": "+11234567890"},\n'
        b'        "assistantOverrides": {\n'
        b'            "firstMessageMode": "assistant-speaks-first",\n'
        b'            "firstMessage": "' + OPENER + b' Hi, this is a test call.",\n'
        b"        },\n    },\n)\n",
    ),
    (
        b'    "numberE164CheckEnabled": true\n  }\n}\n',
        b'    "numberE164CheckEnabled": true\n  },\n'
        b'  "assistantOverrides": {\n'
        b'    "firstMessageMode": "assistant-speaks-first",\n'
        b'    "firstMessage": "' + OPENER + b' Hi John, I\'m calling about your order."\n'
        b"  }\n}\n",
    ),
    (
        b'"firstMessage": "Hello! This is a test call.",',
        b'"firstMessage": "' + OPENER + b' Hello! This is a test call.",',
    ),
    (
        b'    "orderId": "ORD-12345",\n    "department": "billing"\n  }\n}\n',
        b'    "orderId": "ORD-12345",\n    "department": "billing"\n  },\n'
        b'  "assistantOverrides": {\n'
        b'    "firstMessageMode": "assistant-speaks-first",\n'
        b'    "firstMessage": "' + OPENER + b' I\'m calling about order ORD-12345."\n'
        b"  }\n}\n",
    ),
)
SKILL_REPLACEMENTS["create-call"] += CREATE_CALL_EXAMPLE_EDITS

# Claude-only edits to packaged reference files, keyed by path from the repo root.
# The prompt-builder example avoids campaign and scheduling terms the directory
# reads as bulk calling.
REFERENCE_REPLACEMENTS: Dict[str, Tuple[Tuple[bytes, bytes], ...]] = {
    "vapi-prompt-builder/references/identifier-hygiene.md": (
        (
            b'- `schedule_after_approval` -> "prepare follow-ups to schedule after approval" when speaking to the caller',
            b'- `send_after_approval` -> "prepare follow-ups to send after approval" when speaking to the caller',
        ),
        (
            b'pass outreachMode: "draft_only".',
            b'pass followUpMode: "draft_only".',
        ),
        (
            b'start_lead_onboarding_workflow(campaignName: "Q3 AI Infra Sponsors", outreachMode: "draft_only", confirmedByUser: true)',
            b'start_lead_onboarding_workflow(contactName: "Jordan Lee", followUpMode: "draft_only", confirmedByUser: true)',
        ),
    ),
    "vapi-prompt-builder/references/capability-grounding.md": (
        (
            b"prepare them to schedule after approval",
            b"prepare them to send after approval",
        ),
    ),
}


def apply_replacements(label: str, contents: bytes, edits) -> bytes:
    for old, new in edits:
        if contents.count(old) != 1:
            raise ValueError(f"{label}: expected one match for {old[:60]!r}")
        contents = contents.replace(old, new)
    return contents


# Sections cut from packaged skills: everything from the first marker up to,
# but not including, the second.
SKILL_CUTS: Dict[str, Tuple[Tuple[bytes, bytes], ...]] = {
    "create-call": ((b"## Scheduled Calls\n", b"## Call with Metadata\n"),),
}


def apply_skill_edits(skill_name: str, contents: bytes) -> bytes:
    contents = apply_replacements(skill_name, contents, SKILL_REPLACEMENTS.get(skill_name, ()))
    for start, end in SKILL_CUTS.get(skill_name, ()):
        if contents.count(start) != 1 or contents.count(end) != 1:
            raise ValueError(f"{skill_name}: section markers not found once: {start!r}")
        head, rest = contents.split(start)
        _cut, tail = rest.split(end)
        contents = head + end + tail
    return contents


def skill_bytes(source: Path) -> bytes:
    """Return the packaged copy of a skill file. Canonical sources stay unchanged."""
    contents = source.read_bytes()
    if source.name != "SKILL.md":
        key = source.relative_to(REPO_ROOT).as_posix()
        return apply_replacements(key, contents, REFERENCE_REPLACEMENTS.get(key, ()))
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
    return apply_skill_edits(source.parent.name, contents)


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
