# =============================================================================
# URTC-DEVTOOLS - tests/test_vendored_policy_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Limits and refusals of the two vendored checks that every repository runs (tools/_doc_policy.py and tools/_readme_parity.py): the time limits read
from the environment, the public/private boundary read without Git, the scripts that must not bump or activate, the parity of the translations and the
file tree of a README. Folders are temporary; nothing is written to the repository."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import _doc_policy as policy  # noqa: E402
import _readme_parity as parity  # noqa: E402

GIT = shutil.which("git")
# the words the boundary looks for, written in pieces so that this file is not itself one of the files that hold them
MARKER = "SON" + "NET"
PHRASE = "private development" + " plan"
CODE = "V07" + "-123"


class TemporaryTree(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)

    def put(self, relative, text, binary=False):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if binary else text.encode("utf-8"))
        return path


class SecondsFromEnvironmentTests(unittest.TestCase):
    def read(self, value, default=7.0):
        with mock.patch.dict(os.environ, {"URTC_TEST_SECONDS": value}):
            return policy._seconds_from_environment("URTC_TEST_SECONDS", default)

    def test_a_positive_finite_number_is_taken(self):
        self.assertEqual(self.read("30"), 30.0)
        self.assertEqual(self.read("0.5"), 0.5)
        self.assertEqual(self.read("1e-3"), 0.001)
        self.assertEqual(self.read(" 12 "), 12.0)

    def test_zero_negative_not_a_number_and_infinite_mean_the_default(self):
        for value in ("0", "0.0", "-1", "-0.0", "nan", "NaN", "inf", "Infinity", "-inf", "1e999"):
            with self.subTest(value=value):
                self.assertEqual(self.read(value), 7.0)

    def test_text_that_is_not_a_number_means_the_default(self):
        for value in ("", " ", "abc", "1,5", "5s", "True", "0x10"):
            with self.subTest(value=value):
                self.assertEqual(self.read(value), 7.0)

    def test_a_variable_that_is_not_set_means_the_default(self):
        with mock.patch.dict(os.environ, clear=False):
            os.environ.pop("URTC_TEST_SECONDS", None)
            self.assertEqual(policy._seconds_from_environment("URTC_TEST_SECONDS", 3.5), 3.5)

    def test_the_limits_of_the_module_are_positive_and_finite(self):
        for value in (policy.GIT_TIMEOUT_S, policy.COMMAND_TIMEOUT_S):
            self.assertGreater(value, 0)
            self.assertLess(value, float("inf"))


