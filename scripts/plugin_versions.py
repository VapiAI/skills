"""Derive each plugin's release from the PR base, never from a previous bot bump."""

from __future__ import annotations

import argparse
import io
import json
import re
import runpy
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKETPLACE = ROOT / ".claude-plugin/marketplace.json"
PACKAGES = {
    "claude": ("plugins/claude/vapi", ".claude-plugin/plugin.json"),
    "codex": ("plugins/vapi-voice-ai-connected", "plugin.json"),
}
Files = dict[Path, tuple[bytes, int]]


def base_files(base: str, directory: str) -> Files:
    # Read the committed package as data. Never execute code from the base ref.
    data = subprocess.check_output(
        ["git", "archive", "--format=tar", f"{base}:{directory}"], cwd=ROOT
    )
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        return {
            Path(entry.name): (archive.extractfile(entry).read(), entry.mode & 0o755)
            for entry in archive if entry.isfile()
        }


def skills(files: Files) -> set[str]:
    return {p.parent.name for p in files if p.match("skills/*/SKILL.md")}


def next_version(before: Files, after: Files, manifest: Path, level: str) -> str:
    old = json.loads(before[manifest][0])
    new = json.loads(after[manifest][0])
    version = old.pop("version")
    new.pop("version")
    # Release notes describe a version. They must not keep a reverted bump alive.
    for metadata in (old, new):
        publication = metadata.get("extensions", {}).get("com.openai", {}).get("publication", {})
        publication.pop("release_notes", None)
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        raise ValueError(f"Invalid base plugin version: {version}")
    same_manifest = old == new and before[manifest][1] == after[manifest][1]
    if same_manifest and before.keys() == after.keys() and all(
        before[p] == after[p] for p in before if p != manifest
    ):
        return version

    major, minor, patch = map(int, version.split("."))
    if level == "major":
        return f"{major + 1}.0.0"
    removed = skills(before) - skills(after)
    if removed or old["name"] != new["name"]:
        raise ValueError(
            f"Removed skills {sorted(removed)} or changed plugin identity. "
            "Restore the original contract or approve with release:major."
        )
    if level == "minor" or skills(after) - skills(before):
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def update_marketplace(version: str, write: bool) -> None:
    data = json.loads(MARKETPLACE.read_text())
    (entry,) = (item for item in data["plugins"] if item["name"] == "vapi")
    if entry["version"] != version:
        if not write:
            raise ValueError(f"Claude marketplace entry must be {version}")
        entry["version"] = version
        MARKETPLACE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--level", choices=["auto", "minor", "major"], default="auto")
    parser.add_argument("--write", action="store_true", help="Update sources and regenerate")
    parser.add_argument("--archive-dir", type=Path)
    args = parser.parse_args()
    versions = {}
    for name, (directory, manifest) in PACKAGES.items():
        script = ROOT / "scripts" / f"build-{name}-plugin.py"
        build = runpy.run_path(str(script))
        inputs = (ROOT,) if name == "codex" else ()
        files = build["expected_plugin_files"](*inputs)
        version = next_version(base_files(args.base, directory), files, Path(manifest), args.level)
        versions[name] = (script, build["PLUGIN_VERSION"], version, inputs)
        print(f"{name}: {version}", flush=True)

    for name, (script, current, version, inputs) in versions.items():
        if current != version:
            if not args.write:
                raise ValueError(f"{name} must be {version}. Run with --write to regenerate.")
            text = script.read_text()
            assignment = f'PLUGIN_VERSION = "{current}"'
            if text.count(assignment) != 1:
                raise ValueError(f"Cannot locate unique version assignment in {script}")
            script.write_text(text.replace(assignment, f'PLUGIN_VERSION = "{version}"'))
        if name == "claude":
            update_marketplace(version, args.write)
        command = [sys.executable, str(script)]
        if args.write:
            subprocess.run(command, check=True)
        subprocess.run([*command, "--check"], check=True)
        if args.archive_dir:
            archive = args.archive_dir / f"vapi-{name}-{version}.zip"
            runpy.run_path(str(script))["write_archive"](*inputs, archive)


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
