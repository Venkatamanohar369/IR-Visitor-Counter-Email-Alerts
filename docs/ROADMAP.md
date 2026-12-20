# Roadmap

This roadmap tracks practical, high-impact improvements for **IR Visitor Counter with Email Alerts**. Pull requests are welcome for any item below — check [CONTRIBUTING.md](../CONTRIBUTING.md) or open an issue to coordinate before starting larger changes.

## Good First Issues (Documentation & Wiring)

- [ ] **Circuit schematic diagram:** Create a clean KiCad or Fritzing schematic (`.kicad_sch` / `.svg` / `.png`) matching the pinout in [wiring.md](wiring.md) and embed it in the README.
- [ ] **PCB UART level-shifter check:** Document whether the original carrier PCB included voltage division on the Uno TX → NodeMCU RX line (noted in [hardware-notes.md](hardware-notes.md)).
- [ ] **3D-printable enclosure:** Add optional STL/STEP files and mounting dimensions for the 2x IR sensors, 16x2 LCD, Uno, and NodeMCU.
- [ ] **FAQ & calibration guide:** Expand troubleshooting with photos/tips for bright sunlight interference on LM393 IR sensors.

## Tooling & Testing

- [ ] **Expose `EMAIL_MIN_INTERVAL_MS` in `run.py config`:** Let users customize the email batching interval from the CLI wizard instead of manually uncommenting it in `secrets.h`.
- [ ] **Host-side C++ unit tests for the Uno FSM:** Extract the debouncing and direction state machine into a small testable header so edge cases (bounce, timeout, simultaneous block, zero-floor exit) can run in CI without hardware.
- [ ] **Lint / type check job in CI:** Add lightweight `ruff` or `py_compile` / `mypy` verification to `.github/workflows/build.yml`.

## Firmware & Connectivity Features

- [ ] **Persistent count across power loss:** Store `visitorCount` in Arduino Uno EEPROM (with wear-leveling) or NodeMCU LittleFS/EEPROM so reboots preserve occupancy.
- [ ] **Optional reset button / endpoint:** Add a physical reset button on the Uno and/or a protected reset option for clearing the daily count.
- [ ] **Additional notification backends:** Support optional MQTT (for Home Assistant auto-discovery), Telegram Bot, or Discord webhook alerts alongside Gmail SMTP.
- [ ] **Daily summary email mode:** Offer a scheduled digest (total entries, exits, peak count) in addition to per-event alerts.
- [ ] **Web dashboard polish:** Add entry/exit totals, live uptime formatting, and a dark/light toggle to the ESP8266 status page while keeping flash/RAM usage small.
- [ ] **ESP32 port:** Document or add an optional single-board ESP32 build target that combines IR sensing, LCD, and Wi-Fi alerts.

## Showcase & Discoverability

- [ ] **GitHub Pages documentation site:** Publish a lightweight static showcase site with interactive wiring reference, SEO meta tags (`og:*`, `twitter:*`, canonical URL), `robots.txt`, and `sitemap.xml` once a public site is desired.

---

Have an idea not listed here? Open a [Feature Request](https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts/issues/new?template=feature_request.yml)!
