# Ionut Systems — Static Hub & Automation

Central static hub and automated CSV-to-HTML/JSON generator built for **Ionut Systems** (`ionut-systems.github.io`), with zero external runtime dependencies.

## Live Hub
- **Web interface:** [https://ionut-systems.github.io](https://ionut-systems.github.io)
- **Source data:** `offers.csv`
- **Generator script:** `buil_hub.py`
- **Generated outputs:** `index.html`, `feed_ready.json`

## How It Works
1. Edit `offers.csv` (or update `buil_hub.py`) on the `main` branch.
2. GitHub Actions (`.github/workflows/build.yml`) runs `python buil_hub.py` automatically.
3. Updated `index.html` and `feed_ready.json` are committed back to `main` and published via GitHub Pages.

## Scope & Transparency
- Pragmatic overview of software utilities, Python data pipelines, and automation tools tested in real conditions.
- Explicit focus on concrete use cases as well as technical constraints and operational limits.
- Any affiliate or referral links, where present, carry no extra cost to the user.
