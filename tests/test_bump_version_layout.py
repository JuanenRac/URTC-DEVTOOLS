# =============================================================================
# URTC-DEVTOOLS - tests/test_bump_version_layout.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The bump of bump_version.py changes the digits of the version and nothing else: the blank line and the final newline behind the version line stay.
Folders are temporary; nothing is written to the repository."""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bump_version as local  # noqa: E402


class BumpKeepsTheLayoutTests(unittest.TestCase):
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

    def bump(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(local.main(), 0)
        return path.read_bytes().replace(b"\r\n", b"\n")

    def test_the_blank_line_after_the_version_stays(self):
        written = self.bump(self.pyproject, '[project]\nversion = "0.0.9"\n\n[tool.ruff]\nline-length = 160\n')
        self.assertEqual(written, b'[project]\nversion = "0.1.0"\n\n[tool.ruff]\nline-length = 160\n')

    def test_the_final_newline_stays(self):
        self.assertEqual(self.bump(self.pyproject, 'version = "0.1.2"\n'), b'version = "0.1.3"\n')

    def test_several_blank_lines_at_the_end_stay(self):
        self.assertEqual(self.bump(self.pyproject, 'version = "0.1.2"\n\n\n'), b'version = "0.1.3"\n\n\n')

    def test_the_mirrored_package_version_keeps_its_blank_line_too(self):
        self.pyproject.parent.mkdir(parents=True, exist_ok=True)
        self.pyproject.write_bytes(b'version = "0.1.9"\n')
        written = self.bump(self.init, '"""Doc."""\n__version__ = "0.1.9"\n\nVALUE = 1\n')
        self.assertEqual(written, b'"""Doc."""\n__version__ = "0.2.0"\n\nVALUE = 1\n')

    def test_trailing_spaces_after_the_version_are_dropped_but_the_line_end_stays(self):
        self.assertEqual(self.bump(self.pyproject, 'version = "0.1.2"  \nname = "x"\n'), b'version = "0.1.3"\nname = "x"\n')


if __name__ == "__main__":
    unittest.main()
