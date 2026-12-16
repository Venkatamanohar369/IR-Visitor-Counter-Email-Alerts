"""Discover and open the running NodeMCU web interface or ThingSpeak dashboard."""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import socket
import tempfile
import urllib.error
import urllib.request
import webbrowser
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional

from .common import SECRETS_PATH, print_err, print_header, print_ok, print_step, print_warn, run_cmd
from .config import is_placeholder, read_secrets_file

CACHE_FILE = Path(tempfile.gettempdir()) / "ir_visitor_counter_device.json"
DEFAULT_MDNS_HOST = "visitor-counter.local"
IPV4_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")


def normalize_base_url(target: str, port: int = 80) -> str:
    """Normalize a host/IP/URL into an HTTP(S) base URL without trailing slash."""
    cleaned = target.strip().rstrip("/")
    if cleaned.startswith(("http://", "https://")):
        return cleaned
    if ":" in cleaned:
        return f"http://{cleaned}"
    return f"http://{cleaned}" if port == 80 else f"http://{cleaned}:{port}"


def probe_device_status(base_url: str, timeout: float = 0.8) -> Optional[Dict[str, Any]]:
    """Query `<base_url>/status.json` and return parsed JSON if it matches this device."""
    status_url = f"{base_url.rstrip('/')}/status.json"
    req = urllib.request.Request(status_url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError):
        return None

    if isinstance(payload, dict) and payload.get("app") == "visitor-counter":
        return payload
    return None


def load_cached_url() -> Optional[str]:
    """Return last successfully discovered device URL, if any."""
    if not CACHE_FILE.is_file():
        return None
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        url = data.get("url")
        return str(url) if url else None
    except (OSError, json.JSONDecodeError, ValueError):
        return None


def save_cached_url(url: str) -> None:
    """Remember last discovered device URL in temp directory."""
    try:
        CACHE_FILE.write_text(json.dumps({"url": url}), encoding="utf-8")
    except OSError:
        pass


def local_subnet_candidates(max_hosts: int = 254) -> List[str]:
    """Collect candidate local LAN IPv4 addresses from ARP table and local /24 subnet."""
    candidates: List[str] = []
    seen = set()

    def add_ip(ip_str: str) -> None:
        try:
            addr = ipaddress.IPv4Address(ip_str)
        except ipaddress.AddressValueError:
            return
        if addr.is_loopback or addr.is_multicast or addr.is_unspecified:
            return
        if str(addr).endswith((".0", ".255")):
            return
        s = str(addr)
        if s not in seen:
            seen.add(s)
            candidates.append(s)

    # Check ARP neighbor cache first (fast, already known LAN peers)
    try:
        arp = run_cmd(["arp", "-a"], capture=True)
        if arp.returncode == 0:
            for match in IPV4_RE.findall(arp.stdout):
                add_ip(match)
    except OSError:
        pass

    # Derive primary outbound local IPv4 /24 subnet without sending packets
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 80))
            local_ip = sock.getsockname()[0]
        network = ipaddress.IPv4Network(f"{local_ip}/24", strict=False)
        for host in list(network.hosts())[:max_hosts]:
            if str(host) != local_ip:
                add_ip(str(host))
    except OSError:
        pass

    return candidates


def discover_local_device(port: int = 80, timeout: float = 0.6) -> Optional[tuple[str, Dict[str, Any]]]:
    """Search cached URL, mDNS hostname, and LAN hosts for a running NodeMCU."""
    direct_urls: List[str] = []
    cached = load_cached_url()
    if cached:
        direct_urls.append(cached)
    direct_urls.append(normalize_base_url(DEFAULT_MDNS_HOST, port))

    for url in direct_urls:
        status = probe_device_status(url, timeout=max(timeout, 1.0))
        if status is not None:
            return url, status

    ips = local_subnet_candidates()
    if not ips:
        return None

    with ThreadPoolExecutor(max_workers=min(32, len(ips))) as pool:
        futures = {
            pool.submit(probe_device_status, normalize_base_url(ip, port), timeout): ip
            for ip in ips
        }
        for future in as_completed(futures):
            status = future.result()
            if status is not None:
                url = normalize_base_url(futures[future], port)
                return url, status
    return None


