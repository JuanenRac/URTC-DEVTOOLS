# =============================================================================
# URTC-DEVTOOLS - tests/test_version_bump.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The version odometer of the repository (bump_version.py) and the shared manifest utility (bump_manifest_version.py): exact limits of every carry,
the translation of a version into each native file, the reading and writing of a version in a file, and the end-to-end bump. Folders are temporary;
nothing is written to the repository."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bump_manifest_version as shared  # noqa: E402
import bump_version as local  # noqa: E402

PATTERN = r'^version = "(\d+)\.(\d+)\.(\d+)"$'


def data(path):
    """The bytes of a file the tool wrote in text mode, with the line ends of this system taken back to a line feed."""
    return path.read_bytes().replace(b"\r\n", b"\n")


def run_main(module, *arguments):
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(sys, "argv", ["tool", *arguments]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main()
    return code, out.getvalue(), err.getvalue()


class LocalOdometerTests(unittest.TestCase):
    def test_the_patch_rolls_over_at_exactly_ten(self):
        self.assertEqual(local.bump(0, 0, 8), (0, 0, 9))
        self.assertEqual(local.bump(0, 0, 9), (0, 1, 0))
        self.assertEqual(local.bump(0, 9, 9), (0, 10, 0))
        self.assertEqual(local.bump(3, 4, 5), (3, 4, 6))

    def test_the_major_is_never_touched_and_the_minor_has_no_ceiling(self):
        self.assertEqual(local.bump(1, 99, 9), (1, 100, 0))

    def test_a_patch_already_past_nine_still_carries(self):
        self.assertEqual(local.bump(0, 0, 10), (0, 1, 0))

    def test_the_version_line_must_be_the_whole_line(self):
        for text in ('version = "0.1.2" # note\n', '  version = "0.1.2"\n', 'version = "0.1"\n', 'version = "0.1.2.3"\n', 'version = 0.1.2\n'):
            with self.subTest(text=text):
                self.assertIsNone(local.PYPROJECT_VERSION_RE.search(text))
        self.assertIsNotNone(local.PYPROJECT_VERSION_RE.search('[project]\nversion   =   "0.1.2"   \n'))
        self.assertIsNotNone(local.PYPROJECT_VERSION_RE.search('version = "0.1.2"'))


class LocalMainTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.pyproject = self.root / "pyproject.toml"
        self.init = self.root / "src" / "urtc_common" / "__init__.py"
        for name, value in (("PYPROJECT_FILE", self.pyproject), ("INIT_FILE", self.init)):
            patcher = mock.patch.object(local, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def test_a_missing_pyproject_is_an_error(self):
        code, out, err = self._main()
        self.assertEqual(code, 1)
        self.assertIn("does not exist", err)
        self.assertEqual(out, "")

    def _main(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = local.main()
        return code, out.getvalue(), err.getvalue()

    def test_a_file_without_a_version_line_is_an_error_and_is_left_as_it_was(self):
        self.write(self.pyproject, '[project]\nname = "x"\n')
        code, _out, err = self._main()
        self.assertEqual(code, 1)
        self.assertIn("no version", err)
        self.assertEqual(data(self.pyproject), b'[project]\nname = "x"\n')

    def test_a_four_part_version_is_not_taken_by_this_script(self):
        self.write(self.pyproject, 'version = "0.8.0.0"\n')
        code, _out, _err = self._main()
        self.assertEqual(code, 1)
        self.assertEqual(data(self.pyproject), b'version = "0.8.0.0"\n')

    def test_a_file_without_a_final_newline_gets_none_added(self):
        self.write(self.pyproject, 'version = "0.1.2"')
        self.assertEqual(self._main()[0], 0)
        self.assertEqual(data(self.pyproject), b'version = "0.1.3"')

    def test_the_package_version_is_mirrored(self):
        self.write(self.pyproject, 'version = "0.1.9"\n')
        self.write(self.init, '"""Doc."""\n__version__ = "0.1.9"\nVALUE = 1\n')
        self.assertEqual(self._main()[0], 0)
        self.assertEqual(data(self.init), b'"""Doc."""\n__version__ = "0.2.0"\nVALUE = 1\n')

    def test_a_package_without_a_version_line_is_left_alone(self):
        self.write(self.pyproject, 'version = "0.1.2"\n')
        self.write(self.init, "VALUE = 1\n")
        self.assertEqual(self._main()[0], 0)
        self.assertEqual(data(self.init), b"VALUE = 1\n")

    def test_a_missing_package_file_is_not_created(self):
        self.write(self.pyproject, 'version = "0.1.2"\n')
        self.assertEqual(self._main()[0], 0)
        self.assertFalse(self.init.exists())


class NextVersionTests(unittest.TestCase):
    def test_the_odometer_over_every_limit(self):
        table = {
            "0.0.0": "0.0.1",
            "0.0.9": "0.1.0",
            "0.7.8": "0.7.9",
            "0.7.9": "0.8.0.0",
            "0.8.0.0": "0.8.0.1",
            "0.8.0.8": "0.8.0.9",
            "0.8.0.9": "0.8.1.0",
            "0.8.9.9": "0.9.0.0",
            "0.9.9.9": "1.0.0.0",
            "0.9.9": "1.0.0.0",
            "1.0.0": "1.0.1.0",
            "9.9.9.9": "10.0.0.0",
        }
        for value, expected in table.items():
            with self.subTest(value=value):
                self.assertEqual(shared.next_version(value), expected)

    def test_a_value_that_is_not_a_version_is_refused(self):
        for value in ("", "1", "1.2", "a.b.c", "1.2.3.4.5", "1..3", "1.2.x"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    shared.next_version(value)

    def test_the_successor_is_always_greater(self):
        value = "0.0.0"
        seen = [value]
        for _ in range(300):
            value = shared.next_version(value)
            seen.append(value)
        keys = [tuple(int(part) for part in item.split(".")) + (0,) * (4 - len(item.split("."))) for item in seen]
        self.assertEqual(keys, sorted(set(keys)))
        self.assertEqual(seen[80], "0.8.0.0")


class TranslationTests(unittest.TestCase):
    def test_the_native_style_follows_the_file_name_only(self):
        self.assertEqual(shared.native_style(Path("a/Cargo.toml")), "cargo")
        self.assertEqual(shared.native_style(Path("pubspec.yaml")), "pubspec")
        self.assertEqual(shared.native_style(Path("web/package.json")), "npm")
        self.assertEqual(shared.native_style(Path("package-lock.json")), "plain")
        self.assertEqual(shared.native_style(Path("cargo.toml")), "plain")
        self.assertEqual(shared.native_style(Path("pyproject.toml")), "plain")

    def test_four_components_in_each_native_file(self):
        self.assertEqual(shared.to_native("1.2.3.4", "plain"), "1.2.3.4")
        self.assertEqual(shared.to_native("1.2.3.4", "cargo"), "1.2.3+4")
        self.assertEqual(shared.to_native("1.2.3.4", "pubspec"), "1.2.3")
        self.assertEqual(shared.to_native("1.2.3.4", "npm"), "1.2.3")

    def test_three_components_are_never_changed_whatever_the_style(self):
        for style in ("plain", "cargo", "pubspec", "npm", "unknown"):
            with self.subTest(style=style):
                self.assertEqual(shared.to_native("1.2.3", style), "1.2.3")

    def test_an_unknown_style_is_refused_only_when_it_has_to_translate(self):
        with self.assertRaises(ValueError):
            shared.to_native("1.2.3.4", "unknown")

    def test_the_comparison_of_the_native_version_with_the_declared_one(self):
        self.assertTrue(shared.same_version("1.2.3.4", "1.2.3.4", "plain"))
        self.assertFalse(shared.same_version("1.2.3", "1.2.3.4", "plain"))
        self.assertTrue(shared.same_version("1.2.3.4", "1.2.3.4", "cargo"))
        self.assertFalse(shared.same_version("1.2.3.5", "1.2.3.4", "cargo"))
        self.assertTrue(shared.same_version("1.2.3", "1.2.3.4", "npm"))
        self.assertTrue(shared.same_version("1.2.3.4", "1.2.3.4", "npm"))
        self.assertFalse(shared.same_version("1.2.4", "1.2.3.4", "npm"))
        self.assertTrue(shared.same_version("1.2.3", "1.2.3.7", "pubspec"))
        self.assertFalse(shared.same_version("1.2.4", "1.2.3.7", "pubspec"))

    def test_the_separator_of_the_fourth_component(self):
        self.assertEqual(shared.style_separator("cargo"), r"\+")
        for style in ("plain", "npm", "pubspec"):
            self.assertEqual(shared.style_separator(style), r"\.")


class PatternTests(unittest.TestCase):
    def test_a_fourth_group_is_added_behind_the_third(self):
        widened = shared.with_optional_fourth_group(PATTERN)
        self.assertIn("(?:\\.(\\d+))?", widened)
        import re

        match = re.search(widened, 'version = "1.2.3.4"', re.MULTILINE)
        self.assertEqual(match.groups(), ("1", "2", "3", "4"))
        match = re.search(widened, 'version = "1.2.3"', re.MULTILINE)
        self.assertEqual(match.groups(), ("1", "2", "3", None))

    def test_a_pattern_that_has_it_already_or_has_no_three_groups_is_returned_as_it_is(self):
        already = shared.with_optional_fourth_group(PATTERN)
        self.assertEqual(shared.with_optional_fourth_group(already), already)
        for pattern in (r"version = (\d+)", r"no groups", r"(\d+)\.(\d+)", ""):
            with self.subTest(pattern=pattern):
                self.assertEqual(shared.with_optional_fourth_group(pattern), pattern)

    def test_the_cargo_pattern_uses_a_plus_sign(self):
        widened = shared.widen_pattern(r'^version = "(\d+)\.(\d+)\.(\d+)"$', "cargo")
        self.assertIn(r"(?:\+(\d+))?", widened)

    def test_a_pubspec_and_a_mapping_are_not_widened(self):
        self.assertEqual(shared.widen_pattern(PATTERN, "pubspec"), PATTERN)
        mapping = {"major": "a", "minor": "b", "patch": "c"}
        self.assertIs(shared.widen_pattern(mapping, "plain"), mapping)


class ReadAndReplaceTests(unittest.TestCase):
    MAPPING = {"major": r"^MAJOR = (\d+)$", "minor": r"^MINOR = (\d+)$", "patch": r"^PATCH = (\d+)$", "build": r"^BUILD = (\d+)$"}

    def test_a_three_part_version_is_read_and_a_four_part_one_too(self):
        self.assertEqual(shared.read_version('version = "1.2.3"\n', PATTERN), "1.2.3")
        self.assertEqual(shared.read_version('version = "1.2.3.4"\n', PATTERN), "1.2.3.4")

    def test_a_cargo_file_reads_back_as_four_components(self):
        pattern = r'^version = "(\d+)\.(\d+)\.(\d+)"$'
        self.assertEqual(shared.read_version('version = "1.2.3+4"\n', pattern, "cargo"), "1.2.3.4")

    def test_a_missing_or_short_pattern_is_an_error(self):
        with self.assertRaises(ValueError):
            shared.read_version("nothing here\n", PATTERN)
        with self.assertRaises(ValueError):
            shared.read_version('version = "1"\n', r'^version = "(\d+)"$')

    def test_separate_fields_read_the_build_only_from_the_four_part_versions_on(self):
        below = "MAJOR = 0\nMINOR = 7\nPATCH = 9\nBUILD = 5\n"
        at = "MAJOR = 0\nMINOR = 8\nPATCH = 0\nBUILD = 5\n"
        self.assertEqual(shared.read_version(below, self.MAPPING), "0.7.9")
        self.assertEqual(shared.read_version(at, self.MAPPING), "0.8.0.5")
        self.assertEqual(shared.read_version("MAJOR = 0\nMINOR = 8\nPATCH = 0\n", self.MAPPING), "0.8.0")

    def test_a_missing_field_names_the_component(self):
        with self.assertRaises(ValueError) as caught:
            shared.read_version("MAJOR = 0\nMINOR = 8\n", self.MAPPING)
        self.assertIn("patch", str(caught.exception))

    def test_the_replacement_changes_only_the_digits_of_the_version(self):
        text = '[a]\nversion = "0.7.9"\nother = "0.7.9"\n'
        self.assertEqual(shared.replace_version(text, PATTERN, "0.7.10"), '[a]\nversion = "0.7.10"\nother = "0.7.9"\n')

    def test_a_three_part_file_receives_four_parts_when_the_pattern_is_widened(self):
        widened = shared.widen_pattern(PATTERN)
        self.assertEqual(shared.replace_version('version = "0.7.9"\n', widened, "0.8.0.0"), 'version = "0.8.0.0"\n')
        self.assertEqual(shared.replace_version('version = "0.8.0.0"\n', widened, "0.8.0.1"), 'version = "0.8.0.1"\n')

    def test_the_replacement_in_a_cargo_file_writes_the_build_metadata(self):
        widened = shared.widen_pattern(r'^version = "(\d+)\.(\d+)\.(\d+)"$', "cargo")
        self.assertEqual(shared.replace_version('version = "0.8.0"\n', widened, "0.8.0.1", "cargo"), 'version = "0.8.0+1"\n')
        self.assertEqual(shared.replace_version('version = "0.8.0+1"\n', widened, "0.8.0.2", "cargo"), 'version = "0.8.0+2"\n')

    def test_a_replacement_in_a_file_without_the_version_is_an_error(self):
        with self.assertRaises(ValueError):
            shared.replace_version("nothing\n", PATTERN, "1.2.3")

    def test_separate_fields_are_replaced_whatever_the_length_of_the_numbers(self):
        text = "MAJOR = 0\nMINOR = 9\nPATCH = 9\nBUILD = 9\n"
        self.assertEqual(shared.replace_version(text, self.MAPPING, "1.0.0.0"), "MAJOR = 1\nMINOR = 0\nPATCH = 0\nBUILD = 0\n")
        self.assertEqual(shared.replace_version("MAJOR = 0\nMINOR = 1\nPATCH = 2\n", self.MAPPING, "0.1.10"), "MAJOR = 0\nMINOR = 1\nPATCH = 10\n")

    def test_four_parts_need_a_build_field(self):
        without = {key: value for key, value in self.MAPPING.items() if key != "build"}
        with self.assertRaises(ValueError) as caught:
            shared.replace_version("MAJOR = 0\nMINOR = 8\nPATCH = 0\n", without, "0.8.0.1")
        self.assertIn("build", str(caught.exception))

    def test_a_missing_field_in_the_text_is_an_error(self):
        with self.assertRaises(ValueError):
            shared.replace_version("MAJOR = 0\nMINOR = 8\n", self.MAPPING, "0.8.0.1")

    def test_the_build_number_of_a_pubspec_is_a_plain_counter(self):
        self.assertEqual(shared.bump_pubspec_build("version: 1.2.3+9\n"), "version: 1.2.3+10\n")
        self.assertEqual(shared.bump_pubspec_build("version: 1.2.3+99"), "version: 1.2.3+100")
        self.assertEqual(shared.bump_pubspec_build("version: 1.2.3+0\nversion: 1.2.3+0\n"), "version: 1.2.3+1\nversion: 1.2.3+0\n")

    def test_a_pubspec_without_a_build_number_or_with_an_indent_is_left_alone(self):
        for text in ("version: 1.2.3\n", "  version: 1.2.3+4\n", "name: x\n", ""):
            with self.subTest(text=text):
                self.assertEqual(shared.bump_pubspec_build(text), text)


class FileEffectsTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        patcher = mock.patch.object(shared, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.changelog = self.root / "CHANGELOG.md"
        patcher = mock.patch.object(shared, "CHANGELOG_PATH", self.changelog)
        patcher.start()
        self.addCleanup(patcher.stop)

    def put(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def test_the_changelog_is_required(self):
        with self.assertRaises(ValueError):
            shared.ensure_changelog_version("1.2.3")

    def test_a_version_that_is_listed_adds_nothing(self):
        for heading in ("## [1.2.3] - x", "## 1.2.3", "### [1.2.3]", "## [1.2.3]", "## 1.2.3 (date)"):
            with self.subTest(heading=heading):
                text = f"# Changelog\n\n{heading}\n\n- a\n"
                self.changelog.write_bytes(text.encode("utf-8"))
                self.assertFalse(shared.ensure_changelog_version("1.2.3"))
                self.assertEqual(self.changelog.read_bytes(), text.encode("utf-8"))

    def test_a_longer_version_does_not_count_as_listed(self):
        for heading in ("## [1.2.30]", "## [1.2.3.4]", "## [11.2.3]", "## [1.2.3-rc]"):
            with self.subTest(heading=heading):
                self.changelog.write_bytes(f"# Changelog\n\n{heading}\n".encode("utf-8"))
                self.assertTrue(shared.ensure_changelog_version("1.2.3"))

    def test_the_dots_of_the_version_are_not_wildcards(self):
        self.changelog.write_bytes(b"# Changelog\n\n## [1x2x3]\n")
        self.assertTrue(shared.ensure_changelog_version("1.2.3"))

    def test_the_entry_goes_above_the_newest_numbered_heading(self):
        self.changelog.write_bytes(b"# Changelog\n\n## [Unreleased]\n\n- a\n\n## [1.2.2] - old\n\n- b\n")
        self.assertTrue(shared.ensure_changelog_version("1.2.3"))
        text = self.changelog.read_text(encoding="utf-8")
        self.assertLess(text.index("- a"), text.index("## [1.2.3]"))
        self.assertLess(text.index("## [1.2.3]"), text.index("## [1.2.2]"))
        self.assertEqual(text.count("## [1.2.3]"), 1)

    def test_without_a_numbered_heading_the_entry_goes_under_the_first_line(self):
        self.changelog.write_bytes(b"# Changelog\nnotes\n")
        self.assertTrue(shared.ensure_changelog_version("0.0.1"))
        text = self.changelog.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Changelog\n\n## [0.0.1]\n"))
        self.assertTrue(text.endswith("notes\n"))

    def test_a_changelog_of_one_line_without_a_newline_gets_the_entry_after_it(self):
        self.changelog.write_bytes(b"# Changelog")
        self.assertTrue(shared.ensure_changelog_version("0.0.1"))
        self.assertTrue(self.changelog.read_text(encoding="utf-8").startswith("# Changelog\n## [0.0.1]"))

    def test_an_empty_changelog_gets_the_entry(self):
        self.changelog.write_bytes(b"")
        self.assertTrue(shared.ensure_changelog_version("0.0.1"))
        self.assertIn("## [0.0.1]", self.changelog.read_text(encoding="utf-8"))

    def test_only_a_line_that_holds_exactly_the_old_version_is_mirrored(self):
        exact = self.put("src/pkg/__init__.py", '__version__ = "1.2.3"\n')
        longer = self.put("pkg2/__init__.py", '__version__ = "1.2.30"\n')
        other = self.put("clients/python/src/pkg3/__init__.py", '__version__ = "9.9.9"\n')
        indented = self.put("src/pkg4/__init__.py", '    __version__ = "1.2.3"\n')
        self.assertEqual([p.replace("\\", "/") for p in shared.sync_version_mirrors("1.2.3", "1.2.4")], ["src/pkg/__init__.py"])
        self.assertEqual(data(exact), b'__version__ = "1.2.4"\n')
        self.assertEqual(longer.read_bytes(), b'__version__ = "1.2.30"\n')
        self.assertEqual(other.read_bytes(), b'__version__ = "9.9.9"\n')
        self.assertEqual(indented.read_bytes(), b'    __version__ = "1.2.3"\n')

    def test_a_mirror_in_each_of_the_three_places_is_found(self):
        paths = ["src/a/__init__.py", "b/__init__.py", "clients/python/src/c/__init__.py"]
        for relative in paths:
            self.put(relative, '__version__ = "0.1.2"\n')
        self.assertEqual(sorted(p.replace("\\", "/") for p in shared.sync_version_mirrors("0.1.2", "0.1.3")), sorted(paths))
        self.assertEqual(shared.sync_version_mirrors("0.1.2", "0.1.3"), [])

    def test_the_lock_of_npm_gets_both_fields_and_nothing_else(self):
        lock = {"name": "x", "version": "1.2.3", "packages": {"": {"name": "x", "version": "1.2.3"}, "node_modules/y": {"version": "1.2.3"}}}
        path = self.put("package-lock.json", json.dumps(lock, indent=2) + "\n")
        self.assertTrue(shared.sync_package_lock("1.2.4"))
        written = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(written["version"], "1.2.4")
        self.assertEqual(written["packages"][""]["version"], "1.2.4")
        self.assertEqual(written["packages"]["node_modules/y"]["version"], "1.2.3")
        self.assertTrue(path.read_text(encoding="utf-8").endswith("}\n"))

    def test_the_lock_of_npm_holds_three_components_of_a_four_part_version(self):
        path = self.put("package-lock.json", json.dumps({"version": "1.2.3"}))
        self.assertTrue(shared.sync_package_lock("1.2.4.1"))
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["version"], "1.2.4")

    def test_the_lock_of_npm_that_is_up_to_date_is_not_rewritten(self):
        text = '{"version":"1.2.3"}'
        path = self.put("package-lock.json", text)
        self.assertFalse(shared.sync_package_lock("1.2.3"))
        self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_a_lock_of_npm_that_cannot_be_used_is_left_alone(self):
        self.assertFalse(shared.sync_package_lock("1.2.3"))
        for text in ("not json", ""):
            with self.subTest(text=text):
                path = self.put("package-lock.json", text)
                self.assertFalse(shared.sync_package_lock("1.2.3"))
                self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_a_lock_without_a_root_package_only_changes_its_own_version(self):
        path = self.put("package-lock.json", json.dumps({"version": "1.0.0", "packages": {"node_modules/y": {"version": "1.0.0"}}}))
        self.assertTrue(shared.sync_package_lock("1.0.1"))
        written = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(written["version"], "1.0.1")
        self.assertEqual(written["packages"]["node_modules/y"]["version"], "1.0.0")

    def test_the_cargo_lock_entry_of_the_package_is_carried_with_its_line_endings(self):
        cargo = '[package]\nname = "demo"\nversion = "1.2.3"\n'
        self.put("Cargo.lock", 'name = "other"\r\nversion = "0.1.0"\r\n\r\nname = "demo"\r\nversion = "1.2.3"\r\n')
        self.assertTrue(shared.sync_cargo_lock("1.2.4+1", cargo))
        self.assertEqual((self.root / "Cargo.lock").read_bytes(), b'name = "other"\r\nversion = "0.1.0"\r\n\r\nname = "demo"\r\nversion = "1.2.4+1"\r\n')

    def test_the_cargo_lock_is_left_alone_without_a_name_or_a_file_or_a_change(self):
        cargo = '[package]\nname = "demo"\nversion = "1.2.3"\n'
        self.assertFalse(shared.sync_cargo_lock("1.2.4", cargo))
        self.put("Cargo.lock", 'name = "demo"\nversion = "1.2.3"\n')
        self.assertFalse(shared.sync_cargo_lock("1.2.4", "no package table here"))
        self.assertFalse(shared.sync_cargo_lock("1.2.3", cargo))
        self.assertEqual((self.root / "Cargo.lock").read_bytes(), b'name = "demo"\nversion = "1.2.3"\n')

    def test_the_constants_of_the_dart_app_follow_the_pubspec(self):
        target = self.put("lib/app_version.dart", "const String kAppVersion = '0.0.1';\nconst int kAppBuildNumber = 1;\nconst String kAppVersionFull = '0.0.1+1';\n")
        self.assertTrue(shared.sync_app_version_dart("name: x\nversion: 1.2.3+45\n"))
        self.assertEqual(
            target.read_text(encoding="utf-8"),
            "const String kAppVersion = '1.2.3';\nconst int kAppBuildNumber = 45;\nconst String kAppVersionFull = '1.2.3+45';\n",
        )
        self.assertFalse(shared.sync_app_version_dart("version: 1.2.3+45\n"))

    def test_the_dart_constants_need_a_file_and_a_build_number(self):
        self.assertFalse(shared.sync_app_version_dart("version: 1.2.3+4\n"))
        self.put("lib/app_version.dart", "const int kAppBuildNumber = 1;\n")
        self.assertFalse(shared.sync_app_version_dart("version: 1.2.3\n"))
        self.assertEqual((self.root / "lib" / "app_version.dart").read_text(encoding="utf-8"), "const int kAppBuildNumber = 1;\n")


class SharedMainTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.manifest = self.root / "urtc.project.json"
        self.changelog = self.root / "CHANGELOG.md"
        for name, value in (("ROOT", self.root), ("MANIFEST_PATH", self.manifest), ("CHANGELOG_PATH", self.changelog)):
            patcher = mock.patch.object(shared, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.changelog.write_bytes(b"# Changelog\n\n## [Unreleased]\n\n## [0.7.9]\n\n- a\n")

    def project(self, version, native_text, **native):
        data = {"version": version, "native_version": {"file": "pyproject.toml", "pattern": PATTERN, **native}}
        self.manifest.write_bytes((json.dumps(data) + "\n").encode("utf-8"))
        (self.root / "pyproject.toml").write_bytes(native_text.encode("utf-8"))

    def manifest_data(self):
        return json.loads(self.manifest.read_text(encoding="utf-8"))

    def test_the_bump_over_the_limit_widens_the_version_everywhere(self):
        self.project("0.7.9", '[project]\nversion = "0.7.9"\n')
        code, out, _err = run_main(shared)
        self.assertEqual(code, 0)
        self.assertIn("v0.7.9 -> v0.8.0.0", out)
        self.assertEqual(data(self.root / "pyproject.toml"), b'[project]\nversion = "0.8.0.0"\n')
        declared = self.manifest_data()
        self.assertEqual(declared["version"], "0.8.0.0")
        self.assertIn("(?:", declared["native_version"]["pattern"])
        self.assertIn("## [0.8.0.0]", self.changelog.read_text(encoding="utf-8"))
        self.assertTrue(data(self.manifest).endswith(b"}\n"))

    def test_the_next_bump_works_with_the_widened_pattern(self):
        self.project("0.7.9", 'version = "0.7.9"\n')
        self.assertEqual(run_main(shared)[0], 0)
        self.assertEqual(run_main(shared)[0], 0)
        self.assertEqual(self.manifest_data()["version"], "0.8.0.1")
        self.assertEqual(data(self.root / "pyproject.toml"), b'version = "0.8.0.1"\n')

    def test_a_native_file_that_differs_from_the_manifest_is_refused_without_changes(self):
        self.project("0.7.9", 'version = "0.7.5"\n')
        before = self.manifest.read_bytes()
        code, out, _err = run_main(shared)
        self.assertEqual(code, 1)
        self.assertIn("differs from manifest", out)
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertEqual(data(self.root / "pyproject.toml"), b'version = "0.7.5"\n')

    def test_a_manifest_that_cannot_be_used_is_an_error(self):
        for text in ("not json", "{}", '{"version": 1, "native_version": {}}', '{"version": "0.7.9", "native_version": []}', '{"version": "0.7.9", "native_version": {"file": "x"}}'):
            with self.subTest(text=text):
                self.manifest.write_bytes(text.encode("utf-8"))
                code, out, _err = run_main(shared)
                self.assertEqual(code, 1)
                self.assertTrue(out.startswith("ERROR: "))

    def test_a_manifest_that_is_not_an_object_is_an_error_too(self):
        self.manifest.write_bytes(b"[]")
        code, out, _err = run_main(shared)
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("ERROR: "))

    def test_the_native_file_that_is_missing_is_an_error(self):
        self.project("0.7.9", "")
        (self.root / "pyproject.toml").unlink()
        self.assertEqual(run_main(shared)[0], 1)

    def test_a_sync_of_a_file_that_is_already_in_step_changes_nothing_but_the_changelog(self):
        self.project("0.7.9", 'version = "0.7.9"\n')
        before = self.manifest.read_bytes()
        code, out, _err = run_main(shared, "--sync")
        self.assertEqual(code, 0)
        self.assertIn("already synchronized", out)
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_a_sync_accepts_exactly_one_native_increment(self):
        self.project("0.7.8", 'version = "0.7.9"\n')
        code, out, _err = run_main(shared, "--sync")
        self.assertEqual(code, 0)
        self.assertIn("v0.7.8 -> v0.7.9", out)
        self.assertEqual(self.manifest_data()["version"], "0.7.9")

    def test_a_sync_refuses_a_jump_of_two(self):
        self.project("0.7.5", 'version = "0.7.7"\n')
        before = self.manifest.read_bytes()
        code, out, _err = run_main(shared, "--sync")
        self.assertEqual(code, 1)
        self.assertIn("is not the next version", out)
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_a_sync_after_the_last_three_part_version_appends_the_fourth_component(self):
        self.project("0.7.9", 'version = "0.8.0"\n')
        code, out, _err = run_main(shared, "--sync")
        self.assertEqual(code, 0)
        self.assertIn("v0.7.9 -> v0.8.0.0", out)
        self.assertEqual(data(self.root / "pyproject.toml"), b'version = "0.8.0.0"\n')
        self.assertEqual(self.manifest_data()["version"], "0.8.0.0")

    def test_the_summary_line_starts_with_the_family(self):
        self.project("0.7.8", 'version = "0.7.8"\n')
        with mock.patch.object(shared, "FAMILY", "URTC"):
            code, out, _err = run_main(shared)
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("URTC version: "))


if __name__ == "__main__":
    unittest.main()
