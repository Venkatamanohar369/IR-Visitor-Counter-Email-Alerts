"""Environment and project diagnostics (`doctor` command)."""

from __future__ import annotations

import argparse
import sys
from typing import List

from .arduino import discover_ports, find_arduino_cli
from .common import (
    NODEMCU_DIR,
    REQUIRED_CORES,
    REQUIRED_LIBS,
    SECRETS_EXAMPLE_PATH,
    SECRETS_PATH,
    UNO_DIR,
    print_header,
    print_ok,
    print_warn,
    run_cmd,
)
from .config import secrets_status


def _check_installed_text(cli: str, args: List[str]) -> str:
    res = run_cmd([cli, *args], capture=True)
    if res.returncode != 0:
        return ""
    return res.stdout


def run_doctor(args: argparse.Namespace) -> int:
    """Check Python, project files, arduino-cli, cores, libraries, secrets, and ports."""
    print_header("Environment Doctor")
    missing_critical = False

    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 8):
        print_ok(f"Python {py_ver}")
    else:
        print_warn(f"Python {py_ver} (Python 3.8+ recommended)")
        missing_critical = True

    uno_ino = UNO_DIR / "arduino_uno.ino"
    node_ino = NODEMCU_DIR / "nodemcu_esp8266.ino"
    if uno_ino.is_file() and node_ino.is_file() and SECRETS_EXAMPLE_PATH.is_file():
        print_ok("Sketch sources and secrets.example.h present")
    else:
        print_warn("One or more source files under src/ are missing")
        missing_critical = True

    cli = find_arduino_cli()
    if not cli:
        print_warn("arduino-cli not found (run `python run.py setup` after installing arduino-cli)")
        missing_critical = True
    else:
        ver = _check_installed_text(cli, ["version"]).strip().splitlines()
        ver_line = ver[0] if ver else cli
        print_ok(f"arduino-cli: {ver_line}")

        cores_out = _check_installed_text(cli, ["core", "list"])
        for core in REQUIRED_CORES:
            if core in cores_out:
                print_ok(f"Core installed: {core}")
            else:
                print_warn(f"Core missing: {core} (run `python run.py setup`)")
                missing_critical = True

        libs_out = _check_installed_text(cli, ["lib", "list"])
        for lib in REQUIRED_LIBS:
            if lib in libs_out:
                print_ok(f"Library installed: {lib}")
            else:
                print_warn(f"Library missing: {lib} (run `python run.py setup`)")
                missing_critical = True

        ports = discover_ports(cli)
        if ports:
            summary = ", ".join(
                f"{p['port']} ({p['board_name'] or p['fqbn'] or 'serial'})" for p in ports
            )
            print_ok(f"Connected board(s): {summary}")
        else:
            print_warn("No boards currently connected over USB (not needed for `build` or `test`)")

    sec = secrets_status(SECRETS_PATH)
    if not sec["exists"]:
        print_warn("secrets.h not created yet (run `python run.py config` or `python run.py setup`)")
    elif not sec["ready"]:
        missing = ", ".join(sec["missing_required"])
        print_warn(f"secrets.h exists, placeholders remaining: {missing}")
    else:
        print_ok("secrets.h configured with Wi-Fi and Gmail credentials")

    print()
    if missing_critical:
        print("Status: action needed. Install missing prerequisites or run `python run.py setup`.")
        return 1
    print("Status: ready to build and flash.")
    return 0
