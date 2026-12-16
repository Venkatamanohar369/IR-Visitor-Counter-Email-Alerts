"""Manage src/nodemcu_esp8266/secrets.h configuration."""

from __future__ import annotations

import argparse
import getpass
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from .common import (
    SECRETS_EXAMPLE_PATH,
    SECRETS_PATH,
    print_err,
    print_header,
    print_ok,
    print_step,
    print_warn,
    prompt_text,
    prompt_yes_no,
)

DEFINE_RE = re.compile(r'^\s*#define\s+([A-Z0-9_]+)\s+"((?:[^"\\]|\\.)*)"')


@dataclass(frozen=True)
class SecretField:
    """Metadata for one configurable #define field in secrets.h."""

    key: str
    label: str
    default_placeholder: str
    required: bool = True
    secret: bool = False


SECRET_FIELDS: tuple[SecretField, ...] = (
    SecretField("WIFI_SSID_1", "Wi-Fi SSID (2.4 GHz)", "<YOUR_WIFI_SSID>", required=True),
    SecretField(
        "WIFI_PASSWORD_1",
        "Wi-Fi Password",
        "<YOUR_WIFI_PASSWORD>",
        required=True,
        secret=True,
    ),
    SecretField(
        "SENDER_EMAIL",
        "Sender Gmail address",
        "<YOUR_SENDER_EMAIL@gmail.com>",
        required=True,
    ),
    SecretField(
        "SENDER_APP_PASS",
        "Gmail 16-char App Password",
        "<YOUR_16_CHAR_APP_PASSWORD>",
        required=True,
        secret=True,
    ),
    SecretField(
        "RECIPIENT_EMAIL",
        "Recipient email address",
        "<YOUR_RECIPIENT_EMAIL@gmail.com>",
        required=True,
    ),
    SecretField(
        "THINGSPEAK_WRITE_API_KEY",
        "ThingSpeak Write API Key (optional)",
        "<YOUR_THINGSPEAK_WRITE_API_KEY>",
        required=False,
        secret=True,
    ),
    SecretField(
        "THINGSPEAK_CHANNEL_ID",
        "ThingSpeak Channel ID (optional, for `open`)",
        "<YOUR_THINGSPEAK_CHANNEL_ID>",
        required=False,
    ),
)


def is_placeholder(value: Optional[str]) -> bool:
    """Return True when a secret value is missing or still uses <...> placeholder."""
    if value is None:
        return True
    stripped = value.strip()
    return not stripped or stripped.startswith("<")


def unescape_c_string(raw: str) -> str:
    """Decode basic C string literal escapes."""
    return (
        raw.replace(r"\"", '"')
        .replace(r"\n", "\n")
        .replace(r"\t", "\t")
        .replace(r"\\", "\\")
    )


def escape_c_string(value: str) -> str:
    """Escape a string safely for a C #define "..." literal."""
    return value.replace("\\", "\\\\").replace('"', r"\"")


def read_secrets_file(path: Optional[Path] = None) -> Dict[str, str]:
    """Parse string #define values from a secrets header file."""
    target = path or SECRETS_PATH
    if not target.is_file():
        return {}
    values: Dict[str, str] = {}
    for line in target.read_text(encoding="utf-8", errors="replace").splitlines():
        match = DEFINE_RE.match(line)
        if match:
            values[match.group(1)] = unescape_c_string(match.group(2))
    return values


def ensure_secrets_from_example(
    secrets_path: Optional[Path] = None,
    example_path: Optional[Path] = None,
    *,
    overwrite: bool = False,
) -> bool:
    """Copy secrets.example.h to secrets.h when missing (or when overwrite=True).

    Returns True if the file was created or overwritten.
    """
    target_secrets = secrets_path or SECRETS_PATH
    target_example = example_path or SECRETS_EXAMPLE_PATH
    if not target_example.is_file():
        raise FileNotFoundError(f"Template not found: {target_example}")
    if target_secrets.exists() and not overwrite:
        return False
    target_secrets.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(target_example, target_secrets)
    return True


def mask_value(value: Optional[str], *, secret: bool = False) -> str:
    """Format a secret value safely for terminal display."""
    if is_placeholder(value):
        return "<not set>"
    assert value is not None
    if not secret:
        return value
    if len(value) <= 4:
        return "*" * len(value)
    return f"{value[:2]}{'*' * (len(value) - 4)}{value[-2:]}"


def render_secrets_header(values: Dict[str, str]) -> str:
    """Render a clean secrets.h header preserving placeholders for unset fields."""
    resolved = {
        field.key: values.get(field.key) or field.default_placeholder
        for field in SECRET_FIELDS
    }
    return "\n".join(
        [
            "// Local device credentials (ignored by git; generated via `python run.py config`).",
            "// Keep secrets.h private and never commit real credentials.",
            "",
            "#ifndef SECRETS_H",
            "#define SECRETS_H",
            "",
            "// ---- Wi-Fi (2.4 GHz only, the ESP8266 cannot join 5 GHz) ----",
            f'#define WIFI_SSID_1              "{escape_c_string(resolved["WIFI_SSID_1"])}"',
            f'#define WIFI_PASSWORD_1          "{escape_c_string(resolved["WIFI_PASSWORD_1"])}"',
            "",
            "// ---- Gmail (use a 16-char App Password, not your account password) ----",
            f'#define SENDER_EMAIL             "{escape_c_string(resolved["SENDER_EMAIL"])}"',
            f'#define SENDER_APP_PASS          "{escape_c_string(resolved["SENDER_APP_PASS"])}"',
            f'#define RECIPIENT_EMAIL          "{escape_c_string(resolved["RECIPIENT_EMAIL"])}"',
            "",
            "// ---- ThingSpeak (optional) ----",
            f'#define THINGSPEAK_WRITE_API_KEY "{escape_c_string(resolved["THINGSPEAK_WRITE_API_KEY"])}"',
            f'#define THINGSPEAK_CHANNEL_ID    "{escape_c_string(resolved["THINGSPEAK_CHANNEL_ID"])}"',
            "",
            "// ---- Optional tuning ----",
            "// #define EMAIL_MIN_INTERVAL_MS 10000UL",
            "",
            "#endif // SECRETS_H",
            "",
        ]
    )