class BoundaryWithoutGitTests(TemporaryTree):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(policy, "_is_git_work_tree", return_value=False)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_clean_folder_passes(self):
        self.put("a.txt", "nothing to see\n")
        self.assertIsNone(policy.check_public_private_boundary(self.root))

    def test_an_empty_folder_passes(self):
        self.assertIsNone(policy.check_public_private_boundary(self.root))

    def test_a_private_name_anywhere_is_refused(self):
        self.put("docs/deep/er/a.md", f"see {MARKER} for more\n")
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private documentation")

    def test_the_private_name_is_case_sensitive_but_the_phrases_are_not(self):
        self.put("a.txt", f"{MARKER.lower()}\n")
        self.assertIsNone(policy.check_public_private_boundary(self.root))
        self.put("b.txt", PHRASE.upper() + "\n")
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private planning or audit documents")

    def test_an_internal_tracking_code_is_refused(self):
        self.put("a.txt", f"fixed in {CODE}\n")
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not carry internal tracking codes")

    def test_a_code_that_is_one_digit_short_or_has_another_prefix_is_fine(self):
        self.put("a.txt", "V07" + "-12\nXV08" + "-123\nREV" + "-12\n")
        self.assertIsNone(policy.check_public_private_boundary(self.root))

    def test_a_code_at_the_end_of_a_file_without_a_newline_is_found(self):
        self.put("a.txt", "last word " + CODE)
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not carry internal tracking codes")

    def test_the_name_wins_over_the_phrase_and_the_phrase_over_the_code(self):
        self.put("a.txt", f"{CODE}\n")
        self.put("b.txt", f"{PHRASE}\n")
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private planning or audit documents")
        self.put("c.txt", f"{MARKER}\n")
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private documentation")

    def test_a_binary_file_is_not_read(self):
        self.put("a.bin", b"\0" + MARKER.encode(), binary=True)
        self.assertIsNone(policy.check_public_private_boundary(self.root))

    def test_a_nul_byte_after_the_first_block_does_not_hide_the_file(self):
        self.put("a.dat", (b"x" * 8192) + b"\0" + MARKER.encode(), binary=True)
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private documentation")

    def test_the_folders_that_hold_no_versioned_text_are_skipped_at_any_depth(self):
        for folder in ("node_modules", ".git", "dist", "build", "target", "__pycache__", ".venv", "out"):
            self.put(f"{folder}/x.txt", MARKER)
            self.put(f"src/{folder}/y.txt", MARKER)
        self.assertIsNone(policy.check_public_private_boundary(self.root))

    def test_a_file_that_is_named_like_a_skipped_folder_is_still_read(self):
        self.put("dist", MARKER)
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private documentation")

    def test_a_name_that_only_contains_a_skipped_name_is_read(self):
        self.put("distribution/x.txt", MARKER)
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private documentation")

    def test_a_file_that_is_not_valid_utf8_is_read_with_replacement(self):
        self.put("a.txt", b"\xff\xfe " + MARKER.encode() + b" \xff", binary=True)
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private documentation")

    def test_the_text_files_come_back_in_order_and_without_the_binary_ones(self):
        self.put("b.txt", "x")
        self.put("a.txt", "x")
        self.put("c.bin", b"\0", binary=True)
        self.put("sub/d.txt", "x")
        self.assertEqual([path.relative_to(self.root).as_posix() for path in policy._text_files(self.root)], ["a.txt", "b.txt", "sub/d.txt"])


@unittest.skipIf(GIT is None, "git is not installed here")
class BoundaryWithGitTests(TemporaryTree):
    def git(self, *args):
        subprocess.run([GIT, *args], cwd=self.root, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def track(self, relative, text):
        self.put(relative, text)
        self.git("add", "--", relative)

    def test_a_folder_that_is_not_a_work_tree_is_read_file_by_file(self):
        self.assertFalse(policy._is_git_work_tree(self.root))
        self.put("a.txt", MARKER)
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private documentation")

    def test_the_three_rules_hold_in_a_work_tree(self):
        self.git("init", "-q")
        self.assertTrue(policy._is_git_work_tree(self.root))
        self.track("ok.txt", "nothing\n")
        self.assertIsNone(policy.check_public_private_boundary(self.root))
        self.track("code.txt", CODE + "\n")
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not carry internal tracking codes")
        self.track("phrase.txt", PHRASE + "\n")
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private planning or audit documents")
        self.track("name.txt", MARKER + "\n")
        self.assertEqual(policy.check_public_private_boundary(self.root), "public files must not reference private documentation")

    def test_a_file_that_is_not_versioned_is_not_looked_at(self):
        self.git("init", "-q")
        self.track("ok.txt", "nothing\n")
        self.put("loose.txt", MARKER)
        self.assertIsNone(policy.check_public_private_boundary(self.root))

    def test_a_git_that_cannot_answer_is_reported_as_could_not_check(self):
        self.git("init", "-q")
        self.track("ok.txt", "nothing\n")
        failed = subprocess.CompletedProcess(("git",), 2, "", "")
        with mock.patch.object(policy, "_git_grep", return_value=failed):
            self.assertEqual(policy.check_public_private_boundary(self.root), "could not check public/private documentation boundary")

    def test_a_search_that_runs_out_of_time_answers_two(self):
        with mock.patch.object(policy.subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 1)):
            self.assertEqual(policy._git_grep(self.root, ("git", "grep", "x")).returncode, 2)

    def test_a_missing_git_means_no_work_tree(self):
        with mock.patch.object(policy.subprocess, "run", side_effect=OSError("no git")):
            self.assertFalse(policy._is_git_work_tree(self.root))
        with mock.patch.object(policy.subprocess, "run", side_effect=subprocess.TimeoutExpired("git", 1)):
            self.assertFalse(policy._is_git_work_tree(self.root))


