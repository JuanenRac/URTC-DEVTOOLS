#!/usr/bin/env python3
# =============================================================================
# URTC-DEVTOOLS - tools/workflow_templates.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Compare the workflows that the repositories of the family keep as copies of one template.

A central bot writes the workflow templates into every repository, so nothing else notices when one copy
drifts from the others. This tool reads the repositories that sit side by side and reports two things:

* ``security``: every ``uses:`` of a third-party action is pinned to a full commit hash, every workflow has a
  top-level ``permissions:`` block and none of them runs on ``pull_request_target``;
* ``drift``: the workflows with the same file name are compared after the parts that legitimately differ
  between repositories are removed (comments, schedules, the language list of the code scan, the names of the
  repository); the copies are grouped by their text and every group beyond the first is reported, and so is every
  action that is pinned to more than one commit hash across the family.

    python tools/workflow_templates.py check [--workspace DIR]    # exit 1 on a security finding
    python tools/workflow_templates.py report [--workspace DIR]   # the drift as a table, always exit 0
    python tools/workflow_templates.py check --strict             # exit 1 on a drift too

Nothing is written. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "urtc.project.json"
USES = re.compile(r"^\s*-?\s*uses:\s*(\S+)")
SHA = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
DOCKER_DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")
WRITE_ALL = re.compile(r"^\s*permissions\s*:\s*[\"']?write-all[\"']?\s*$")
# `pull_request_target` as a key or a list item of the trigger, or anywhere on the `on:` line itself ("on: [push, pull_request_target]")
TRIGGER_KEY = re.compile(r"^\s*(-\s*)?[\"']?pull_request_target[\"']?\s*:?\s*$")
ON_LINE = re.compile(r"^\s*[\"']?on[\"']?\s*:")
CRON = re.compile(r"^\s*-\s*cron:")
LANGUAGE = re.compile(r'^\s*-\s*"?(javascript-typescript|python|c-cpp|actions|java-kotlin)"?\s*$')


def repositories(workspace: Path) -> list[Path]:
    return sorted(p for p in workspace.iterdir() if (p / MANIFEST).is_file() and (p / ".github" / "workflows").is_dir())


def workflows(repo: Path) -> dict[str, str]:
    folder = repo / ".github" / "workflows"
    # GitHub runs both spellings of the extension
    files = sorted([*folder.glob("*.yml"), *folder.glob("*.yaml")])
    return {p.name: p.read_text(encoding="utf-8").replace("\r\n", "\n") for p in files}


def own_actions(repo: Path) -> dict[str, str]:
    """The composite actions of a repository: what they use runs in its CI like a step of a workflow."""
    folder = repo / ".github" / "actions"
    files = sorted([*folder.glob("*/action.yml"), *folder.glob("*/action.yaml")])
    return {f"actions/{p.parent.name}/{p.name}": p.read_text(encoding="utf-8").replace("\r\n", "\n") for p in files}


def security_findings(name: str, text: str) -> list[str]:
    found = []
    action = name.startswith("actions/")    # an action has no permissions of its own
    block = re.search(r"(?m)^permissions:[ \t]*\n((?:[ \t]+.*\n?)+)", text)
    if block and re.search(r"(?m)^[ \t]+[\w-]+:[ \t]*write\b", block.group(1)):
        found.append(f"{name}: gives a write permission to the whole workflow")
    for number, line in enumerate(text.splitlines(), 1):
        match = USES.match(line)
        if not match:
            continue
        target = match.group(1)
        if target.startswith("./"):
            continue
        if target.startswith("docker://"):
            if not DOCKER_DIGEST.search(target):
                found.append(f"{name}:{number}: {target} is not pinned to an image digest")
            continue
        if not SHA.match(target):
            found.append(f"{name}:{number}: {target} is not pinned to a commit hash")
    if not action and not re.search(r"(?m)^permissions:", text):
        found.append(f"{name}: no top-level permissions block")
    for number, line in enumerate(text.splitlines(), 1):
        code = line.split("#", 1)[0]
        if WRITE_ALL.match(code):
            found.append(f"{name}:{number}: grants write-all permissions")
        if TRIGGER_KEY.match(code) or (ON_LINE.match(code) and re.search(r"\bpull_request_target\b", code)):
            found.append(f"{name}: runs on pull_request_target")
            break
    return found


def normalized(text: str, repo_name: str) -> str:
    kept = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#") or CRON.match(line) or LANGUAGE.match(line):
            continue
        kept.append(line.replace(repo_name, "<repo>").rstrip())
    return "\n".join(kept)


def drift(all_workflows: dict[str, dict[str, str]]) -> list[str]:
    """The lines of the report: one per file name whose copies differ, one per action pinned to several hashes."""
    lines = []
    by_file: dict[str, dict[str, list[str]]] = {}
    for repo, files in all_workflows.items():
        for name, text in files.items():
            digest = hashlib.sha256(normalized(text, repo).encode()).hexdigest()[:10]
            by_file.setdefault(name, {}).setdefault(digest, []).append(repo)
    for name, groups in sorted(by_file.items()):
        if len(groups) > 1 and sum(len(r) for r in groups.values()) > 1:
            shown = "; ".join(f"{digest}: {', '.join(repos)}" for digest, repos in sorted(groups.items()))
            lines.append(f"{name}: {len(groups)} different texts ({shown})")
    pins: dict[str, dict[str, set[str]]] = {}
    for repo, files in all_workflows.items():
        for text in files.values():
            for line in text.splitlines():
                match = USES.match(line)
                if match and "@" in match.group(1) and not match.group(1).startswith("./"):
                    action, _, ref = match.group(1).partition("@")
                    pins.setdefault(action, {}).setdefault(ref, set()).add(repo)
    for action, refs in sorted(pins.items()):
        if len(refs) > 1:
            lines.append(f"{action}: pinned to {len(refs)} hashes ({', '.join(sorted(r[:10] for r in refs))})")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("check", "report"))
    parser.add_argument("--workspace", type=Path, default=ROOT.parent)
    parser.add_argument("--strict", action="store_true", help="a drift fails the check too")
    args = parser.parse_args(argv)
    repos = repositories(args.workspace)
    if not repos:
        print("WORKFLOW_TEMPLATES=SKIP no repository with workflows next to this one")
        return 0
    everything = {repo.name: workflows(repo) for repo in repos}
    repos_by_name = {repo.name: repo for repo in repos}
    findings = [f"{repo}/{item}" for repo, files in everything.items() for name, text in {**files, **own_actions(repos_by_name[repo])}.items()
                for item in security_findings(name, text)]
    differences = drift(everything)
    for line in findings:
        print("SECURITY", line)
    for line in differences:
        print("DRIFT", line)
    failed = bool(findings) or (args.strict and bool(differences))
    if args.command == "report":
        failed = False
    print(f"WORKFLOW_TEMPLATES={'FAIL' if failed else 'PASS'} repositories={len(repos)} security={len(findings)} drift={len(differences)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
