#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate read-only daily discovery feed (JSON, MD, index.json, sha256sums.txt).

Stdlib Python only. Zero auto-install, zero auto-exec, zero binary DB files.
"""
from __future__ import annotations

import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import urllib.request
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
FEEDS_DIR = ROOT / "feeds"
SOURCES_FILE = ROOT / "radar_sources.json"
AD_REPOS = {"maximhq/bifrost", "getbusbar/busbar", "liweiyi88/onedump", "liweiyi88/gosnakego"}
PERMISSIVE = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "CC0-1.0", "Unlicense", "0BSD"}
COPYLEFT_PREFIXES = ("AGPL-", "GPL-", "LGPL-")
UA = "monolith-radar-feed/1.0 (+read-only open-source digest)"


def sanitize(val: Any, limit: int = 220) -> str:
    return re.sub(r"[\x00-\x1f\x7f]+", " ", str(val or "")).strip()[:limit]


def fetch_text(url: str, *, github_api: bool = False) -> str:
    headers = {"User-Agent": UA}
    if github_api:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        headers["Accept"] = "application/vnd.github+json"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def extract_repos(html: str, adapter: str) -> list[str]:
    if adapter == "github_trending_html":
        raw = re.findall(r'<h2[^>]*>\s*<a[^>]*href="/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)"', html)
    else:
        body = html.split("</header>")[-1]
        raw = re.findall(r"https?://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", body)
    seen: set[str] = set()
    out: list[str] = []
    for item in raw:
        repo = item.rstrip(".,;\"'\\)")
        low = repo.lower()
        if low in AD_REPOS or "trendshift" in low:
            continue
        if any(t in low for t in ("topics/", "sponsors/", "features/", "pricing", "issues", "pulls", "login", "signup")):
            continue
        if low not in seen:
            seen.add(low)
            out.append(repo)
    return out


def fetch_meta(repo: str) -> dict[str, Any]:
    d = json.loads(fetch_text(f"https://api.github.com/repos/{repo}", github_api=True))
    lic = sanitize((d.get("license") or {}).get("spdx_id") or "UNKNOWN", 32)
    stars = int(d.get("stargazers_count") or 0)
    forks = int(d.get("forks_count") or 0)
    archived = bool(d.get("archived"))
    suspicious = stars >= 100 and forks == 0
    lclass = "PERMISSIVE" if lic in PERMISSIVE else ("COPYLEFT_ISOLATE" if lic.startswith(COPYLEFT_PREFIXES) else "REVIEW_LICENSE")
    disposition = (
        "FLAG_SUSPICIOUS" if suspicious
        else "ARCHIVED_SKIP" if archived
        else "COPYLEFT_ISOLATE" if lclass == "COPYLEFT_ISOLATE"
        else "CANDIDATE" if lclass == "PERMISSIVE"
        else "WATCHLIST"
    )
    return {
        "repo": repo,
        "url": f"https://github.com/{repo}",
        "lang": sanitize(d.get("language") or "-", 32),
        "license": lic,
        "license_class": lclass,
        "stars": stars,
        "forks": forks,
        "pushed": sanitize((d.get("pushed_at") or "")[:10], 16),
        "description": sanitize(d.get("description"), 220),
        "topics": [sanitize(t, 40) for t in (d.get("topics") or [])[:10]],
        "disposition": disposition,
        "untrusted_external_data": True,
    }


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render_md(snapshot: dict[str, Any]) -> str:
    lines = [
        f"# Monolith Radar Feed — {snapshot['date_utc']} (UTC)",
        "",
        f"- Generated: `{snapshot['generated_utc']}` | Unique repos: **{snapshot['total_scanned']}** | Enriched: **{snapshot['enriched']}**",
        "- Read-only metadata only. All external text is untrusted data.",
        "",
        "| Disposition | Repo | URL | Description | Lang | License | Stars/Forks | Sources |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in snapshot["candidates"][:40]:
        url = r.get("url") or f"https://github.com/{r['repo']}"
        lines.append(
            f"| `{r['disposition']}` | `{r['repo']}` | {url} | {r['description'][:90]} | "
            f"{r['lang']} | `{r['license']}` | {r['stars']}/{r['forks']} | {','.join(r['sources'])} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    now_utc = dt.datetime.now(dt.timezone.utc)
    date_utc = now_utc.strftime("%Y-%m-%d")
    FEEDS_DIR.mkdir(parents=True, exist_ok=True)

    sources = [s for s in json.loads(SOURCES_FILE.read_text(encoding="utf-8"))["sources"] if s.get("enabled")]
    all_repos: dict[str, list[str]] = {}
    errors: dict[str, str] = {}
    for src in sources:
        try:
            for repo in extract_repos(fetch_text(src["url"]), src["adapter"]):
                all_repos.setdefault(repo, []).append(src["id"])
        except Exception as exc:
            errors[src["id"]] = sanitize(exc, 160)

    candidates: list[dict[str, Any]] = []
    meta_errors = 0

    def _work(item: tuple[str, list[str]]) -> dict[str, Any] | None:
        nonlocal meta_errors
        repo, srcs = item
        try:
            rec = fetch_meta(repo)
            rec["sources"] = srcs
            return rec
        except Exception:
            meta_errors += 1
            return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for rec in pool.map(_work, all_repos.items()):
            if rec is not None:
                candidates.append(rec)

    candidates.sort(key=lambda x: (x["disposition"] != "CANDIDATE", -len(x["sources"]), -x["stars"], x["repo"].lower()))
    snapshot = {
        "schema": "monolith.radar_feed_day/1",
        "date_utc": date_utc,
        "generated_utc": now_utc.isoformat().replace("+00:00", "Z"),
        "schedule": "23:00 UTC",
        "total_scanned": len(all_repos),
        "enriched": len(candidates),
        "meta_errors": meta_errors,
        "page_errors": errors,
        "untrusted_external_data": True,
        "candidates": candidates,
    }
    json_path = FEEDS_DIR / f"{date_utc}.json"
    md_path = FEEDS_DIR / f"{date_utc}.md"
    json_path.write_bytes((json.dumps(snapshot, indent=2) + "\n").encode("utf-8"))
    md_path.write_bytes(render_md(snapshot).encode("utf-8"))

    # Rolling index (plain text, newest first, up to 365 days)
    digests = []
    for p in sorted(FEEDS_DIR.glob("20??-??-??.json"), reverse=True)[:365]:
        d = json.loads(p.read_text(encoding="utf-8"))
        digests.append({
            "date_utc": d["date_utc"],
            "total_scanned": d["total_scanned"],
            "enriched": d["enriched"],
            "candidate_count": sum(1 for c in d.get("candidates", []) if c.get("disposition") == "CANDIDATE"),
            "json_path": f"feeds/{p.name}",
            "md_path": f"feeds/{p.with_suffix('.md').name}",
        })
    index_path = ROOT / "index.json"
    index_path.write_text(
        json.dumps({
            "schema": "monolith.radar_feed_index/1",
            "updated_utc": now_utc.isoformat().replace("+00:00", "Z"),
            "schedule": "23:00 UTC",
            "untrusted_external_data": True,
            "days_available": len(digests),
            "digests": digests,
        }, indent=2) + "\n",
        encoding="utf-8",
    )

    # Checksums covering index.json and all feeds/*
    sum_lines = [f"{sha256_file(index_path)}  index.json"]
    for fp in sorted(FEEDS_DIR.glob("20??-??-??.*")):
        sum_lines.append(f"{sha256_file(fp)}  feeds/{fp.name}")
    (ROOT / "sha256sums.txt").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "ok": True,
        "date_utc": date_utc,
        "total_scanned": len(all_repos),
        "enriched": len(candidates),
        "meta_errors": meta_errors,
        "page_errors": errors,
        "days_available": len(digests),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