class BuildScriptsDoNotBumpTests(TemporaryTree):
    def test_a_clean_folder_passes(self):
        self.put("build.sh", "echo building\npython -m build\n")
        self.assertIsNone(policy.check_build_scripts_do_not_bump(self.root))

    def test_each_form_of_the_call_is_found_with_its_line_number(self):
        calls = ("python bump_version.py", "py bump-version", "python bump_manifest_version.py", "python bump_version_code.py",
                 "python tools/bump.py", "python tools/hydra_project_tool.py bump", 'python "hydra_project_tool" bump', "python hydra_project_tool bump")
        for number, call in enumerate(calls):
            with self.subTest(call=call):
                folder = self.root / f"case{number}"
                folder.mkdir()
                (folder / "build.sh").write_text(f"set -e\n{call}\n", encoding="utf-8")
                self.assertEqual(policy.check_build_scripts_do_not_bump(folder),
                                 "building must never change the version; run bump explicitly (bump_version.py or bump_manifest_version.py): build.sh:2")

    def test_comment_and_print_lines_are_not_calls(self):
        text = "# python bump_version.py\nREM bump_version\n:: bump_version\necho bump_version\nprintf 'bump_version'\nWrite-Host bump_version\n// bump_version\n\n   \n"
        self.put("build.sh", text)
        self.put("scripts/build.ps1", text)
        self.assertIsNone(policy.check_build_scripts_do_not_bump(self.root))

    def test_the_marker_of_a_comment_is_read_without_regard_to_case_and_after_the_indent(self):
        self.put("build.bat", "   REM bump_version\n  ECHO bump_version\n  Write-Output bump_version\n")
        self.assertIsNone(policy.check_build_scripts_do_not_bump(self.root))

    def test_the_scripts_folder_and_every_extension_are_searched(self):
        for name in ("a.sh", "b.bat", "c.cmd", "d.ps1", "scripts/e.sh"):
            self.put(name, "python bump_version.py\n")
        message = policy.check_build_scripts_do_not_bump(self.root)
        for name in ("a.sh:1", "b.bat:1", "c.cmd:1", "d.ps1:1", "e.sh:1"):
            self.assertIn(name, message)

    def test_a_script_of_another_extension_or_a_deeper_folder_is_not_searched(self):
        self.put("build.py", "bump_version\n")
        self.put("tools/build.sh", "bump_version\n")
        self.put("scripts/deeper/build.sh", "bump_version\n")
        self.assertIsNone(policy.check_build_scripts_do_not_bump(self.root))

    def test_no_more_than_five_offenders_are_named(self):
        for index in range(8):
            self.put(f"s{index}.sh", "bump_version\n")
        message = policy.check_build_scripts_do_not_bump(self.root)
        self.assertEqual(message.rsplit(": ", 1)[1].count(","), 4)

    def test_the_scripts_of_package_json_are_checked_except_the_bump_ones(self):
        self.put("package.json", '{"scripts": {"build": "python bump_version.py", "bump": "python bump_version.py", "bumpAll": "bump_version", "test": "vitest"}}')
        self.assertTrue(policy.check_build_scripts_do_not_bump(self.root).endswith("package.json:build"))

    def test_a_package_json_that_cannot_be_read_or_has_no_scripts_is_ignored(self):
        for text in ("not json", "{}", '{"scripts": {}}', ""):
            with self.subTest(text=text):
                self.put("package.json", text)
                self.assertIsNone(policy.check_build_scripts_do_not_bump(self.root))

    def test_a_script_that_is_not_text_is_still_checked_as_text(self):
        self.put("package.json", '{"scripts": {"build": 5, "other": null, "list": ["bump_version"]}}')
        self.assertTrue(policy.check_build_scripts_do_not_bump(self.root).endswith("package.json:list"))

    def test_a_folder_that_does_not_exist_has_nothing_to_check(self):
        self.assertIsNone(policy.check_build_scripts_do_not_bump(self.root / "missing"))


