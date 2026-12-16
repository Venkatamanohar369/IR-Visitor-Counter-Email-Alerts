"""Arduino CLI discovery, setup, sketch compilation, and flashing."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from .common import (
    ESP8266_BOARD_URL,
    NODEMCU_DIR,
    NODEMCU_FQBN,
    REQUIRED_CORES,
    REQUIRED_LIBS,
    SECRETS_EXAMPLE_PATH,
    SECRETS_PATH,
    UNO_DIR,
    UNO_FQBN,
    print_err,
    print_header,
    print_ok,
    print_step,
    print_warn,
    run_cmd,
)
from .config import ensure_secrets_from_example, secrets_status


def find_arduino_cli() -> Optional[str]:
    """Return path to arduino-cli, checking PATH and Arduino IDE's bundle."""
    on_path = shutil.which("arduino-cli")
    if on_path:
        return on_path

    if os.name == "nt":
        candidates = [
            Path(os.environ.get("LOCALAPPDATA", ""))
            / "Programs"
            / "Arduino IDE"
            / "resources"
            / "app"
            / "lib"
            / "backend"
            / "resources"
            / "arduino-cli.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
            / "Arduino IDE"
            / "resources"
            / "app"
            / "lib"
            / "backend"
            / "resources"
            / "arduino-cli.exe",
        ]
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
    return None


def print_arduino_cli_install_help() -> None:
    """Print concise platform-specific arduino-cli install instructions."""
    print_err("arduino-cli was not found.")
    print("Install it and try again:")
    print("  Windows:  winget install ArduinoSA.CLI")
    print("  macOS:    brew install arduino-cli")
    print(
        "  Linux:    curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | sh"
    )
    print("  Docs:     https://arduino.github.io/arduino-cli/latest/installation/")


def parse_board_list_json(raw: str) -> List[Dict[str, str]]:
    """Parse `arduino-cli board list --format json` across 0.x and 1.x schemas."""
    if not raw.strip():
        return []
    try:
        data: Any = json.loads(raw)
    except json.JSONDecodeError:
        return []

    entries = data.get("detected_ports", []) if isinstance(data, dict) else data
    if not isinstance(entries, list):
        return []

    ports: List[Dict[str, str]] = []
    for item in entries:
        if not isinstance(item, dict):
            continue
        port_info = item.get("port", item)
        address = str(port_info.get("address") or item.get("address") or "").strip()
        if not address:
            continue
        protocol = str(port_info.get("protocol") or item.get("protocol") or "").strip()
        boards = item.get("matching_boards") or item.get("boards") or []
        fqbn = ""
        board_name = ""
        if isinstance(boards, list) and boards and isinstance(boards[0], dict):
            fqbn = str(boards[0].get("fqbn") or "").strip()
            board_name = str(boards[0].get("name") or "").strip()
        ports.append(
            {
                "port": address,
                "protocol": protocol,
                "fqbn": fqbn,
                "board_name": board_name,
            }
        )
    return ports


def parse_board_list_text(raw: str) -> List[Dict[str, str]]:
    """Fallback parser for plain-text `arduino-cli board list` output."""
    ports: List[Dict[str, str]] = []
    for line in raw.splitlines()[1:]:
        parts = line.split()
        if not parts:
            continue
        addr = parts[0]
        if addr.startswith("/") or addr.upper().startswith("COM"):
            fqbn = next((token for token in parts[1:] if token.count(":") == 2), "")
            ports.append({"port": addr, "protocol": "serial", "fqbn": fqbn, "board_name": ""})
    return ports


def discover_ports(cli: str) -> List[Dict[str, str]]:
    """Return connected boards/serial ports reported by arduino-cli."""
    res = run_cmd([cli, "board", "list", "--format", "json"], capture=True)
    if res.returncode == 0:
        parsed = parse_board_list_json(res.stdout)
        if parsed:
            return parsed

    res_txt = run_cmd([cli, "board", "list"], capture=True)
    if res_txt.returncode == 0:
        return parse_board_list_text(res_txt.stdout)
    return []


