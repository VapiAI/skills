"""Release policy and end-to-end checks against an isolated repository."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from plugin_versions import ROOT, next_version


class ReleasePolicyTests(unittest.TestCase):
    manifest = Path("plugin.json")
    skill = Path("skills/example/SKILL.md")
    base = {
        manifest: (b'{"name":"vapi","version":"1.3.9"}', 0o644),
        skill: (b"old", 0o644),
    }

    def bump(self, after, level="auto"):
        return next_version(self.base, after, self.manifest, level)

    def test_version_only_is_not_a_release_even_with_label(self):
        after = {**self.base, self.manifest: (b'{"name":"vapi","version":"2.0.0"}', 0o644)}
        self.assertEqual(self.bump(after, "major"), "1.3.9")

    def test_existing_skill_and_manifest_changes(self):
        after = {**self.base, self.skill: (b"updated", 0o644)}
        self.assertEqual(self.bump(after), "1.3.10")
        self.assertEqual(self.bump(after, "minor"), "1.4.0")
        self.assertEqual(self.bump(after, "major"), "2.0.0")
        manifest = b'{"name":"vapi","version":"1.3.9","description":"updated"}'
        self.assertEqual(self.bump({**self.base, self.manifest: (manifest, 0o644)}), "1.3.10")

    def test_added_skill_is_minor_and_rename_requires_major(self):
        after = {**self.base, Path("skills/new/SKILL.md"): (b"new", 0o644)}
        self.assertEqual(self.bump(after), "1.4.0")
        del after[self.skill]
        for level in ("auto", "minor"):
            with self.assertRaisesRegex(ValueError, "release:major"):
                self.bump(after, level)
        self.assertEqual(self.bump(after, "major"), "2.0.0")


class PluginReleaseTests(unittest.TestCase):
    def test_independent_releases_regeneration_and_revert(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = ["scripts", "plugins", "claude-plugin", "codex-plugin",
                       ".claude-plugin", ".agents/plugins"]
            sources.extend(p.parent.name for p in ROOT.glob("*/SKILL.md"))
            for path in sources:
                shutil.copytree(ROOT / path, root / path,
                                ignore=shutil.ignore_patterns("__pycache__", ".env*"))

            def run(*args, check=True):
                return subprocess.run(args, cwd=root, capture_output=True, text=True, check=check)

            run("git", "init", "-q")
            run("git", "add", ".")
            run("git", "-c", "user.name=test", "-c", "user.email=test@example.org",
                "commit", "-qm", "base")
            command = (sys.executable, "scripts/plugin_versions.py", "--base", "HEAD")
            claude = root / "plugins/claude/vapi/.claude-plugin/plugin.json"
            codex = root / "plugins/vapi-voice-ai-connected/plugin.json"

            def version(path):
                return json.loads(path.read_text())["version"]

            def patch(value):
                prefix, last = value.rsplit(".", 1)
                return f"{prefix}.{int(last) + 1}"

            original = version(claude), version(codex)
            campaign = root / "create-campaign/SKILL.md"
            campaign.write_text(campaign.read_text() + "\nCampaign update.\n")
            self.assertNotEqual(run(*command, check=False).returncode, 0)
            run(*command, "--write")
            self.assertEqual((version(claude), version(codex)), (original[0], patch(original[1])))

            phone = root / "create-phone-number/SKILL.md"
            phone.write_text(phone.read_text() + "\nShared update.\n")
            run(*command, "--write")
            run(*command, "--write", "--archive-dir", "dist")
            run(*command)
            self.assertEqual((version(claude), version(codex)), tuple(map(patch, original)))
            notes = json.loads(codex.read_text())["extensions"]["com.openai"]["publication"]["release_notes"]
            self.assertIn(version(codex), notes)
            self.assertNotIn(original[1], notes)
            marketplace = json.loads((root / ".claude-plugin/marketplace.json").read_text())
            self.assertEqual(marketplace["plugins"][0]["version"], version(claude))
            for name, path in (("claude", claude), ("codex", codex)):
                with zipfile.ZipFile(root / f"dist/vapi-{name}-{version(path)}.zip") as archive:
                    self.assertIn(b"Shared update.", archive.read("skills/create-phone-number/SKILL.md"))

            run("git", "restore", str(campaign), str(phone))
            run(*command, "--write")
            run("git", "diff", "--exit-code")