class ScriptsDoNotActivateTests(TemporaryTree):
    def test_a_clean_folder_passes(self):
        self.put("run.sh", ".venv/bin/python app.py\n")
        self.assertIsNone(policy.check_scripts_do_not_activate_venv(self.root))

    def test_each_way_of_activating_is_found(self):
        for number, line in enumerate(("source .venv/bin/activate", "call venv\\Scripts\\activate.bat", ". venv/bin/activate", "& .\\.VENV\\Scripts\\Activate.ps1")):
            with self.subTest(line=line):
                folder = self.root / f"case{number}"
                folder.mkdir()
                (folder / "run.sh").write_text(f"set -e\n{line}\n", encoding="utf-8")
                self.assertTrue(policy.check_scripts_do_not_activate_venv(folder).endswith("run.sh:2"))

    def test_an_activate_without_a_venv_on_the_same_line_is_fine(self):
        self.put("run.sh", "source ~/env/bin/activate\nactivate\n")
        self.assertIsNone(policy.check_scripts_do_not_activate_venv(self.root))

    def test_comments_and_printed_lines_are_not_calls(self):
        self.put("run.sh", "# source .venv/bin/activate\necho source .venv/bin/activate\nREM call venv\\activate\n")
        self.assertIsNone(policy.check_scripts_do_not_activate_venv(self.root))

    def test_the_scripts_folder_is_searched_and_the_list_is_cut_at_five(self):
        for index in range(7):
            self.put(f"scripts/s{index}.sh", "source .venv/bin/activate\n")
        message = policy.check_scripts_do_not_activate_venv(self.root)
        self.assertEqual(message.rsplit(": ", 1)[1].count(","), 4)

    def test_a_folder_that_does_not_exist_has_nothing_to_check(self):
        self.assertIsNone(policy.check_scripts_do_not_activate_venv(self.root / "missing"))


class SectionParityTests(TemporaryTree):
    def readme(self, name, headings=("## 🔧 One", "## 📦 Two"), links=("https://a.example/x",)):
        body = "\n\n".join(f"{heading}\n\ntext" for heading in headings) + "\n\n" + "\n".join(f"[l]({link})" for link in links) + "\n"
        return self.put(name, body)

    def test_the_headings_are_read_in_order_with_or_without_a_number(self):
        path = self.put("README.md", "# Title\n\n## 🔧 One\n\n## 2. 📦 Two\n\n### 🚫 Deeper\n\n##3 not a heading\n\n## 🔗 Three\n")
        self.assertEqual(parity.readme_section_signature(path), ["🔧", "📦", "🔗"])

    def test_a_file_without_headings_has_an_empty_signature(self):
        self.assertEqual(parity.readme_section_signature(self.put("README.md", "just text\n")), [])
        self.assertEqual(parity.readme_section_signature(self.put("E.md", "")), [])

    def test_a_heading_on_the_last_line_without_a_newline_counts(self):
        self.assertEqual(parity.readme_section_signature(self.put("README.md", "## 🔧 One")), ["🔧"])

    def test_only_the_web_links_are_collected(self):
        path = self.put("README.md", "[a](https://x.example/1) [b](http://y.example/2) [c](ftp://z.example) [d](docs/a.md) [e](https://x.example/1)\n")
        self.assertEqual(parity.readme_link_set(path), {"https://x.example/1", "http://y.example/2"})

    def test_a_link_with_a_title_is_not_collected_and_one_without_is(self):
        path = self.put("README.md", "[a](https://x.example/1 \"title\") [b](https://y.example/2)\n")
        self.assertEqual(parity.readme_link_set(path), {"https://y.example/2"})

    def test_a_missing_english_readme_is_the_only_message(self):
        self.assertEqual(parity.check_readme_section_parity(self.root), ["README.md is missing - cannot check section parity"])

    def test_a_missing_portuguese_readme_is_reported_and_the_other_missing_ones_are_not(self):
        self.readme("README.md")
        problems = parity.check_readme_section_parity(self.root)
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("README_por.md is missing"))

    def test_nothing_is_required_when_the_list_is_empty_or_names_a_file_that_is_not_compared(self):
        self.readme("README.md")
        self.assertEqual(parity.check_readme_section_parity(self.root, required=()), [])
        self.assertEqual(parity.check_readme_section_parity(self.root, required=("README_xyz.md",)), [])

    def test_translations_that_match_pass(self):
        for name in parity.DEFAULT_LANGUAGE_FILES:
            self.readme(name)
        self.assertEqual(parity.check_readme_section_parity(self.root), [])

    def test_a_missing_or_extra_section_is_named_with_both_signatures(self):
        self.readme("README.md")
        self.readme("README_por.md", headings=("## 🔧 Um",))
        self.readme("README_spa.md", headings=("## 🔧 Uno", "## 📦 Dos", "## 🧪 Tres"))
        problems = parity.check_readme_section_parity(self.root)
        self.assertEqual(len(problems), 2)
        self.assertIn("README_spa.md section structure does not match README.md", "\n".join(problems))
        self.assertIn("expected ['🔧', '📦'], got ['🔧']", "\n".join(problems))

    def test_the_order_of_the_sections_matters(self):
        self.readme("README.md")
        self.readme("README_por.md", headings=("## 📦 Dois", "## 🔧 Um"))
        self.assertEqual(len(parity.check_readme_section_parity(self.root)), 1)

    def test_a_link_that_is_missing_or_added_is_named(self):
        self.readme("README.md", links=("https://a.example/x", "https://b.example/y"))
        self.readme("README_por.md", links=("https://a.example/x", "https://c.example/z"))
        problems = parity.check_readme_section_parity(self.root)
        self.assertEqual(len(problems), 1)
        self.assertIn("missing ['https://b.example/y'], extra ['https://c.example/z']", problems[0])

    def test_a_translation_that_has_a_different_language_list_is_compared_against_its_first_file(self):
        self.put("A.md", "## 🔧 One\n")
        self.put("B.md", "## 📦 Two\n")
        self.assertEqual(len(parity.check_readme_section_parity(self.root, ("A.md", "B.md"), required=())), 1)


