"""Tests for `open` device discovery and browser launch."""

from __future__ import annotations

import argparse
import json
import threading
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from scripts import device


class _MockDeviceHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/status.json":
            body = json.dumps(
                {
                    "app": "visitor-counter",
                    "count": 4,
                    "lastEvent": "entered",
                    "hasEvents": True,
                }
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        return


class DeviceOpenTests(unittest.TestCase):
    """Verify `open` against a live local HTTP status endpoint and ThingSpeak fallback."""

    def test_open_host_probes_status_json_and_opens_browser(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _MockDeviceHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                cache_path = Path(tmp) / "cache.json"
                args = argparse.Namespace(
                    url=None,
                    host="127.0.0.1",
                    port=port,
                    thingspeak=False,
                    no_browser=False,
                )
                with (
                    patch("scripts.device.CACHE_FILE", cache_path),
                    patch("scripts.device.webbrowser.open", return_value=True) as mock_open,
                    patch("sys.stdout", new_callable=StringIO) as out,
                ):
                    rc = device.run_open(args)

            self.assertEqual(rc, 0)
            mock_open.assert_called_once_with(f"http://127.0.0.1:{port}")
            self.assertIn("count=4", out.getvalue())
        finally:
            server.shutdown()
            server.server_close()

    def test_open_falls_back_to_thingspeak_when_configured(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            secrets = Path(tmp) / "secrets.h"
            secrets.write_text('#define THINGSPEAK_CHANNEL_ID "246810"\n', encoding="utf-8")
            args = argparse.Namespace(
                url=None,
                host=None,
                port=80,
                thingspeak=False,
                no_browser=True,
            )
            with (
                patch("scripts.device.discover_local_device", return_value=None),
                patch("scripts.device.SECRETS_PATH", secrets),
                patch("sys.stdout", new_callable=StringIO) as out,
            ):
                rc = device.run_open(args)

        self.assertEqual(rc, 0)
        self.assertIn("https://thingspeak.com/channels/246810", out.getvalue())

    def test_open_returns_error_when_nothing_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing_secrets = Path(tmp) / "secrets.h"
            args = argparse.Namespace(
                url=None,
                host=None,
                port=80,
                thingspeak=False,
                no_browser=True,
            )
            with (
                patch("scripts.device.discover_local_device", return_value=None),
                patch("scripts.device.SECRETS_PATH", missing_secrets),
                patch("sys.stdout", new_callable=StringIO),
                patch("sys.stderr", new_callable=StringIO) as err,
            ):
                rc = device.run_open(args)

        self.assertEqual(rc, 1)
        self.assertIn("Could not find a running NodeMCU", err.getvalue())


if __name__ == "__main__":
    unittest.main()