def write_secrets_file(values: Dict[str, str], path: Optional[Path] = None) -> None:
    """Write secrets.h atomically."""
    target = path or SECRETS_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_secrets_header(values), encoding="utf-8")


def secrets_status(path: Optional[Path] = None) -> Dict[str, object]:
    """Inspect secrets.h and report missing required/optional values."""
    target = path or SECRETS_PATH
    exists = target.is_file()
    values = read_secrets_file(target) if exists else {}
    missing_required: List[str] = [
        f.key for f in SECRET_FIELDS if f.required and is_placeholder(values.get(f.key))
    ]
    configured_optional: List[str] = [
        f.key for f in SECRET_FIELDS if not f.required and not is_placeholder(values.get(f.key))
    ]
    return {
        "exists": exists,
        "values": values,
        "missing_required": missing_required,
        "configured_optional": configured_optional,
        "ready": exists and not missing_required,
    }


def show_config(path: Optional[Path] = None) -> int:
    """Display the current secrets.h configuration with secrets masked."""
    target = path or SECRETS_PATH
    print_header("Device Configuration")
    if not target.is_file():
        print_warn(f"{target} does not exist yet.")
        print("Run `python run.py config` or `python run.py setup` to create it.")
        return 1

    values = read_secrets_file(target)
    for field in SECRET_FIELDS:
        val = values.get(field.key, field.default_placeholder)
        display = mask_value(val, secret=field.secret)
        tag = "required" if field.required else "optional"
        print(f"  {field.key:<25} = {display}  ({tag})")
    return 0


def _prompt_secret_field(field: SecretField, current: str, default_override: str = "") -> str:
    """Prompt for one field in interactive config mode."""
    existing_set = not is_placeholder(current)
    fallback = default_override if default_override else (current if existing_set else "")
    if field.secret:
        hint = f" [keep {mask_value(fallback, secret=True)}]" if fallback else " [leave blank to skip]"
        entered = getpass.getpass(f"{field.label}{hint}: ").strip()
        if not entered:
            return fallback if fallback else field.default_placeholder
        if field.key == "SENDER_APP_PASS":
            return entered.replace(" ", "")
        return entered

    entered = prompt_text(field.label, default=fallback)
    return entered if entered else field.default_placeholder


def run_config(args: argparse.Namespace, path: Optional[Path] = None) -> int:
    """Execute the `config` subcommand."""
    target = path or SECRETS_PATH
    if getattr(args, "show", False):
        return show_config(target)

    if getattr(args, "reset", False):
        if target.exists() and not getattr(args, "yes", False):
            if not prompt_yes_no(f"Overwrite {target.name} with template defaults?", default=False):
                print("Cancelled.")
                return 0
        ensure_secrets_from_example(target, overwrite=True)
        print_ok(f"Reset {target} from {SECRETS_EXAMPLE_PATH.name}")
        return 0

    existing = read_secrets_file(target) if target.is_file() else read_secrets_file(SECRETS_EXAMPLE_PATH)
    cli_updates = {
        "WIFI_SSID_1": getattr(args, "ssid", None),
        "WIFI_PASSWORD_1": getattr(args, "wifi_password", None),
        "SENDER_EMAIL": getattr(args, "sender_email", None),
        "SENDER_APP_PASS": getattr(args, "app_password", None),
        "RECIPIENT_EMAIL": getattr(args, "recipient_email", None),
        "THINGSPEAK_WRITE_API_KEY": getattr(args, "thingspeak_key", None),
        "THINGSPEAK_CHANNEL_ID": getattr(args, "thingspeak_channel", None),
    }
    provided_cli = {k: v for k, v in cli_updates.items() if v is not None}

    if provided_cli:
        merged = dict(existing)
        for key, value in provided_cli.items():
            if key == "SENDER_APP_PASS":
                value = value.replace(" ", "")
            merged[key] = value
        write_secrets_file(merged, target)
        print_ok(f"Updated {target}")
        return 0

    print_header("Configure Wi-Fi, Gmail & ThingSpeak")
    print(f"Writing to: {target}")
    print("Press Enter to keep an existing value, or leave optional fields blank.\n")

    updated: Dict[str, str] = {}
    for field in SECRET_FIELDS:
        current = existing.get(field.key, field.default_placeholder)
        default_override = ""
        if field.key == "RECIPIENT_EMAIL" and is_placeholder(current):
            sender = updated.get("SENDER_EMAIL", "")
            if not is_placeholder(sender):
                default_override = sender
        updated[field.key] = _prompt_secret_field(field, current, default_override=default_override)

    write_secrets_file(updated, target)
    print_step("Saved configuration")
    status = secrets_status(target)
    if status["ready"]:
        print_ok("All required Wi-Fi and Gmail fields are configured.")
    else:
        missing = ", ".join(status["missing_required"])
        print_warn(f"Still using placeholders for: {missing}")
    return 0
