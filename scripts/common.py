"""Shared paths, console output, and subprocess helpers (stdlib only)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, Optional, Sequence

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
UNO_DIR = SRC_DIR / "arduino_uno"
NODEMCU_DIR = SRC_DIR / "nodemcu_esp8266"
SECRETS_EXAMPLE_PATH = NODEMCU_DIR / "secrets.example.h"
SECRETS_PATH = NODEMCU_DIR / "secrets.h"

UNO_FQBN = "arduino:avr:uno"
NODEMCU_FQBN = "esp8266:esp8266:nodemcuv2"
ESP8266_BOARD_URL = "https://arduino.esp8266.com/stable/package_esp8266com_index.json"
REQUIRED_CORES = ("arduino:avr", "esp8266:esp8266")
REQUIRED_LIBS = ("LiquidCrystal", "EMailSender")


def configure_stdio() -> None:
    """Ensure UTF-8 output on Windows consoles when supported."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def print_header(title: str) -> None:
    """Print a framed section banner."""
    bar = "=" * 60
    print(f"\n{bar}\n  {title}\n{bar}")


def print_step(message: str) -> None:
    """Print a progress step message."""
    print(f"==> {message}")


def print_ok(message: str) -> None:
    """Print a passing check message."""
    print(f"[OK]      {message}")


def print_warn(message: str) -> None:
    """Print a warning message."""
    print(f"[WARN]    {message}")


def print_err(message: str) -> None:
    """Print an error message."""
    print(f"[ERROR]   {message}", file=sys.stderr)


def run_cmd(
    args: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    capture: bool = False,
    check: bool = False,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess:
    """Run an external command without invoking a shell."""
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(
        list(args),
        cwd=str(cwd or ROOT_DIR),
        text=True,
        capture_output=capture,
        check=check,
        env=merged_env,
    )


def prompt_text(label: str, default: str = "") -> str:
    """Prompt the user for a single line of text with an optional default."""
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip()
    return value if value else default


def prompt_yes_no(label: str, default: bool = True) -> bool:
    """Prompt the user for a yes/no confirmation."""
    hint = "Y/n" if default else "y/N"
    raw = input(f"{label} [{hint}]: ").strip().lower()
    if not raw:
        return default
    return raw in {"y", "yes"}
