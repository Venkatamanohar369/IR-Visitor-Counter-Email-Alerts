"""Command-line interface and interactive quick-start menu."""

from __future__ import annotations

import argparse
import sys
from typing import Callable, Dict, List, Optional

from .arduino import find_arduino_cli, run_build, run_flash, run_setup
from .common import ROOT_DIR, SECRETS_PATH, configure_stdio, print_header, run_cmd
from .config import run_config, secrets_status
from .device import run_open
from .doctor import run_doctor


def run_test(args: argparse.Namespace) -> int:
    """Run the automated Python unit test suite."""
    print_header("Running Automated Tests")
    cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"]
    pattern = getattr(args, "filter", None)
    if pattern:
        cmd.extend(["-k", pattern])
    res = run_cmd(cmd, cwd=ROOT_DIR)
    return res.returncode


def build_parser() -> argparse.ArgumentParser:
    """Create the root CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="run.py",
        description="Unified setup, configuration, build, flash, and monitoring CLI for the IR Visitor Counter.",
    )
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    # setup
    p_setup = sub.add_parser(
        "setup",
        help="Install Arduino cores/libraries and initialize secrets.h",
    )
    p_setup.add_argument(
        "--secrets-only",
        action="store_true",
        help="Only create secrets.h from secrets.example.h without running arduino-cli",
    )

    # config
    p_config = sub.add_parser(
        "config",
        help="Configure Wi-Fi, Gmail App Password, and optional ThingSpeak settings",
    )
    p_config.add_argument("--show", action="store_true", help="Show current configuration (masked)")
    p_config.add_argument("--reset", action="store_true", help="Reset secrets.h from secrets.example.h")
    p_config.add_argument("-y", "--yes", action="store_true", help="Skip confirmation prompt on --reset")
    p_config.add_argument("--ssid", help="2.4 GHz Wi-Fi SSID")
    p_config.add_argument("--wifi-password", help="Wi-Fi password")
    p_config.add_argument("--sender-email", help="Sender Gmail address")
    p_config.add_argument("--app-password", help="Gmail 16-char App Password")
    p_config.add_argument("--recipient-email", help="Recipient email address")
    p_config.add_argument("--thingspeak-key", help="ThingSpeak Write API key")
    p_config.add_argument("--thingspeak-channel", help="ThingSpeak Channel ID (for `open`)")

    # build (alias: check)
    p_build = sub.add_parser(
        "build",
        aliases=["check"],
        help="Compile Uno and/or NodeMCU sketches without a connected board",
    )
    p_build.add_argument(
        "target",
        nargs="?",
        default="all",
        choices=["all", "uno", "nodemcu"],
        help="Which sketch to compile (default: all)",
    )

    # flash
    p_flash = sub.add_parser(
        "flash",
        help="Compile and upload a sketch to Arduino Uno or NodeMCU",
    )
    p_flash.add_argument("target", choices=["uno", "nodemcu"], help="Target board to flash")
    p_flash.add_argument("port", nargs="?", help="Serial port (e.g. COM3 or /dev/ttyUSB0)")
    p_flash.add_argument("--port", dest="port_flag", help="Serial port override")

    # open
    p_open = sub.add_parser(
        "open",
        help="Find the running NodeMCU web interface (or ThingSpeak) and open it in a browser",
    )
    p_open.add_argument("--url", help="Explicit URL to open")
    p_open.add_argument("--host", help="Device IP or hostname (e.g. 192.168.1.42)")
    p_open.add_argument("--port", type=int, default=80, help="HTTP port on device (default: 80)")
    p_open.add_argument(
        "--thingspeak",
        action="store_true",
        help="Open configured ThingSpeak channel directly",
    )
    p_open.add_argument(
        "--no-browser",
        action="store_true",
        help="Print the resolved URL without launching a browser",
    )

    # doctor
    sub.add_parser(
        "doctor",
        help="Check Python, arduino-cli, cores, libraries, secrets.h, and connected boards",
    )

    # test
    p_test = sub.add_parser("test", help="Run the automated unit test suite")
    p_test.add_argument("-k", "--filter", help="Run only tests matching this substring/pattern")

    return parser


def dispatch(args: argparse.Namespace) -> int:
    """Route parsed CLI arguments to the appropriate command handler."""
    handlers: Dict[str, Callable[[argparse.Namespace], int]] = {
        "setup": run_setup,
        "config": run_config,
        "build": run_build,
        "check": run_build,
        "flash": run_flash,
        "open": run_open,
        "doctor": run_doctor,
        "test": run_test,
    }
    handler = handlers.get(args.command)
    if handler is None:
        return 2
    return handler(args)


def _interactive_flash(parser: argparse.ArgumentParser) -> int:
    """Prompt for board target and optional port in interactive mode."""
    print("\nWhich board do you want to flash?")
    print("  1. Arduino Uno (uno)")
    print("  2. NodeMCU ESP8266 (nodemcu)")
    print("  0. Back")
    choice = input("Select [1/2/0]: ").strip().lower()
    if choice in {"0", "b", "back", ""}:
        return 0
    target = "uno" if choice in {"1", "uno"} else "nodemcu" if choice in {"2", "nodemcu"} else ""
    if not target:
        print("Invalid selection.")
        return 1
    port = input("Serial port (leave blank to auto-detect): ").strip()
    cmd_args = ["flash", target] + ([port] if port else [])
    parsed = parser.parse_args(cmd_args)
    setattr(parsed, "interactive", True)
    return dispatch(parsed)


def _print_menu_banner() -> None:
    """Display status summary and interactive menu choices."""
    cli_found = "found" if find_arduino_cli() else "not found"
    sec = secrets_status(SECRETS_PATH)
    sec_label = "ready" if sec["ready"] else ("template only" if sec["exists"] else "missing")

    print_header("IR Visitor Counter with Email Alerts — Quick Start")
    print(f"  arduino-cli: {cli_found}  |  secrets.h: {sec_label}\n")
    print("  1. Doctor   - Check tools, cores, libraries, and connected boards")
    print("  2. Setup    - Install Arduino cores, libraries, and template secrets")
    print("  3. Config   - Set up Wi-Fi, Gmail App Password, and ThingSpeak")
    print("  4. Build    - Compile both sketches (no board required)")
    print("  5. Flash    - Compile and upload to Arduino Uno or NodeMCU")
    print("  6. Open     - Find running NodeMCU / ThingSpeak dashboard in browser")
    print("  7. Test     - Run automated unit tests")
    print("  0. Exit\n")


def run_interactive_menu(parser: argparse.ArgumentParser) -> int:
    """Show an interactive quick-start menu when invoked with no CLI arguments."""
    menu_commands: Dict[str, List[str]] = {
        "1": ["doctor"],
        "2": ["setup"],
        "3": ["config"],
        "4": ["build"],
        "6": ["open"],
        "7": ["test"],
    }

    while True:
        _print_menu_banner()
        try:
            choice = input("Choose an option [0-7]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return 0

        if choice in {"0", "q", "quit", "exit"}:
            print("Goodbye.")
            return 0

        try:
            if choice == "5":
                _interactive_flash(parser)
            elif choice in menu_commands:
                parsed = parser.parse_args(menu_commands[choice])
                dispatch(parsed)
            else:
                print(f"Unknown option: {choice!r}. Please enter a number from 0 to 7.")
        except KeyboardInterrupt:
            print("\nCancelled.")

        try:
            input("\nPress Enter to return to the menu...")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return 0


def main(argv: Optional[List[str]] = None) -> int:
    """Entrypoint for `run.py`."""
    configure_stdio()
    parser = build_parser()
    arg_list = sys.argv[1:] if argv is None else list(argv)

    if not arg_list:
        return run_interactive_menu(parser)

    args = parser.parse_args(arg_list)
    setattr(args, "interactive", False)
    return dispatch(args)
