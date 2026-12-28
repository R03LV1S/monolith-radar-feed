# monolith-radar-feed

Public, read-only, plain-text daily open-source discovery feed generated automatically at **`23:00 UTC`** via GitHub Actions (`$0` hosting, zero binary database bloat).

## Contents
- `feeds/YYYY-MM-DD.json` — machine-readable daily snapshot (Trendshift + GitHub Trending).
- `feeds/YYYY-MM-DD.md` — human-readable summary.
- `index.json` — rolling index of available daily snapshots.
- `sha256sums.txt` — SHA-256 integrity manifest covering `index.json` and `feeds/*.{json,md}`.
- `AGENTS.md` — sanitized universal audit guide (read-only checks for stale repos, cloud pivots, overlap, and license drift).
- `watchlist.json` — sanitized metadata watchlist (`monolith.radar.watchlist/1`) with tracked tools, replacement history, and repository statuses (zero local paths or credentials).

## Safety Contract
- All external repository names, URLs, and descriptions are tagged `"untrusted_external_data": true`.
- This repository contains **read-only discovery metadata only** — never executable plugins, never auto-install scripts, and never private user notes or local blueprints.
- Monolith V2 keeps this feed **strictly opt-in** (default-OFF outbound egress).

## Opt-In Sync (from Monolith V2)
```powershell
python scripts/tools/trending_radar.py --sync-feed https://raw.githubusercontent.com/<owner>/monolith-radar-feed/main
```
Verifies every downloaded digest against `sha256sums.txt` before inserting into your local `archive.db`.
