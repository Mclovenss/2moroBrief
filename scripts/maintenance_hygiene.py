"""Automated 14-Day Disk Hygiene & Daily Health Dashboard for The 2moroBrief.

1. Prunes intermediate folders in `runs/` and `2moroBrief Draft/` older than `keep_days`
   (default 14 days), strictly preserving `2moroBrief Final/`, `cloud_history.json`, and `logs/`.
2. Writes a clean clickable Markdown health report at `logs/daily_status.md` summarizing
   recent slot success rate, live YouTube URLs, top analytics performers, and disk savings.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pipeline


def _dir_size_bytes(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for p in path.rglob("*"):
        if p.is_file():
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return total


def prune_old_intermediates(
    keep_days: int = 14,
    dry_run: bool = False,
    target_dirs: list[Path] | None = None,
) -> dict:
    """Remove date-prefixed run/draft directories older than `keep_days`."""
    dirs = target_dirs if target_dirs is not None else [ROOT / "runs", pipeline.DRAFT_DIR]
    cutoff = datetime.now() - timedelta(days=keep_days)
    removed: list[str] = []
    freed_bytes = 0

    for base in dirs:
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir()):
            if not child.is_dir():
                continue
            try:
                mtime = datetime.fromtimestamp(child.stat().st_mtime)
            except OSError:
                continue
            if mtime < cutoff:
                sz = _dir_size_bytes(child)
                freed_bytes += sz
                removed.append(str(child))
                if not dry_run:
                    shutil.rmtree(child, ignore_errors=True)

    return {
        "keep_days": keep_days,
        "dry_run": dry_run,
        "removed_count": len(removed),
        "freed_mb": round(freed_bytes / (1024 * 1024), 1),
        "removed": removed,
    }


def build_daily_status_report(hygiene: dict | None = None) -> Path:
    """Generate `logs/daily_status.md` summarizing recent uploads, pass rate, and retention."""
    log_dir = ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    out_path = log_dir / "daily_status.md"

    history_path = ROOT / "cloud_history.json"
    published = []
    if history_path.is_file():
        published = json.loads(history_path.read_text(encoding="utf-8-sig")).get("published", [])

    # Compute 7-day log pass/fail counts
    cutoff = datetime.now() - timedelta(days=7)
    log_ok, log_fail = 0, 0
    for lp in sorted(log_dir.glob("autopilot_*.log")):
        try:
            if datetime.fromtimestamp(lp.stat().st_mtime) < cutoff:
                continue
            txt = lp.read_text(encoding="utf-8", errors="replace")
            if "Preflight checks passed (PreflightOnly)." in txt and "Completed 2moroBrief" not in txt:
                continue
            if "=== Completed 2moroBrief Local Autopilot" in txt:
                log_ok += 1
            elif "ERROR:" in txt:
                log_fail += 1
        except OSError:
            pass

    total_runs = log_ok + log_fail
    pass_rate = f"{(100.0 * log_ok / total_runs):.0f}% ({log_ok}/{total_runs})" if total_runs else "n/a"

    insights = {}
    ins_path = ROOT / "analytics_insights.json"
    if ins_path.is_file():
        try:
            insights = json.loads(ins_path.read_text(encoding="utf-8-sig"))
        except Exception:
            pass

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# The 2moroBrief — Daily Autopilot Health Dashboard",
        f"_Updated: {now_str}_",
        "",
        "## System Health (Last 7 Days)",
        f"- **Scheduled Run Pass Rate:** {pass_rate}",
        f"- **Total Tracked Uploads:** {len(published)}",
    ]
    if hygiene:
        lines.append(
            f"- **Disk Hygiene (`>{hygiene['keep_days']}d` intermediates):** pruned `{hygiene['removed_count']}` folders (`{hygiene['freed_mb']} MB` freed)"
        )

    lines.extend(["", "## Latest 10 Published Videos", "| Date | Slot | Format | Lane | Title | Link |", "| :--- | :--- | :--- | :--- | :--- | :--- |"])
    for item in reversed(published[-10:]):
        url = item.get("url") or ""
        link_md = f"[Watch]({url})" if url else "—"
        title = str(item.get("title") or "").replace("|", "-")
        lines.append(f"| {item.get('date','')} | `{item.get('slot','')}` | {item.get('format','')} | `{item.get('lane','')}` | {title} | {link_md} |")

    winners = insights.get("top_winners", [])[:5]
    if winners:
        lines.extend(["", "## Top Retention Performers (30d YouTube Analytics)", "| Video | Views | Avg View % | Avg Sec | Likes |", "| :--- | :---: | :---: | :---: | :---: |"])
        for w in winners:
            t = str(w.get("title") or "").replace("|", "-")[:58]
            lines.append(f"| {t} | {w.get('views',0)} | {w.get('avg_view_pct',0)}% | {w.get('avg_view_sec',0)}s | {w.get('likes',0)} |")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="2moroBrief Disk Hygiene & Daily Status Dashboard")
    parser.add_argument("--keep-days", type=int, default=14)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    hygiene = prune_old_intermediates(keep_days=args.keep_days, dry_run=args.dry_run)
    report = build_daily_status_report(hygiene=hygiene)
    print(json.dumps({**hygiene, "dashboard": str(report)}, indent=2))


if __name__ == "__main__":
    main()
