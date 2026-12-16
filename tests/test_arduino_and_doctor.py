"""Tests for Arduino CLI wrappers (`setup`, `build`, `flash`) and `doctor`."""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from scripts import arduino, doctor


def _cp(stdout: str = "", returncode: int = 0) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=["arduino-cli"], returncode=returncode, stdout=stdout, stderr="")


class ArduinoHelpersTests(unittest.TestCase):
    """Verify board discovery, build fallback, flash guards, setup, and doctor."""

    def test_parse_board_list_json_v1_and_v0(self) -> None:
        v1 = json.dumps(
            {
                "detected_ports": [
                    {
                        "port": {"address": "COM3", "protocol": "serial"},
                        "matching_boards": [{"name": "Arduino Uno", "fqbn": "arduino:avr:uno"}],
                    }
                ]
            }
        )
        parsed_v1 = arduino.parse_board_list_json(v1)
        self.assertEqual(len(parsed_v1), 1)
        self.assertEqual(parsed_v1[0]["port"], "COM3")
        self.assertEqual(parsed_v1[0]["fqbn"], "arduino:avr:uno")

        v0 = json.dumps(
            [
                {
                    "address": "/dev/ttyUSB0",
                    "protocol": "serial",
                    "boards": [{"name": "NodeMCU 1.0", "FQBN": "esp8266:esp8266:nodemcuv2"}],
                }
            ]
        )
        parsed_v0 = arduino.parse_board_list_json(v0)
        self.assertEqual(len(parsed_v0), 1)
        self.assertEqual(parsed_v0[0]["port"], "/dev/ttyUSB0")

    def test_parse_board_list_text(self) -> None:
        raw = "Port         Protocol Type              Board Name  FQBN            Core\nCOM4         serial   Serial Port (USB) Arduino Uno arduino:avr:uno arduino:avr\n"
        parsed = arduino.parse_board_list_text(raw)
        self.assertEqual(parsed[0]["port"], "COM4")
        self.assertEqual(parsed[0]["fqbn"], "arduino:avr:uno")

    def test_build_uses_temp_secrets_when_missing(self) -> None:
        calls = []

        def fake_run_cmd(args, **kwargs):
            calls.append(list(args))
            return _cp()

        with (
            patch("scripts.arduino.find_arduino_cli", return_value="arduino-cli"),
            patch("scripts.arduino.run_cmd", side_effect=fake_run_cmd),
            patch("scripts.arduino.SECRETS_PATH", Path("nonexistent_secrets_for_test.h")),
            patch("sys.stdout", new_callable=StringIO),
        ):
            rc = arduino.run_build(argparse.Namespace(target="all"))

        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 2)
        self.assertIn("arduino:avr:uno", calls[0])
        self.assertIn("esp8266:esp8266:nodemcuv2", calls[1])

    def test_flash_nodemcu_requires_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing_secrets = Path(tmp) / "secrets.h"
            with (
                patch("scripts.arduino.find_arduino_cli", return_value="arduino-cli"),
                patch("scripts.arduino.SECRETS_PATH", missing_secrets),
                patch("sys.stdout", new_callable=StringIO),
                patch("sys.stderr", new_callable=StringIO),
            ):
                rc = arduino.run_flash(
                    argparse.Namespace(target="nodemcu", port="COM5", port_flag=None, interactive=False)
                )
        self.assertEqual(rc, 1)

    def test_flash_uno_autodetects_port_and_uploads(self) -> None:
        calls = []

        def fake_run_cmd(args, **kwargs):
            calls.append(list(args))
            return _cp()

        with (
            patch("scripts.arduino.find_arduino_cli", return_value="arduino-cli"),
            patch(
                "scripts.arduino.discover_ports",
                return_value=[{"port": "COM7", "protocol": "serial", "fqbn": "arduino:avr:uno", "board_name": "Arduino Uno"}],
            ),
            patch("scripts.arduino.run_cmd", side_effect=fake_run_cmd),
            patch("sys.stdout", new_callable=StringIO),
        ):
            rc = arduino.run_flash(
                argparse.Namespace(target="uno", port=None, port_flag=None, interactive=False)
            )

        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0][1], "compile")
        self.assertEqual(calls[1][1], "upload")
        self.assertIn("COM7", calls[1])

    def test_setup_installs_cores_libs_and_creates_secrets(self) -> None:
        calls = []

        def fake_run_cmd(args, **kwargs):
            calls.append(list(args))
            return _cp()

        with tempfile.TemporaryDirectory() as tmp:
            target_secrets = Path(tmp) / "secrets.h"
            with (
                patch("scripts.arduino.find_arduino_cli", return_value="arduino-cli"),
                patch("scripts.arduino.run_cmd", side_effect=fake_run_cmd),
                patch("scripts.arduino.SECRETS_PATH", target_secrets),
                patch("sys.stdout", new_callable=StringIO),
            ):
                rc = arduino.run_setup(argparse.Namespace(secrets_only=False))
            self.assertEqual(rc, 0)
            self.assertTrue(target_secrets.is_file())
            joined = [" ".join(c) for c in calls]
            self.assertTrue(any("core install arduino:avr" in c for c in joined))
            self.assertTrue(any("core install esp8266:esp8266" in c for c in joined))
            self.assertTrue(any("lib install LiquidCrystal" in c for c in joined))
            self.assertTrue(any("lib install EMailSender" in c for c in joined))

    def test_doctor_reports_ready_and_missing(self) -> None:
        def fake_run_cmd(args, **kwargs):
            if "version" in args:
                return _cp("arduino-cli Version: 1.0.0")
            if "core" in args:
                return _cp("arduino:avr 1.8.6\nesp8266:esp8266 3.1.2\n")
            if "lib" in args:
                return _cp("LiquidCrystal 1.0.7\nEMailSender 3.0.14\n")
            return _cp()

        with (
            patch("scripts.doctor.find_arduino_cli", return_value="arduino-cli"),
            patch("scripts.doctor.run_cmd", side_effect=fake_run_cmd),
            patch("scripts.doctor.discover_ports", return_value=[]),
            patch("sys.stdout", new_callable=StringIO),
        ):
            rc_ok = doctor.run_doctor(argparse.Namespace())
        self.assertEqual(rc_ok, 0)

        with (
            patch("scripts.doctor.find_arduino_cli", return_value=None),
            patch("sys.stdout", new_callable=StringIO),
        ):
            rc_missing = doctor.run_doctor(argparse.Namespace())
        self.assertEqual(rc_missing, 1)


if __name__ == "__main__":
    unittest.main()
