#!/usr/bin/env python3
"""Regression tests for the generated Codex plugin submission package."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import ModuleType


REPO_ROOT = Path(__file__).resolve().parent.parent
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build-codex-plugin.py"
EXPECTED_SKILLS = (
    "setup-api-key",
    "create-assistant",
    "create-structured-output",
    "vapi-prompt-builder",
    "create-tool",
    "create-call",
    "create-campaign",
    "create-squad",
    "create-phone-number",
    "setup-webhook",
    "simulations",
)


def load_build_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("build_codex_plugin", BUILD_SCRIPT)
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


def relative_luminance(hex_color: str) -> float:
    channels = [int(hex_color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [
        channel / 12.92
        if channel <= 0.04045
        else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_against_white(hex_color: str) -> float:
    return 1.05 / (relative_luminance(hex_color) + 0.05)


class CodexPluginTests(unittest.TestCase):
    def test_exact_skill_allowlist_and_experimental_exclusion(self) -> None:
        build = load_build_module()
        self.assertEqual(build.INCLUDED_SKILLS, EXPECTED_SKILLS)
        self.assertEqual(
            build.EXCLUDED_SKILLS, ("vapi-bootstrap-framework", "vapi-demo")
        )
        for excluded_name in build.EXCLUDED_SKILLS:
            excluded_skill = REPO_ROOT / excluded_name / "SKILL.md"
            self.assertTrue(excluded_skill.is_file())
            self.assertIn(
                "experimental reference workflow",
                excluded_skill.read_text(encoding="utf-8").lower(),
            )

        generated_skills = REPO_ROOT / "plugins" / build.PLUGIN_NAME / "skills"
        self.assertEqual(
            sorted(path.name for path in generated_skills.iterdir() if path.is_dir()),
            sorted(EXPECTED_SKILLS),
        )
        for excluded_name in build.EXCLUDED_SKILLS:
            self.assertFalse((generated_skills / excluded_name).exists())

    def test_all_nested_skill_files_are_included(self) -> None:
        build = load_build_module()
        expected = build.expected_plugin_files(REPO_ROOT)
        for skill_name in EXPECTED_SKILLS:
            source_root = REPO_ROOT / skill_name
            source_files = list(build.source_files(source_root))
            self.assertTrue(source_files)
            for source in source_files:
                generated = (
                    Path("skills") / skill_name / source.relative_to(source_root)
                )
                self.assertIn(generated, expected)
                self.assertEqual(
                    expected[generated][0],
                    build.plugin_source_bytes(source),
                )

    def test_generated_skills_remove_claude_only_setup(self) -> None:
        build = load_build_module()
        expected = build.expected_plugin_files(REPO_ROOT)
        for path, (contents, _mode) in expected.items():
            if path.parts[:1] == ("skills",) and path.name == "SKILL.md":
                self.assertNotIn(b"claude mcp add", contents)

    def test_generated_skills_use_openai_interface_files(self) -> None:
        build = load_build_module()
        self.assertEqual(tuple(build.SKILL_INTERFACES), EXPECTED_SKILLS)
        expected = build.expected_plugin_files(REPO_ROOT)

        for skill_name in EXPECTED_SKILLS:
            source_skill = REPO_ROOT / skill_name / "SKILL.md"
            generated_skill = Path("skills") / skill_name / "SKILL.md"
            interface_path = (
                Path("skills") / skill_name / "agents" / "openai.yaml"
            )
            self.assertIn(b"\ncompatibility:", source_skill.read_bytes())
            self.assertIn(b"\nmetadata:\n", source_skill.read_bytes())
            self.assertNotIn(b"\ncompatibility:", expected[generated_skill][0])
            self.assertNotIn(b"\nmetadata:\n", expected[generated_skill][0])
            self.assertIn(interface_path, expected)

            interface_contents = expected[interface_path][0].decode("utf-8")
            settings = build.SKILL_INTERFACES[skill_name]
            for key in ("display_name", "short_description", "default_prompt"):
                self.assertIn(f"  {key}: ", interface_contents)
            self.assertGreaterEqual(len(settings["short_description"]), 25)
            self.assertLessEqual(len(settings["short_description"]), 64)
            self.assertIn(f"${skill_name}", settings["default_prompt"])

    def test_official_brand_assets_are_included(self) -> None:
        build = load_build_module()
        expected = build.expected_plugin_files(REPO_ROOT)
        source_hashes = {
            "vapi-logomark.svg": "5943c184d83cb76e3a5b88134b9cb5e09d022f5d0b35b5b1a9171a59172b9dd6",
        }
        for asset_name in build.PLUGIN_ASSET_FILES:
            source = REPO_ROOT / "codex-plugin" / "assets" / asset_name
            generated = Path("assets") / asset_name
            self.assertIn(generated, expected)
            self.assertEqual(expected[generated][0], source.read_bytes())
            self.assertEqual(
                hashlib.sha256(source.read_bytes()).hexdigest(),
                source_hashes[asset_name],
            )

    def test_manifest_and_marketplace_paths_are_valid(self) -> None:
        build = load_build_module()
        plugin_root = REPO_ROOT / "plugins" / build.PLUGIN_NAME
        manifest = json.loads(
            (plugin_root / "plugin.json").read_text(encoding="utf-8")
        )
        marketplace_path = REPO_ROOT / ".agents" / "plugins" / "marketplace.json"
        marketplace = json.loads(marketplace_path.read_text(encoding="utf-8"))

        self.assertEqual(manifest["name"], "vapi-voice-ai-connected")
        self.assertNotIn("skills", manifest)
        self.assertTrue((plugin_root / "skills").is_dir())
        self.assertNotIn("mcpServers", manifest)
        self.assertNotIn("apps", manifest)
        self.assertEqual(manifest["author"]["email"], "support@vapi.ai")
        self.assertEqual(manifest["repository"], "https://github.com/VapiAI/skills")
        interface = manifest["extensions"]["com.openai"]["interface"]
        self.assertLessEqual(len(interface["shortDescription"]), 30)
        self.assertEqual(interface["privacyPolicyURL"], "https://vapi.ai/privacy")
        self.assertEqual(interface["supportURL"], "https://docs.vapi.ai/support")
        self.assertIn(
            "MCP server source: https://github.com/VapiAI/mcp-server",
            interface["longDescription"],
        )
        self.assertEqual(
            interface["termsOfServiceURL"],
            "https://vapi.ai/terms-of-service",
        )
        self.assertEqual(interface["brandColor"], "#000714")
        self.assertGreaterEqual(contrast_against_white(interface["brandColor"]), 2.0)
        for field in ("composerIcon", "logo"):
            asset_path = interface[field]
            self.assertEqual(asset_path, "./assets/vapi-logomark.svg")
            self.assertTrue((plugin_root / asset_path).is_file())
        self.assertEqual(marketplace["name"], "vapi-skills")
        self.assertEqual(len(marketplace["plugins"]), 1)
        entry = marketplace["plugins"][0]
        self.assertEqual(entry["name"], manifest["name"])
        self.assertEqual(entry["source"], {
            "source": "local",
            "path": "./plugins/vapi-voice-ai-connected",
        })
        self.assertTrue((REPO_ROOT / entry["source"]["path"]).is_dir())
        self.assertEqual(entry["policy"]["installation"], "AVAILABLE")
        self.assertEqual(entry["policy"]["authentication"], "ON_INSTALL")

    def test_mcp_oauth_package_and_review_contract(self) -> None:
        build = load_build_module()
        plugin_root = REPO_ROOT / "plugins" / build.PLUGIN_NAME
        mcp = json.loads((plugin_root / "mcp.json").read_text())
        self.assertEqual(set(mcp["mcpServers"]), {"vapi"})
        server = mcp["mcpServers"]["vapi"]
        self.assertEqual(server["url"], "https://mcp.vapi.ai/mcp")
        self.assertEqual(server["type"], "streamable-http")
        self.assertNotIn("headers", server)
        auth = server["extensions"]["com.openai"]["auth"]
        self.assertEqual(auth["type"], "oauth")
        oauth = "https://auth.mcp.vapi.ai/oauth2"
        self.assertEqual(auth["authorizationUrl"], f"{oauth}/authorize")
        self.assertEqual(auth["tokenUrl"], f"{oauth}/token")
        self.assertEqual(auth["registrationUrl"], f"{oauth}/register")
        self.assertEqual(auth["client"], {"mode": "dcr"})
        self.assertEqual(auth["baseScopes"], ["openid", "offline_access"])
        manifest = json.loads((plugin_root / "plugin.json").read_text())
        extension = manifest["extensions"]["com.openai"]
        self.assertNotIn("countries", extension["publication"])
        self.assertNotIn("demo_recording_url", extension["review"])
        cases = extension["review"]["test_cases"]
        self.assertEqual(len(cases["positive"]), 5)
        self.assertEqual(len(cases["negative"]), 3)
        for case in cases["positive"]:
            for field in ("description", "prompt", "tools_triggered", "expected_behavior"):
                self.assertTrue(case[field])
        for skill in EXPECTED_SKILLS:
            text = (plugin_root / "skills" / skill / "SKILL.md").read_text()
            self.assertIn("## Connected Vapi account", text)
            self.assertIn("not prerequisites for a supported connected MCP action", text)
        webhook = (plugin_root / "skills" / "setup-webhook" / "SKILL.md").read_text()
        self.assertNotIn("curl -sSL https://vapi.ai/install.sh | bash", webhook)

    def test_archive_preserves_live_mcp_auth_settings(self) -> None:
        build = load_build_module()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "plugin.zip"
            build.write_archive(REPO_ROOT, path)
            with zipfile.ZipFile(path) as archive:
                mcp = json.loads(archive.read("mcp.json"))

        auth = mcp["mcpServers"]["vapi"]["extensions"]["com.openai"]["auth"]
        issuer = "https://auth.mcp.vapi.ai"
        for field in ("baseScopes", "defaultScopes", "scopesSupported"):
            self.assertCountEqual(auth[field], ["offline_access", "openid"], field)
        self.assertEqual(auth["revocationUrl"], f"{issuer}/oauth2/revoke")
        self.assertEqual(auth["authorizationServerBase"], issuer)
        self.assertIs(auth["authorizationResponseIssParameterSupported"], True)
        self.assertIs(auth["oidcEnabled"], True)
        self.assertCountEqual(
            auth["oidcScopesSupported"], ["email", "offline_access", "openid", "profile"]
        )
        self.assertEqual(
            auth["oidcConfigurationUrl"], f"{issuer}/.well-known/openid-configuration"
        )
        self.assertEqual(auth["oidcUserinfoEndpoint"], f"{issuer}/oauth2/userinfo")

    def test_submission_materials_are_reviewer_ready(self) -> None:
        materials = json.loads(
            (REPO_ROOT / "codex-plugin" / "submission-materials.json").read_text(
                encoding="utf-8"
            )
        )
        listing = materials["listing"]
        self.assertEqual(listing["pluginIdentifier"], "vapi-voice-ai-connected")
        (logo,) = materials["brandAssets"]["files"]
        self.assertEqual(logo["path"], listing["logo"])
        self.assertEqual(logo["path"], "codex-plugin/assets/vapi-logomark.svg")
        self.assertEqual(
            logo["sourceFileSha256"],
            hashlib.sha256((REPO_ROOT / logo["path"]).read_bytes()).hexdigest(),
        )
        self.assertEqual(listing["websiteURL"], "https://vapi.ai")
        self.assertEqual(listing["supportURL"], "https://docs.vapi.ai/support")
        self.assertEqual(listing["brandColor"], "#000714")
        self.assertLessEqual(len(listing["shortDescription"]), 30)
        self.assertEqual(listing["privacyPolicyURL"], "https://vapi.ai/privacy")
        self.assertEqual(
            listing["termsOfServiceURL"],
            "https://vapi.ai/terms-of-service",
        )
        self.assertEqual(len(materials["starterPrompts"]), 3)
        self.assertEqual(len(materials["positiveTestCases"]), 5)
        self.assertEqual(len(materials["negativeTestCases"]), 3)
        self.assertEqual(
            materials["availability"]["status"],
            "owner-selection-required",
        )
        self.assertEqual(
            materials["credentialArchitecture"]["submissionMode"],
            "With MCP",
        )
        self.assertEqual(len(materials["ownerActions"]), 6)
        for notes in materials["releaseNotes"].values():
            self.assertTrue(notes.strip())
        publication = load_build_module().portable_manifest(REPO_ROOT)["extensions"]["com.openai"]["publication"]
        self.assertTrue(publication["release_notes"].strip())

    def test_build_is_deterministic(self) -> None:
        build = load_build_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_root = Path(temporary_directory)
            first = temporary_root / "first" / build.PLUGIN_NAME
            second = temporary_root / "second" / build.PLUGIN_NAME
            first_marketplace = temporary_root / "first-marketplace.json"
            second_marketplace = temporary_root / "second-marketplace.json"
            build.write_plugin(REPO_ROOT, first, first_marketplace)
            build.write_plugin(REPO_ROOT, second, second_marketplace)

            self.assertEqual(tree_digest(first), tree_digest(second))
            self.assertEqual(first_marketplace.read_bytes(), second_marketplace.read_bytes())

            first_archive = temporary_root / "first.zip"
            second_archive = temporary_root / "second.zip"
            build.write_archive(REPO_ROOT, first_archive)
            build.write_archive(REPO_ROOT, second_archive)
            self.assertEqual(first_archive.read_bytes(), second_archive.read_bytes())
            with zipfile.ZipFile(first_archive) as archive:
                self.assertEqual(
                    sorted(archive.namelist()),
                    sorted(tree_digest(first)),
                )

    def test_checked_in_generated_files_are_current(self) -> None:
        build = load_build_module()
        errors = build.compare_plugin(
            REPO_ROOT,
            REPO_ROOT / "plugins" / build.PLUGIN_NAME,
            REPO_ROOT / ".agents" / "plugins" / "marketplace.json",
        )
        self.assertEqual(errors, [])

    def test_stale_generated_file_is_rejected(self) -> None:
        build = load_build_module()
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_root = Path(temporary_directory)
            plugin_root = temporary_root / build.PLUGIN_NAME
            marketplace_path = temporary_root / "marketplace.json"
            build.write_plugin(REPO_ROOT, plugin_root, marketplace_path)
            stale_file = plugin_root / "skills" / "stale.txt"
            stale_file.write_text("stale\n", encoding="utf-8")

            errors = build.compare_plugin(REPO_ROOT, plugin_root, marketplace_path)
            self.assertTrue(any("stale generated file" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
