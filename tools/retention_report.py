"""Audience retention per shot, from YouTube Analytics, aligned to shot_timing.json.

    python tools/retention_report.py --run-dir "<Final or Draft package with youtube_upload.json>"

Needs the yt-analytics.readonly scope on the shared YouTube token (grant it once with
./produce.ps1 youtube-auth --connect). Writes retention_report.json next to the receipt.
The curve is YouTube's audienceWatchRatio sampled at 100 elapsed-time ratios; a shot whose
ratio falls faster than its neighbours is where viewers leave.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

ANALYTICS_SCOPE = "https://www.googleapis.com/auth/yt-analytics.readonly"


def fetch_curve(video_id: str) -> list[tuple[float, float]]:
    from googleapiclient.discovery import build
    from scripts.youtube_upload import get_creds
    creds = get_creds()
    if not creds.has_scopes([ANALYTICS_SCOPE]):
        raise ValueError("The YouTube token lacks yt-analytics.readonly. Run ./produce.ps1 youtube-auth --connect once to grant it.")
    yt = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
    result = yt.reports().query(ids="channel==MINE", startDate="2020-01-01", endDate=date.today().isoformat(),
                                metrics="audienceWatchRatio", dimensions="elapsedVideoTimeRatio",
                                filters=f"video=={video_id}").execute()
    return [(float(r[0]), float(r[1])) for r in result.get("rows", [])]


def per_shot(curve: list[tuple[float, float]], shot_timing: list[dict]) -> list[dict]:
    """Average watch ratio inside each shot, plus the drop from its first to its last sample."""
    total = sum(s["dur"] for s in shot_timing)
    rows, start = [], 0.0
    for i, shot in enumerate(shot_timing, 1):
        end = start + shot["dur"]
        inside = [w for t, w in curve if start / total <= t < end / total] or [w for t, w in curve if t >= start / total][:1]
        rows.append({"shot": i, "start": round(start, 2), "end": round(end, 2), "text": shot["text"][:80],
                     "mean_watch_ratio": round(sum(inside) / len(inside), 3) if inside else None,
                     "drop": round(inside[0] - inside[-1], 3) if len(inside) > 1 else 0.0})
        start = end
    return rows


def report(run_dir: Path) -> dict:
    receipt_path = run_dir / "youtube_upload.json"
    if not receipt_path.exists():
        raise ValueError(f"No youtube_upload.json receipt in {run_dir}; retention needs an uploaded video.")
    video_id = json.loads(receipt_path.read_text(encoding="utf-8-sig")).get("video_id")
    if not video_id:
        raise ValueError("Receipt has no video_id; the upload did not complete.")
    timing = json.loads((run_dir / "shot_timing.json").read_text(encoding="utf-8"))
    curve = fetch_curve(video_id)
    if not curve:
        raise ValueError("YouTube returned no retention rows yet (new or unwatched video).")
    shots = per_shot(curve, timing)
    worst = max(shots, key=lambda s: s["drop"])
    out = {"video_id": video_id, "samples": len(curve), "shots": shots,
           "worst_drop_shot": worst["shot"], "note": "audienceWatchRatio from YouTube Analytics; compare shots within one video, not across videos"}
    (run_dir / "retention_report.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Per-shot audience retention for an uploaded package")
    parser.add_argument("--run-dir", required=True, type=Path)
    args = parser.parse_args()
    out = report(args.run_dir)
    for s in out["shots"]:
        print(f"  shot {s['shot']:>2} {s['start']:>6.1f}-{s['end']:<6.1f} watch={s['mean_watch_ratio']} drop={s['drop']:+.3f}  {s['text']}")
    print(f"largest drop: shot {out['worst_drop_shot']} ({out['samples']} samples); report: {args.run_dir / 'retention_report.json'}")


if __name__ == "__main__":
    main()
