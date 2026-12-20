# Security Policy

## Supported Versions

Security fixes are applied directly to the `main` branch.

| Branch / Version | Supported |
| :--- | :--- |
| `main` (latest) | Yes |
| Older commits | No |

## Reporting a Vulnerability

If you discover a security issue (for example, credential exposure, unsafe parsing in the NodeMCU serial/web handler, or command-injection risks in `scripts/`), please **do not** disclose it in a public issue before it is reviewed.

Instead, report it privately via GitHub's Security Advisories tab:
- Go to **Security → Report a vulnerability** on [Venkatamanohar369/IR-Visitor-Counter-Email-Alerts](https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts/security/advisories).

Please include:
1. Affected file(s) and line numbers.
2. Steps to reproduce or a minimal proof of concept.
3. Potential impact and any suggested remediation.

The maintainer will acknowledge your report as soon as possible and coordinate a fix before public disclosure.

## Credential & Hardware Safety Guidelines

- **Never commit `secrets.h`:** Real Wi-Fi passwords, Gmail App Passwords, and ThingSpeak Write API keys belong only in `src/nodemcu_esp8266/secrets.h`, which is listed in `.gitignore`.
- **Use Gmail App Passwords:** Do not use your primary Google account password. Create a dedicated 16-character App Password under *Google Account → Security → 2-Step Verification → App passwords*.
- **Rotate historical prototype credentials:** As noted in [docs/hardware-notes.md](docs/hardware-notes.md), credentials from the very first prototype revision should be treated as compromised and rotated (Wi-Fi password, Gmail App Password, and ThingSpeak API key).
- **Local web dashboard exposure:** The ESP8266 dashboard (`http://visitor-counter.local/` and `/status.json`) serves unauthenticated status data on your local LAN over HTTP. Do **not** port-forward it directly to the public internet without placing it behind a VPN or authenticated reverse proxy.
- **Electrical protection:** Always use the 1kΩ / 2kΩ voltage divider on the Arduino Uno TX (5 V) → NodeMCU RX (3.3 V) line as documented in [docs/wiring.md](docs/wiring.md).