def thingspeak_url_from_secrets(secrets_path: Optional[Path] = None) -> Optional[str]:
    """Return configured ThingSpeak channel URL if THINGSPEAK_CHANNEL_ID is set."""
    values = read_secrets_file(secrets_path or SECRETS_PATH)
    channel_id = values.get("THINGSPEAK_CHANNEL_ID", "").strip()
    if is_placeholder(channel_id):
        return None
    return f"https://thingspeak.com/channels/{channel_id}"


def _open_in_browser(url: str, *, no_browser: bool) -> int:
    print_ok(f"Web interface: {url}")
    if no_browser:
        return 0
    opened = webbrowser.open(url)
    if not opened:
        print_warn("Could not launch a system browser automatically; open the URL above manually.")
    return 0


def run_open(args: argparse.Namespace) -> int:
    """Find the running device or ThingSpeak dashboard and open it in a browser."""
    print_header("Open Device Web Interface")
    no_browser = bool(getattr(args, "no_browser", False))
    port = int(getattr(args, "port", 80) or 80)

    explicit_url = getattr(args, "url", None)
    if explicit_url:
        url = normalize_base_url(explicit_url, port)
        status = probe_device_status(url, timeout=1.5)
        if status is not None:
            print_ok(
                f"Device online (count={status.get('count', '?')}, lastEvent={status.get('lastEvent', 'none')})"
            )
        return _open_in_browser(url, no_browser=no_browser)

    explicit_host = getattr(args, "host", None)
    if explicit_host:
        url = normalize_base_url(explicit_host, port)
        print_step(f"Checking {url}")
        status = probe_device_status(url, timeout=2.0)
        if status is None:
            print_warn(f"No /status.json response from {url}; opening URL anyway.")
        else:
            save_cached_url(url)
            print_ok(
                f"Device online (count={status.get('count', '?')}, lastEvent={status.get('lastEvent', 'none')})"
            )
        return _open_in_browser(url, no_browser=no_browser)

    if getattr(args, "thingspeak", False):
        ts_url = thingspeak_url_from_secrets()
        if not ts_url:
            print_err("THINGSPEAK_CHANNEL_ID is not set in src/nodemcu_esp8266/secrets.h.")
            print("Run `python run.py config` to set your ThingSpeak Channel ID.")
            return 1
        return _open_in_browser(ts_url, no_browser=no_browser)

    print_step(f"Searching local network for NodeMCU ({DEFAULT_MDNS_HOST} / LAN scan)...")
    found = discover_local_device(port=port)
    if found is not None:
        url, status = found
        save_cached_url(url)
        print_ok(
            f"Found NodeMCU at {url} (count={status.get('count', '?')}, lastEvent={status.get('lastEvent', 'none')})"
        )
        return _open_in_browser(url, no_browser=no_browser)

    ts_url = thingspeak_url_from_secrets()
    if ts_url:
        print_warn("NodeMCU not reachable on local Wi-Fi; falling back to ThingSpeak channel.")
        return _open_in_browser(ts_url, no_browser=no_browser)

    print_err("Could not find a running NodeMCU web interface on your local network.")
    print("Troubleshooting tips:")
    print("  1. Make sure the NodeMCU is powered on, flashed, and connected to 2.4 GHz Wi-Fi.")
    print("  2. Check its IP in Arduino Serial Monitor (9600 baud) and run:")
    print("       python run.py open --host <DEVICE_IP>")
    print("  3. Or set THINGSPEAK_CHANNEL_ID via `python run.py config` for cloud dashboard access.")
    return 1
