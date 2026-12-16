"""Tests for secrets.h parsing, rendering, masking, and config command."""

from __future__ import annotations

import argparse
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from scripts import config
from scripts.common import SECRETS_EXAMPLE_PATH


class ConfigTests(unittest.TestCase):
    """Verify secrets.h helpers and `config` subcommand."""

    def test_is_placeholder(self) -> None:
        self.assertTrue(config.is_placeholder(None))
        self.assertTrue(config.is_placeholder(""))
        self.assertTrue(config.is_placeholder("   "))
        self.assertTrue(config.is_placeholder("<YOUR_WIFI_SSID>"))
        self.assertFalse(config.is_placeholder("MyHomeWiFi"))

    def test_read_secrets_example(self) -> None:
        values = config.read_secrets_file(SECRETS_EXAMPLE_PATH)
        self.assertIn("WIFI_SSID_1", values)
        self.assertIn("SENDER_EMAIL", values)
        self.assertIn("THINGSPEAK_CHANNEL_ID", values)
        self.assertTrue(config.is_placeholder(values["WIFI_SSID_1"]))

    def test_c_string_escaping_roundtrip(self) -> None:
        raw = r'pa"ss\word'
        escaped = config.escape_c_string(raw)
        self.assertEqual(escaped, r'pa\"ss\\word')
        self.assertEqual(config.unescape_c_string(escaped), raw)

    def test_cli_config_writes_and_masks_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            secrets_path = Path(tmp) / "secrets.h"
            args = argparse.Namespace(
                show=False,
                reset=False,
                yes=False,
                ssid="LabWiFi",
                wifi_password="supersecretpassword",
                sender_email="sender@example.com",
                app_password="abcd efgh ijkl mnop",
                recipient_email="dest@example.com",
                thingspeak_key="TSKEY12345",
                thingspeak_channel="987654",
            )
            with patch("sys.stdout", new_callable=StringIO):
                rc = config.run_config(args, path=secrets_path)
            self.assertEqual(rc, 0)

            parsed = config.read_secrets_file(secrets_path)
            self.assertEqual(parsed["WIFI_SSID_1"], "LabWiFi")
            self.assertEqual(parsed["SENDER_APP_PASS"], "abcdefghijklmnop")
            self.assertEqual(parsed["THINGSPEAK_CHANNEL_ID"], "987654")
            self.assertTrue(config.secrets_status(secrets_path)["ready"])

            with patch("sys.stdout", new_callable=StringIO) as show_out:
                rc_show = config.show_config(secrets_path)
            self.assertEqual(rc_show, 0)
            output = show_out.getvalue()
            self.assertIn("LabWiFi", output)
            self.assertNotIn("supersecretpassword", output)
            self.assertNotIn("abcdefghijklmnop", output)

            reset_args = argparse.Namespace(show=False, reset=True, yes=True)
            with patch("sys.stdout", new_callable=StringIO):
                rc_reset = config.run_config(reset_args, path=secrets_path)
            self.assertEqual(rc_reset, 0)
            self.assertFalse(config.secrets_status(secrets_path)["ready"])


if __name__ == "__main__":
    unittest.main()