class FileTreeTests(TemporaryTree):
    def tree(self, *rows, fence="```"):
        return "# T\n\n" + fence + "\n" + "\n".join(rows) + "\n" + fence + "\n"

    def names(self, text):
        return parity.readme_tree_names(self.put("README.md", text))

    def test_a_readme_without_a_tree_has_none(self):
        self.assertIsNone(self.names("# T\n\ntext\n"))
        self.assertIsNone(self.names("```\nno rows here\n```\n"))
        self.assertIsNone(self.names(""))

    def test_the_names_of_the_first_level_are_listed(self):
        self.assertEqual(self.names(self.tree("repo/", "├── src/", "│   ├── a.py", "├── tools/ - what", "└── run.sh")), {"src", "tools", "run.sh"})

    def test_several_names_on_one_row(self):
        self.assertEqual(self.names(self.tree("├── a.sh, b.sh", "├── c.sh / d.sh", "└── e.sh + f.sh")), {"a.sh", "b.sh", "c.sh", "d.sh", "e.sh", "f.sh"})

    def test_an_extension_shared_by_two_names_lists_both_files(self):
        self.assertEqual(self.names(self.tree("└── build.sh/.bat")), {"build.sh", "build.bat"})

    def test_a_pattern_is_kept_as_a_pattern(self):
        self.assertEqual(self.names(self.tree("└── sdkconfig.*")), {"sdkconfig.*"})

    def test_the_block_with_most_rows_is_the_tree(self):
        text = self.tree("├── only.txt") + "\n" + self.tree("├── a", "├── b", "└── c")
        self.assertEqual(self.names(text), {"a", "b", "c"})

    def test_a_block_with_a_language_tag_counts_and_one_with_crlf_too(self):
        self.assertEqual(self.names(self.tree("├── a", "└── b", fence="```text")), {"a", "b"})
        self.assertEqual(self.names("```\r\n├── a\r\n└── b\r\n```\r\n"), {"a", "b"})

    def test_a_file_that_git_versions_and_the_tree_leaves_out_is_named(self):
        self.put("README.md", self.tree("├── src/", "└── tools/"))
        self.assertEqual(parity.check_readme_tree(self.root, ("README.md",), tracked=["README.md", "src", "tools", "extra.py", "other"]),
                         ["README.md file tree does not list: extra.py, other"])

    def test_the_files_every_repository_has_are_not_asked_for(self):
        self.put("README.md", self.tree("└── src/"))
        exempt = ["README.md", "README_por.md", "LICENSE", "LICENSE.md", "CHANGELOG.md", ".gitignore", ".github", "build.sh", "run.bat", "test.sh", "dev.py",
                  "bump_version.py", "pyproject.toml", "package.json", "package-lock.json", "Dockerfile.dev", "requirements-dev.txt", "images", "urtc.project.json"]
        self.assertEqual(parity.check_readme_tree(self.root, ("README.md",), tracked=["src", *exempt]), [])

    def test_a_name_that_only_starts_like_an_exempt_one_is_asked_for(self):
        self.put("README.md", self.tree("└── src/"))
        problems = parity.check_readme_tree(self.root, ("README.md",), tracked=["src", "LICENSES", "READMEfoo.md", "test.py", "xbuild", "imagesx"])
        self.assertEqual(problems, ["README.md file tree does not list: LICENSES, READMEfoo.md, test.py, xbuild, imagesx"])

    def test_a_pattern_in_the_tree_covers_the_names_it_matches(self):
        self.put("README.md", self.tree("└── sdkconfig.*"))
        self.assertEqual(parity.check_readme_tree(self.root, ("README.md",), tracked=["sdkconfig.defaults", "sdkconfig"]), ["README.md file tree does not list: sdkconfig"])

    def test_no_entries_and_no_tracked_list_mean_nothing_to_report(self):
        self.put("README.md", self.tree("└── src/"))
        self.assertEqual(parity.check_readme_tree(self.root, ("README.md",), tracked=[]), [])
        self.assertEqual(parity.check_readme_tree(self.root, ("README.md",), tracked=()), [])

    def test_a_readme_without_a_tree_and_a_file_that_is_missing_are_skipped(self):
        self.put("README.md", "no tree\n")
        self.assertEqual(parity.check_readme_tree(self.root, ("README.md", "README_xx.md"), tracked=["anything"]), [])

    def test_the_message_is_given_per_translation(self):
        self.put("README.md", self.tree("└── a"))
        self.put("README_por.md", self.tree("└── a", "└── b"))
        problems = parity.check_readme_tree(self.root, ("README.md", "README_por.md"), tracked=["a", "b"])
        self.assertEqual(problems, ["README.md file tree does not list: b"])

    def test_the_first_level_is_unknown_outside_git(self):
        if GIT is None:
            self.skipTest("git is not installed here")
        self.assertIsNone(parity.tracked_first_level(self.root))
        self.put("README.md", self.tree("└── a"))
        self.assertEqual(parity.check_readme_tree(self.root, ("README.md",)), [])

    def test_the_first_level_of_a_work_tree_is_sorted_and_without_repeats(self):
        if GIT is None:
            self.skipTest("git is not installed here")
        subprocess.run([GIT, "init", "-q"], cwd=self.root, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for relative in ("z.txt", "b/one.txt", "b/two.txt", "a/x/y.txt"):
            self.put(relative, "x")
        subprocess.run([GIT, "add", "--", "z.txt", "b/one.txt", "b/two.txt", "a/x/y.txt"], cwd=self.root, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertEqual(parity.tracked_first_level(self.root), ["a", "b", "z.txt"])

    def test_a_work_tree_without_files_is_unknown(self):
        if GIT is None:
            self.skipTest("git is not installed here")
        subprocess.run([GIT, "init", "-q"], cwd=self.root, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertIsNone(parity.tracked_first_level(self.root))

    def test_a_missing_git_is_unknown(self):
        with mock.patch.object(parity.subprocess, "run", side_effect=OSError("no git")):
            self.assertIsNone(parity.tracked_first_level(self.root))


if __name__ == "__main__":
    unittest.main()
