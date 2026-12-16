"""Tests for root CLI entrypoint, wrappers, argument routing, and interactive menu."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts import cli
from scripts.common import ROOT_DIR


class WrapperFilesTests(unittest.TestCase):
    """Verify root launcher files and removal of duplicated OS scripts."""

    def test_root_entrypoints_exist_and_legacy_scripts_removed(self) -> None:
        self.assertTrue((ROOT_DIR / "run.py").is_file())
        self.assertTrue((ROOT_DIR / "run.bat").is_file())
        self.assertTrue((ROOT_DIR / "run.sh").is_file())

        for legacy in ("setup.ps1", "setup.sh", "flash.ps1", "flash.sh"):
            self.assertFalse(
                (ROOT_DIR / "scripts" / legacy).exists(),
                f"Legacy script scripts/{legacy} should be removed",
            )

    def test_run_sh_uses_lf_endings_and_valid_syntax(self) -> None:
        raw = (ROOT_DIR / "run.sh").read_bytes()
        self.assertNotIn(b"\r\n", raw, "run.sh must use LF line endings for Linux/macOS")
        text = raw.decode("utf-8")
        self.assertTrue(text.startswith("#!/usr/bin/env bash\n"))
        self.assertIn("run.py", text)

        bash = shutil.which("bash")
        if bash and os.name != "nt":
            res = subprocess.run([bash, "-n", str(ROOT_DIR / "run.sh")], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)

    def test_run_py_help_subprocess(self) -> None:
        res = subprocess.run(
            [sys.executable, str(ROOT_DIR / "run.py"), "--help"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        for cmd in ("setup", "config", "build", "flash", "open", "doctor", "test"):
            self.assertIn(cmd, res.stdout)

    @unittest.skipUnless(os.name == "nt", "run.bat test only runs on Windows")
    def test_run_bat_help_subprocess(self) -> None:
        res = subprocess.run(
            ["cmd", "/c", str(ROOT_DIR / "run.bat"), "--help"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("Unified setup", res.stdout)


class CliRoutingTests(unittest.TestCase):
    """Verify CLI subcommand parsing and interactive menu flow."""

    def test_subcommand_dispatch_mapping(self) -> None:
        parser = cli.build_parser()
        cases = [
            (["setup", "--secrets-only"], "setup"),
            (["config", "--show"], "config"),
            (["build", "uno"], "build"),
            (["check"], "check"),
            (["flash", "nodemcu", "COM5"], "flash"),
            (["open", "--no-browser"], "open"),
            (["doctor"], "doctor"),
            (["test", "-k", "wrapper"], "test"),
        ]
        for argv, expected_cmd in cases:
            parsed = parser.parse_args(argv)
            self.assertEqual(parsed.command, expected_cmd)

    def test_interactive_menu_runs_choice_and_exits(self) -> None:
        parser = cli.build_parser()
        # 4 = build, "" = press enter to continue, 0 = exit
        with (
            patch("builtins.input", side_effect=["4", "", "0"]),
            patch("scripts.cli.dispatch", return_value=0) as mock_dispatch,
            patch("scripts.cli.find_arduino_cli", return_value=None),
            patch("sys.stdout", new_callable=StringIO) as out,
        ):
            rc = cli.run_interactive_menu(parser)

        self.assertEqual(rc, 0)
        mock_dispatch.assert_called_once()
        called_args = mock_dispatch.call_args[0][0]
        self.assertEqual(called_args.command, "build")
        self.assertIn("Quick Start", out.getvalue())

    def test_interactive_menu_handles_eof_cleanly(self) -> None:
        parser = cli.build_parser()
        with (
            patch("builtins.input", side_effect=EOFError),
            patch("scripts.cli.find_arduino_cli", return_value=None),
            patch("sys.stdout", new_callable=StringIO),
        ):
            rc = cli.run_interactive_menu(parser)
        self.assertEqual(rc, 0)

    def test_main_no_args_enters_interactive_menu(self) -> None:
        with patch("scripts.cli.run_interactive_menu", return_value=0) as mock_menu:
            rc = cli.main([])
        self.assertEqual(rc, 0)
        mock_menu.assert_called_once()


if __name__ == "__main__":
    unittest.main()
