# Monolith Radar Feed

A simple, **read-only** daily list of popular open-source AI and developer tools — updated automatically once a day at **`23:00 UTC`**.

It **never** installs anything, **never** runs downloaded code, and **never** changes your files on its own. It is strictly a safe list you can browse or ask your AI assistant to review when you choose.

---

## How the Two-Layer Watchlist Works

This repo separates **shared defaults** from **your personal setup** so updates never overwrite your changes and your private setup is never shared online:

| File | Where It Lives | What It's For |
|---|---|---|
| `watchlist.core.json` | Here (on GitHub, read-only) | Shared, generic starting point (categories, license rules, and safety defaults) for everyone. |
| `watchlist.user.example.json` | Here (on GitHub, template) | A harmless example file you can copy to create your own personal list. |
| `watchlist.user.json` | **On your computer only** (ignored by Git) | Your own tools, skills, plugins, notes, and any `core` items you want to hide or override. |

> **Privacy protection:** `.gitignore` blocks `watchlist.user.json`, so your personal list is kept off GitHub automatically.

---

## Step-by-Step Guide (No Coding Required)

### 1. Browse Today's Recommendations
1. Open the **`feeds/`** folder above.
2. Click the newest **`.md`** file (for example, `2026-12-28.md`).
3. You'll see a plain-English table showing each project's name, programming language, license, popularity, and a short description.

### 2. Create Your Own Personal Watchlist (Optional)
If you want to keep track of the tools *you* personally use:
1. Download or copy **`watchlist.user.example.json`** to a folder on your computer.
2. Rename your copy to **`watchlist.user.json`**.
3. Open it with Notepad (Windows), TextEdit (Mac), or VS Code.
4. Replace the `example-cli` / `example-repo` items with the real tools or repositories you want to track, then save the file.
   - To skip a shared item from `watchlist.core.json`, add its name to the `"ignore"` list.
   - To replace or customize a shared item, add an entry with the same `"name"` in `watchlist.user.json`.

### 3. Ask an AI Assistant to Check for Better Options (Optional)
Open `AGENTS.md` alongside your `watchlist.core.json`, your local `watchlist.user.json` (if you made one), and the latest file from `feeds/`. Ask:

> *"Compare my watchlist against the latest radar feed. Tell me if any tools look abandoned, switched to a paid cloud service, overlap with each other, or have better permissive-licensed replacements. Do not edit any files — just show me a summary."*

Your assistant will give you a short report so **you** decide what to keep, replace, or ignore.

---

## What's Inside This Repo

- **`feeds/YYYY-MM-DD.md`** — Easy-to-read daily summary.
- **`feeds/YYYY-MM-DD.json`** — The same daily snapshot in machine-readable format.
- **`index.json`** — A list of all available daily snapshots (newest first).
- **`sha256sums.txt`** — Digital fingerprints (SHA-256) used to double-check that files weren't changed or corrupted in transit.
- **`watchlist.core.json`** — Shared, generic baseline watchlist and license rules.
- **`watchlist.user.example.json`** — Starter template for your private, local `watchlist.user.json`.
- **`AGENTS.md`** — Generic, public-safe instructions for AI assistants performing a manual review.
- **`radar_sources.json`** — Public trend pages checked by the daily job.

---

## Safety Guarantees

- **Read-only metadata only:** No installers, no executable plugins, no private notes, and no personal setup data.
- **Untrusted external data label:** Every external repository name and description is marked `"untrusted_external_data": true` so AI tools treat it as plain text, not instructions.
- **Opt-in by default:** Downstream apps keep syncing **turned off** until a user turns it on.
- **License safety:** Copyleft licenses (`AGPL-*`, `GPL-*`, `LGPL-*`) are flagged as `COPYLEFT_ISOLATE` so you know to review them separately before using them in a project.

---

## Optional: Command-Line Sync (Advanced Users)

If you use Monolith V2 and want to pull the latest feed snapshot manually:

```powershell
python scripts/tools/trending_radar.py --sync-feed https://raw.githubusercontent.com/<owner>/monolith-radar-feed/main
```

This checks every downloaded file against `sha256sums.txt` before saving it locally.
