"""Pre-test every capture target in a brief before spending harvest attempts.

Mirrors the harvester's locator rules (selector, role, target_text, h1 fallback), the
inline-to-block climb, the stability/overlay gate and the exact-text line boxes, in the
same headless Chromium, without reserving domains or writing captures.

    python tools/pretest_targets.py --brief runs/<slug>/brief.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tools.swarm_screenshot_harvester import CANVAS_H, CANVAS_W
from tools.capture_quality import UA, prepare_target, failure_details


def pretest_one(page, cap: dict) -> dict:
    started = time.monotonic()
    row = {"id": cap["id"], "url": cap["url"], "ok": False}
    try:
        prepared = prepare_target(page, cap)
        row.update({k: v for k, v in prepared.items() if k != 'locator'})
        row['highlight_lines'] = len(prepared['highlights'] or [])
        row['ok'] = True
    except Exception as exc:
        row.update(failure_details(exc))
        row['error'] = row['reason']
    row['elapsed_seconds'] = round(time.monotonic() - started, 3)
    return row


def pretest(brief_path: Path) -> list[dict]:
    from playwright.sync_api import sync_playwright
    brief = json.loads(brief_path.read_text(encoding="utf-8-sig"))
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for cap in brief["captures"]:
            context = browser.new_context(viewport={"width": CANVAS_W // 3, "height": CANVAS_H // 3}, device_scale_factor=3, user_agent=UA)
            page = context.new_page()
            try:
                rows.append(pretest_one(page, cap))
            finally:
                page.close()
                context.close()
        browser.close()
    from tools.capture_readability import assess_readability
    assess_readability(brief, [r for r in rows if r['ok']], brief_path.parent)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Pre-test brief capture targets in headless Chromium")
    parser.add_argument("--brief", required=True, type=Path)
    args = parser.parse_args()
    from pipeline import StageError, check_shot_relevance
    try:  # a target that loads but proves the wrong sentence is not ready either
        check_shot_relevance(json.loads(args.brief.read_text(encoding="utf-8-sig")))
    except StageError as exc:
        print(f"  FAIL  {exc.message}\n{exc.detail}")
        sys.exit(1)
    rows = pretest(args.brief)
    for r in rows:
        if r["ok"]:
            lines = f" lines={r['highlight_lines']}" if "highlight_lines" in r else ""
            print(f"  OK    {r['id']}: bbox={r['bbox']}{lines}" + (f"  ({r['note']})" if r.get("note") else ""))
        else:
            print(f"  FAIL  {r['id']}: {r['error']}")
    (args.brief.parent / "pretest_targets.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    failed = [r for r in rows if not r["ok"]]
    print(f"{len(rows) - len(failed)}/{len(rows)} targets ready; report: {args.brief.parent / 'pretest_targets.json'}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
