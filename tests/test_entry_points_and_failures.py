# =============================================================================
# URTC-DEVTOOLS - tests/test_entry_points_and_failures.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The command lines of the tools and the cases where they must say no: a copy that differs, a wrong usage, a set that does not match itself, a repository that carries
the shared file edited, and the entry point that runs when a tool is started as a script."""
from __future__ import annotations

import contextlib
import io
import runpy
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import devtools_set  # noqa: E402
import fleet_simulation  # noqa: E402
import tooling_registry  # noqa: E402


def run(main, *arguments):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(arguments))
    return code, out.getvalue(), err.getvalue()


def run_as_script(name: str, *arguments: str):
    """Run a file of tools/ as ``python tools/<name> ...`` (its ``__main__`` branch) and return the exit code."""
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(sys, "argv", [name, *arguments]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            runpy.run_path(str(ROOT / "tools" / name), run_name="__main__")
        except SystemExit as stop:
            return stop.code or 0
    return 0


class DevtoolsSetCommandLine(unittest.TestCase):
    def folder(self) -> Path:
        path = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(path, ignore_errors=True))
        return path

    def test_verify_names_every_copy_that_differs_and_exits_with_one(self):
        repo = self.folder() / "URTC-SOMETHING"
        (repo / "tools").mkdir(parents=True)
        (repo / "tools" / "build_test.py").write_text("# edited by hand\n", encoding="utf-8")
        (repo / "tools" / "pretty_run.py").write_bytes(b"\xff\xfe not utf-8 at all")
        code, out, err = run(devtools_set.main, "verify", "--repo", str(repo))
        self.assertEqual(code, 1)
        self.assertIn("tools/build_test.py: differs from the canonical file", err)
        self.assertIn("tools/pretty_run.py: differs from the canonical file", err)
        self.assertIn("DEVTOOLS_VERIFY=FAIL 2 file(s)", err)
        self.assertEqual(out, "")

    def test_verify_passes_for_a_repository_that_carries_nothing_of_the_set(self):
        code, out, _ = run(devtools_set.main, "verify", "--repo", str(self.folder()))
        self.assertEqual(code, 0)
        self.assertIn("DEVTOOLS_VERIFY=PASS", out)

    def test_verify_refuses_a_wrong_usage(self):
        for arguments in (("verify",), ("verify", "--repo"), ("verify", "--path", "x"), ("verify", "--repo", "a", "b")):
            code, _, err = run(devtools_set.main, *arguments)
            self.assertEqual(code, 2, arguments)
            self.assertIn("usage: devtools_set.py verify --repo PATH", err)

    def test_list_prints_the_version_and_one_digest_per_file(self):
        code, out, _ = run(devtools_set.main, "list")
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertTrue(lines[0].startswith("URTC-DEVTOOLS set version "))
        self.assertEqual(len(lines) - 1, len(devtools_set.shared_files()))
        self.assertEqual(run(devtools_set.main)[1], out)        # without a command it lists

    def test_check_fails_with_the_problems_and_passes_without_them(self):
        with mock.patch.object(devtools_set, "check_own_copies", return_value=["a: differs", "b: missing"]):
            code, _, err = run(devtools_set.main, "check")
        self.assertEqual(code, 1)
        self.assertIn("DEVTOOLS_SET=FAIL 2 file(s)", err)
        self.assertIn("  b: missing", err)
        with mock.patch.object(devtools_set, "check_own_copies", return_value=[]):
            code, out, _ = run(devtools_set.main, "check")
        self.assertEqual(code, 0)
        self.assertIn("DEVTOOLS_SET=PASS", out)

    def test_help_exits_with_zero_and_an_unknown_command_with_two(self):
        self.assertEqual(run(devtools_set.main, "--help")[0], 0)
        self.assertEqual(run(devtools_set.main, "help")[0], 0)
        self.assertEqual(run(devtools_set.main, "frobnicate")[0], 2)

    def test_started_as_a_script_it_returns_the_exit_code_of_main(self):
        self.assertEqual(run_as_script("devtools_set.py", "list"), 0)
        self.assertEqual(run_as_script("devtools_set.py", "frobnicate"), 2)


class FleetSimulationCommandLine(unittest.TestCase):
    def test_a_fault_that_the_report_does_not_name_fails_the_json_run(self):
        report = {"set_version": "1", "repositories": {}, "faults_injected": [{"id": "hand_edit", "repository": "URTC-X", "found": False}]}
        with mock.patch.object(fleet_simulation, "demonstration", return_value=[]), mock.patch.object(fleet_simulation, "structured_report", return_value=report):
            code, out, err = run(fleet_simulation.main, "--json")
        self.assertEqual(code, 1)
        self.assertIn('"found": false', out)
        self.assertIn("the fault hand_edit in URTC-X is not named by the report", err)
        self.assertIn("FLEET_SIMULATION=FAIL", err)

    def test_a_clean_run_prints_pass_on_stdout_without_json(self):
        with mock.patch.object(fleet_simulation, "demonstration", return_value=[]):
            code, out, _ = run(fleet_simulation.main)
        self.assertEqual((code, out.strip()), (0, "FLEET_SIMULATION=PASS"))

    def test_a_problem_of_the_demonstration_is_printed_and_fails(self):
        with mock.patch.object(fleet_simulation, "demonstration", return_value=["the family did not heal"]):
            code, out, _ = run(fleet_simulation.main)
        self.assertEqual(code, 1)
        self.assertIn("the family did not heal", out)

    def test_a_fleet_adopted_from_a_folder_writes_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            fleet_simulation.VirtualFleet(Path(folder), build=False)
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_started_as_a_script_it_runs_the_night_and_passes(self):
        self.assertEqual(run_as_script("fleet_simulation.py"), 0)


class RegistryAndTemplatesEntryPoints(unittest.TestCase):
    def test_the_carriers_of_the_urtc_family_are_compared_with_what_the_set_renders(self):
        relative = "tools/status_lights.py"
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(folder, ignore_errors=True))
        source = devtools_set.render_for("URTC-DEVTOOLS", relative, ROOT / "files")
        entry = {"path": relative, "kind": "identical", "in_set": True, "same_in": ["URTC"], "reason": "x",
                 "sources": {"URTC": {"repo": "URTC-DEVTOOLS", "path": relative}}, "urtc_sha256": ""}
        for name, text in (("URTC-DEVTOOLS", source),
                           ("URTC-GOOD", devtools_set.render_for("URTC-GOOD", relative, ROOT / "files")),
                           ("URTC-EDITED", "# edited by hand\n"),
                           ("URTC-NOFILE", None)):
            (folder / name).mkdir()
            (folder / name / "urtc.project.json").write_text("{}", encoding="utf-8")
            if text is not None:
                (folder / name / "tools").mkdir()
                (folder / name / relative).write_text(text, encoding="utf-8")
        self.assertEqual(tooling_registry.carriers(folder, entry, "URTC"), (2, 1, 1))

    def test_started_as_a_script_the_registry_and_the_templates_return_their_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(run_as_script("workflow_templates.py", "check", "--workspace", folder), 0)
            self.assertEqual(run_as_script("tooling_registry.py", "--help"), 0)


if __name__ == "__main__":
    unittest.main()
