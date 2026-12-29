#!/usr/bin/env python3
"""Regression tests for the generated Claude plugin package."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import ModuleType


REPO_ROOT = Path(__file__).resolve().parent.parent
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build-claude-plugin.py"
PLUGIN_ROOT = REPO_ROOT / "plugins" / "claude" / "vapi"
EXPECTED_SKILLS = (
    "setup-api-key",
    "create-assistant",
    "create-structured-output",
    "vapi-prompt-builder",
    "create-tool",
    "create-call",
    "create-squad",
    "create-phone-number",
    "setup-webhook",
    "simulations",
)
RESERVED_NAMES = {"claude", "anthropic", "official", "plugin", "mcp", "test"}
ALLOWED_SKILL_KEYS = {"name", "description", "license", "compatibility", "metadata"}


def load_build_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_claude_plugin", BUILD_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load build script: {BUILD_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tree_digest(root: Path) -> dict[str, tuple[str, int]]:
    return {
        path.relative_to(root).as_posix(): (
            hashlib.sha256(path.read_bytes()).hexdigest(),
            path.stat().st_mode & 0o777,
        )
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def frontmatter_keys(skill_md: bytes) -> set[str]:
    lines = skill_md.decode("utf-8").splitlines()
    keys = set()
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line and not line[0].isspace() and ":" in line:
            keys.add(line.split(":", 1)[0])
    return keys


class ClaudePluginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.build = load_build_module()
        cls.files = cls.build.expected_plugin_files()

    def test_no_packaged_text_reads_as_bulk_or_scheduled_calling(self) -> None:
        banned = re.compile(r"campaign|schedulePlan|scheduledAt|\"customers\"|batch call|outreach", re.I)
        for relative, (contents, _mode) in self.files.items():
            if relative.suffix.lower() not in {".md", ".json"}:
                continue
            for number, line in enumerate(contents.decode().splitlines(), 1):
                self.assertIsNone(banned.search(line), f"{relative}:{number}: {line}")

    def test_create_call_is_one_call_at_a_time_with_disclosure(self) -> None:
        contents = self.files[Path("skills") / "create-call" / "SKILL.md"][0].decode()
        for banned in ("schedulePlan", '"customers"', "Batch Calls", "Scheduled Calls", "campaign"):
            self.assertNotIn(banned, contents)
        self.assertIn("## Call safeguards", contents)
        self.assertIn("This is an AI assistant calling on behalf of", contents)
        self.assertIn("This call may be recorded.", contents)

    def test_twilio_import_requires_dedicated_credentials_and_consent(self) -> None:
        phone = Path("skills/create-phone-number")
        skill = self.files[phone / "SKILL.md"][0].decode()
        providers = self.files[phone / "references/provider-api-procedures.md"][0].decode()
        twilio = providers.split("## Twilio\n", 1)[1].split("## Vonage", 1)[0]
        readme = self.files[Path("README.md")][0].decode()
        fields = {
            "VAPI_TWILIO_ACCOUNT_SID": "twilioAccountSid",
            "VAPI_TWILIO_API_KEY": "twilioApiKey",
            "VAPI_TWILIO_API_SECRET": "twilioApiSecret",
        }
        for variable, field in fields.items():
            self.assertIn(f"`{variable}` for `{field}`", twilio)
            self.assertIn(variable, skill)
            self.assertIn(variable, readme)
        self.assertNotRegex(skill + providers, r"\bTWILIO_[A-Z_]+|twilioAuthToken")
        self.assertNotIn("source them from local environment variables", skill)
        self.assertNotIn("read values from local secret environment variables", providers)
        self.assertIn("Never search for or fall back to ambient Twilio credentials", twilio)
        self.assertIn("Never request or accept secrets in chat", twilio)
        self.assertIn("Never print or log request or response bodies", twilio)
        self.assertIn("Vapi Dashboard", twilio)
        self.assertIn("explicitly confirm the transfer", readme)
        self.assertIn("Twilio Account SID, API key, and API secret", readme)
        endpoint = "https://api.vapi.ai/phone-number"
        self.assertIn(endpoint, readme)
        consent = twilio.index("explicit confirmation of both the import and this transfer to Vapi")
        self.assertLess(consent, twilio.index("Only after confirmation"))
        self.assertLess(twilio.index("Only after confirmation"), twilio.index("POST " + endpoint))
        self.assertIn('"credentialId": "<verified-vapi-credential-id>"', providers)

    def test_mcp_tool_guidance_excludes_tokens(self) -> None:
        tools = self.files[Path("skills/create-tool/references/tool-types.md")][0].decode()
        self.assertIn("Never read or forward MCP tokens", tools)
        self.assertNotIn("source them from secure local configuration", tools)
        self.assertNotIn("<secret-mcp-server-url>", tools)

    def test_exact_skill_allowlist_and_experimental_exclusion(self) -> None:
        self.assertEqual(set(self.build.INCLUDED_SKILLS), set(EXPECTED_SKILLS))
        packaged = {
            path.parts[1] for path in self.files if path.parts[0] == "skills"
        }
        self.assertEqual(packaged, set(EXPECTED_SKILLS))
        for excluded in self.build.EXCLUDED_SKILLS:
            self.assertNotIn(excluded, packaged)

    def test_all_nested_skill_files_are_included(self) -> None:
        for skill in EXPECTED_SKILLS:
            for source in (REPO_ROOT / skill).rglob("*"):
                if source.is_file() and source.name != ".DS_Store":
                    relative = Path("skills") / skill / source.relative_to(REPO_ROOT / skill)
                    self.assertIn(relative, self.files)

    def test_skills_get_connector_guidance_and_keep_frontmatter(self) -> None:
        usage = (REPO_ROOT / "claude-plugin" / "mcp-usage.md").read_bytes()
        for skill in EXPECTED_SKILLS:
            packaged = self.files[Path("skills") / skill / "SKILL.md"][0]
            canonical = (REPO_ROOT / skill / "SKILL.md").read_bytes()
            self.assertIn(usage, packaged)
            self.assertTrue(packaged.startswith(b"---\nname: " + skill.encode()))
            self.assertEqual(frontmatter_keys(packaged), frontmatter_keys(canonical))
            self.assertLessEqual(frontmatter_keys(packaged), ALLOWED_SKILL_KEYS)

    def test_compatibility_does_not_require_key_for_connector(self) -> None:
        for skill in EXPECTED_SKILLS:
            packaged = self.files[Path("skills") / skill / "SKILL.md"][0]
            frontmatter = packaged.split(b"\n---", 1)[0]
            self.assertNotIn(
                self.build.UNCONDITIONAL_KEY_COMPATIBILITY, frontmatter, skill
            )
        for skill in ("create-call", "setup-webhook", "vapi-prompt-builder"):
            packaged = self.files[Path("skills") / skill / "SKILL.md"][0]
            self.assertIn(self.build.CONNECTOR_COMPATIBILITY, packaged, skill)

    def test_no_blocked_launchers_or_claude_only_setup(self) -> None:
        for path, (contents, _mode) in self.files.items():
            if path.suffix == ".md":
                for launcher in (b"npx ", b"bunx ", b"pnpm dlx ", b"yarn dlx ",
                                 b"uvx ", b"pipx run ", b"uv run "):
                    self.assertIn(launcher, self.build.FORBIDDEN_SNIPPETS)
                for snippet in self.build.FORBIDDEN_SNIPPETS:
                    self.assertNotIn(snippet, contents, path)

    def test_files_meet_directory_limits(self) -> None:
        self.assertLess(len(self.files), 512)
        for path, (contents, _mode) in self.files.items():
            if path.suffix.lower() != ".png":
                self.assertLess(len(contents), 256 * 1024, path)
            self.assertNotIn(".DS_Store", path.parts)
            self.assertNotIn(path.parts[0], {"bin"})

    def test_manifest_contract(self) -> None:
        manifest = json.loads(self.files[Path(".claude-plugin") / "plugin.json"][0])
        self.assertEqual(manifest["name"], "vapi")
        self.assertNotIn(manifest["name"], RESERVED_NAMES)
        for field in ("version", "description", "author", "license"):
            self.assertTrue(manifest.get(field), field)
        self.assertEqual(manifest["license"], "MIT")
        icon = Path(manifest["icon"].removeprefix("./"))
        self.assertEqual(icon, Path(".claude-plugin") / "icon.png")
        self.assertIn(icon, self.files)
        self.assertEqual(icon.suffix, ".png")
        self.assertTrue(self.files[icon][0].startswith(b"\x89PNG\r\n\x1a\n"))
        for field in ("documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"):
            self.assertTrue(manifest[field].startswith("https://"), field)

    def test_mcp_points_at_listed_connector(self) -> None:
        mcp = json.loads(self.files[Path(".mcp.json")][0])
        self.assertEqual(
            mcp, {"mcpServers": {"vapi": {"type": "http", "url": "https://mcp.vapi.ai/mcp"}}}
        )

    def test_readme_is_long_enough(self) -> None:
        readme = self.files[Path("README.md")][0].decode("utf-8")
        self.assertGreaterEqual(len(readme.split()), 40)

    def test_build_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            self.build.write_plugin(Path(first))
            self.build.write_plugin(Path(second))
            self.assertEqual(tree_digest(Path(first)), tree_digest(Path(second)))
            archive_one = Path(first) / "one.zip"
            archive_two = Path(second) / "two.zip"
            self.build.write_archive(archive_one)
            self.build.write_archive(archive_two)
            self.assertEqual(archive_one.read_bytes(), archive_two.read_bytes())
            with zipfile.ZipFile(archive_one) as archive:
                self.assertIn(".claude-plugin/plugin.json", archive.namelist())

    def test_checked_in_generated_files_are_current(self) -> None:
        self.assertEqual(self.build.compare_plugin(PLUGIN_ROOT), [])

    def test_stale_generated_file_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.build.write_plugin(root)
            (root / "stale.md").write_text("stale\n")
            errors = self.build.compare_plugin(root)
            self.assertTrue(any("stale generated file" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
