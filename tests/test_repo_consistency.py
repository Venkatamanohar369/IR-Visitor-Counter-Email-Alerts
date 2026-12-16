"""Repository consistency checks for docs, workflow, firmware, and onboarding."""

from __future__ import annotations

import unittest
from pathlib import Path

from scripts.common import NODEMCU_DIR, ROOT_DIR


class RepoConsistencyTests(unittest.TestCase):
    """Verify docs, CI, and firmware stay consistent with the unified launcher."""

    def test_no_stale_legacy_script_references(self) -> None:
        stale_tokens = ("setup.ps1", "setup.sh", "flash.ps1", "flash.sh")
        scan_paths = [
            ROOT_DIR / "README.md",
            ROOT_DIR / ".github" / "workflows" / "build.yml",
            ROOT_DIR / "docs" / "wiring.md",
            ROOT_DIR / "docs" / "hardware-notes.md",
            NODEMCU_DIR / "secrets.example.h",
            NODEMCU_DIR / "nodemcu_esp8266.ino",
            ROOT_DIR / "src" / "arduino_uno" / "arduino_uno.ino",
        ]
        for path in scan_paths:
            content = path.read_text(encoding="utf-8", errors="replace")
            for token in stale_tokens:
                self.assertNotIn(token, content, f"Stale reference {token!r} found in {path}")

    def test_readme_contains_get_and_run_methods_and_layout(self) -> None:
        readme = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
        for expected in (
            "Method 1: Git / GitHub CLI",
            "git clone",
            "gh repo clone",
            "Method 2: GitHub ZIP Download",
            "Download ZIP",
            "run.bat",
            "bash run.sh",
            "python3 run.py",
            "## Project Layout",
        ):
            self.assertIn(expected, readme)

    def test_nodemcu_sketch_exposes_status_web_interface(self) -> None:
        ino = (NODEMCU_DIR / "nodemcu_esp8266.ino").read_text(encoding="utf-8")
        for expected in (
            "ESP8266WebServer",
            "ESP8266mDNS",
            "/status.json",
            '"visitor-counter"',
        ):
            self.assertIn(expected, ino)


if __name__ == "__main__":
    unittest.main()
