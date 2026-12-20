# Contributing

Thank you for your interest in improving **IR Visitor Counter with Email Alerts**! Whether you are fixing a typo, creating a schematic diagram, improving firmware reliability, or adding a new notification channel, contributions are welcome.

## Ways to Contribute

- **Documentation & hardware guides:** Add a KiCad/Fritzing schematic, improve photos, or clarify wiring steps in `docs/wiring.md`.
- **Firmware improvements:** Refine the Arduino Uno state machine (`src/arduino_uno/`) or NodeMCU features (`src/nodemcu_esp8266/`).
- **CLI & tooling:** Enhance `run.py` and modules under `scripts/` (keep them **Python 3.8+ standard library only**).
- **Tests:** Expand unit tests under `tests/` or add host-side tests for sketch logic.
- **Ideas:** Browse [docs/ROADMAP.md](docs/ROADMAP.md) for scoped, welcoming tasks.

## Getting Started

1. Fork the repository and create a feature branch from `main`:
   ```bash
   git checkout -b feat/short-description
   ```
2. Verify your environment:
   ```bash
   python run.py doctor
   ```
3. Make your changes cleanly and minimally.

## Local Checks Before Opening a PR

Run the automated checks that match CI (`.github/workflows/build.yml`):

```bash
# 1. Automated Python unit tests (no arduino-cli required)
python run.py test

# 2. Compile both Arduino Uno and NodeMCU sketches (requires arduino-cli)
python run.py build
```

If you do not have `arduino-cli` installed locally, note that in your PR description — GitHub Actions CI will compile both sketches automatically when your PR opens.

## Coding & Safety Guidelines

- **Never commit secrets:** Keep Wi-Fi passwords, Gmail App Passwords, and ThingSpeak keys strictly inside `src/nodemcu_esp8266/secrets.h` (which is gitignored). Update `secrets.example.h` only with `<PLACEHOLDER>` values.
- **Hardware safety:** Do not remove warnings about the **5 V → 3.3 V voltage divider** between Arduino Uno TX (`D1`) and NodeMCU RX, or about disconnecting the UART line during USB uploads.
- **Keep `run.py` stdlib-only:** Do not introduce third-party Python dependencies without discussing it in an issue first.
- **Line endings:** Follow `.gitattributes` (`LF` for `.py` and `.sh`, `CRLF` for `.bat`).
- **Consistency tests:** `tests/test_repo_consistency.py` validates key `README.md` sections and ensures no references to removed legacy scripts creep back into docs or sketches.

## Commit Style & Pull Requests

- Use clear, atomic [Conventional Commits](https://www.conventionalcommits.org/) (e.g., `docs: ...`, `feat: ...`, `fix: ...`, `test: ...`, `chore: ...`).
- Keep each pull request focused on a single logical change.
- Fill out the PR checklist and explain how you tested your change (hardware test, `python run.py test`, `python run.py build`).

## Questions or Hardware Help

Open an issue using the [issue templates](https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts/issues/new/choose) if you need help wiring the boards or want to discuss an idea before coding.