def select_port(
    cli: str,
    target: str,
    requested_port: Optional[str],
    *,
    interactive: bool = False,
) -> Optional[str]:
    """Resolve serial port explicitly or via connected board auto-detection."""
    if requested_port:
        return requested_port

    ports = [
        p
        for p in discover_ports(cli)
        if p["protocol"] in ("", "serial")
        and (p["port"].startswith("/") or p["port"].upper().startswith("COM"))
    ]
    if not ports:
        print_err("No connected board found.")
        print(f"Plug in your {target} via USB, or pass the port explicitly: python run.py flash {target} COM3")
        return None

    target_fqbn = UNO_FQBN if target == "uno" else NODEMCU_FQBN
    exact = [p for p in ports if p["fqbn"] == target_fqbn]
    candidates = exact if len(exact) == 1 else ports

    if len(candidates) == 1:
        chosen = candidates[0]
        label = f" ({chosen['board_name']})" if chosen["board_name"] else ""
        print_step(f"Auto-selected port {chosen['port']}{label}")
        return chosen["port"]

    print("Multiple serial ports detected:")
    for idx, p in enumerate(candidates, start=1):
        extra = f" - {p['board_name']} ({p['fqbn']})" if p["board_name"] or p["fqbn"] else ""
        print(f"  {idx}. {p['port']}{extra}")

    if interactive:
        raw = input("Choose port number (or enter port name directly): ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(candidates):
            return candidates[int(raw) - 1]["port"]
        if raw:
            return raw

    print(f"Pass the port explicitly, e.g.: python run.py flash {target} {candidates[0]['port']}")
    return None


def _compile_nodemcu_with_template(cli: str) -> int:
    """Compile NodeMCU sketch in a temp directory using secrets.example.h."""
    print_warn("secrets.h not found; compiling NodeMCU sketch against secrets.example.h.")
    with tempfile.TemporaryDirectory(prefix="visitor-counter-build-") as tmp_dir:
        sketch_dir = Path(tmp_dir) / "nodemcu_esp8266"
        sketch_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(NODEMCU_DIR / "nodemcu_esp8266.ino", sketch_dir / "nodemcu_esp8266.ino")
        shutil.copy2(SECRETS_EXAMPLE_PATH, sketch_dir / "secrets.h")
        res = run_cmd([cli, "compile", "--fqbn", NODEMCU_FQBN, str(sketch_dir)])
        return res.returncode


def run_setup(args: argparse.Namespace) -> int:
    """Install Arduino cores/libraries and initialize secrets.h."""
    print_header("Project Setup")
    secrets_only = getattr(args, "secrets_only", False)

    if not secrets_only:
        cli = find_arduino_cli()
        if not cli:
            print_arduino_cli_install_help()
            return 1

        print_step(f"Using arduino-cli: {cli}")
        run_cmd([cli, "config", "init", "--overwrite"], capture=True)
        run_cmd(
            [cli, "config", "add", "board_manager.additional_urls", ESP8266_BOARD_URL],
            capture=True,
        )

        steps = [
            ("Updating board package index", [cli, "core", "update-index"]),
            ("Installing Arduino AVR core (Uno)", [cli, "core", "install", REQUIRED_CORES[0]]),
            ("Installing ESP8266 core (NodeMCU)", [cli, "core", "install", REQUIRED_CORES[1]]),
        ]
        for lib in REQUIRED_LIBS:
            steps.append((f"Installing library: {lib}", [cli, "lib", "install", lib]))

        for title, cmd in steps:
            print_step(title)
            res = run_cmd(cmd)
            if res.returncode != 0:
                print_err(f"Command failed: {' '.join(cmd)}")
                return res.returncode

    created = ensure_secrets_from_example(SECRETS_PATH, SECRETS_EXAMPLE_PATH, overwrite=False)
    if created:
        print_ok(f"Created {SECRETS_PATH} from template")
    else:
        print_ok(f"{SECRETS_PATH} already exists (kept untouched)")

    print("\nNext steps:")
    print("  1. python run.py config          # fill in Wi-Fi, Gmail App Password, ThingSpeak")
    print("  2. python run.py build           # verify both sketches compile")
    print("  3. python run.py flash uno       # upload Uno sketch (unplug D1 TX wire first)")
    print("  4. python run.py flash nodemcu   # upload NodeMCU sketch (unplug RX wire first)")
    return 0


def run_build(args: argparse.Namespace) -> int:
    """Compile Arduino Uno and/or NodeMCU sketches."""
    target = getattr(args, "target", "all") or "all"
    print_header(f"Building Sketches ({target})")

    cli = find_arduino_cli()
    if not cli:
        print_arduino_cli_install_help()
        return 1

    if target in ("all", "uno"):
        print_step("Compiling Arduino Uno sketch")
        res = run_cmd([cli, "compile", "--fqbn", UNO_FQBN, str(UNO_DIR)])
        if res.returncode != 0:
            print_err("Arduino Uno build failed.")
            return res.returncode
        print_ok("Arduino Uno sketch compiled")

    if target in ("all", "nodemcu"):
        print_step("Compiling NodeMCU ESP8266 sketch")
        if SECRETS_PATH.is_file():
            res = run_cmd([cli, "compile", "--fqbn", NODEMCU_FQBN, str(NODEMCU_DIR)])
            rc = res.returncode
        else:
            rc = _compile_nodemcu_with_template(cli)
        if rc != 0:
            print_err("NodeMCU ESP8266 build failed.")
            return rc
        print_ok("NodeMCU ESP8266 sketch compiled")

    return 0


def run_flash(args: argparse.Namespace) -> int:
    """Compile and upload a sketch to the target board."""
    target = args.target
    requested_port = getattr(args, "port_flag", None) or getattr(args, "port", None)
    interactive = getattr(args, "interactive", False)
    print_header(f"Flashing {target.upper()}")

    cli = find_arduino_cli()
    if not cli:
        print_arduino_cli_install_help()
        return 1

    if target == "nodemcu":
        status = secrets_status(SECRETS_PATH)
        if not status["exists"]:
            print_err(f"Missing {SECRETS_PATH}.")
            print("Run `python run.py config` (or `python run.py setup`) before flashing NodeMCU.")
            return 1
        if not status["ready"]:
            missing = ", ".join(status["missing_required"])
            print_warn(f"secrets.h still has placeholder(s): {missing}")
            print_warn("NodeMCU will flash, but Wi-Fi/email will stay disabled until configured.")

    port = select_port(cli, target, requested_port, interactive=interactive)
    if not port:
        return 1

    if target == "uno":
        print_warn("Hardware reminder: unplug the wire on Uno pin D1 (TX) before uploading.")
        fqbn, sketch_dir = UNO_FQBN, UNO_DIR
    else:
        print_warn("Hardware reminder: unplug the wire on NodeMCU RX before uploading.")
        fqbn, sketch_dir = NODEMCU_FQBN, NODEMCU_DIR

    print_step(f"Compiling {target} sketch")
    comp = run_cmd([cli, "compile", "--fqbn", fqbn, str(sketch_dir)])
    if comp.returncode != 0:
        print_err("Compilation failed; upload aborted.")
        return comp.returncode

    print_step(f"Uploading to {port}")
    up = run_cmd([cli, "upload", "-p", port, "--fqbn", fqbn, str(sketch_dir)])
    if up.returncode != 0:
        print_err(f"Upload to {port} failed. Check USB cable, port, and TX/RX disconnection.")
        return up.returncode

    print_ok(f"Successfully flashed {target} on {port}")
    return 0
