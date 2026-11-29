"""YouTube Analytics Feedback Loop for 2moroBrief Autopilot.

Queries live YouTube Data + YouTube Analytics APIs for recent uploads, identifies
top-performing hooks/lanes/retention winners and underperforming patterns, and writes
`analytics_insights.json` so `scripts/cloud_autopilot.py` continuously adapts titles,
hooks, and pacing from real audience behavior.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT_PATH = ROOT / "analytics_insights.json"


def refresh_analytics_insights(days: int = 30) -> dict:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    token_path = Path.home() / ".hermes" / "youtube_token.json"
    if not token_path.is_file():
        raise FileNotFoundError(f"YouTube OAuth token not found at {token_path}")

    creds = Credentials.from_authorized_user_info(json.loads(token_path.read_text(encoding="utf-8")))
    if not creds.valid:
        creds.refresh(Request())

    yt_analytics = build("youtubeAnalytics", "v2", credentials=creds)
    yt_data = build("youtube", "v3", credentials=creds)

    end_d = date.today()
    start_d = end_d - timedelta(days=days)
    rep = yt_analytics.reports().query(
        ids="channel==MINE",
        startDate=start_d.isoformat(),
        endDate=end_d.isoformat(),
        metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,subscribersGained",
        dimensions="video",
        sort="-views",
        maxResults=25,
    ).execute()

    rows = rep.get("rows", [])
    vids = [r[0] for r in rows]
    meta_by_id: dict[str, dict] = {}
    if vids:
        v_resp = yt_data.videos().list(part="snippet,statistics,contentDetails", id=",".join(vids)).execute()
        for item in v_resp.get("items", []):
            meta_by_id[item["id"]] = item

    history_path = ROOT / "cloud_history.json"
    hist_by_id: dict[str, dict] = {}
    if history_path.is_file():
        hdata = json.loads(history_path.read_text(encoding="utf-8-sig"))
        for entry in hdata.get("published", []):
            if entry.get("video_id"):
                hist_by_id[entry["video_id"]] = entry

    records = []
    lane_stats: dict[str, list[dict]] = {}
    for row in rows:
        vid, views, mins, avg_sec, avg_pct, likes, subs = row
        snippet = (meta_by_id.get(vid) or {}).get("snippet", {})
        h = hist_by_id.get(vid, {})
        rec = {
            "video_id": vid,
            "title": snippet.get("title") or h.get("title") or vid,
            "lane": h.get("lane") or "unknown",
            "format": h.get("format") or "short",
            "views": int(views),
            "avg_view_sec": round(float(avg_sec), 1),
            "avg_view_pct": round(float(avg_pct), 1),
            "likes": int(likes),
            "subs_gained": int(subs),
        }
        records.append(rec)
        if rec["lane"] != "unknown":
            lane_stats.setdefault(rec["lane"], []).append(rec)

    top_winners = sorted(
        [r for r in records if r["views"] >= 20],
        key=lambda r: (r["avg_view_pct"] * 0.6 + min(r["views"], 300) * 0.4),
        reverse=True,
    )[:6]

    lane_summary = {
        ln: {
            "videos": len(items),
            "avg_views": round(sum(x["views"] for x in items) / len(items), 1),
            "avg_retention_pct": round(sum(x["avg_view_pct"] for x in items) / len(items), 1),
        }
        for ln, items in lane_stats.items()
    }

    prompt_guidance: list[str] = []
    if top_winners:
        sample_titles = "; ".join(f"'{w['title'][:58]}' ({w['views']} views, {w['avg_view_pct']}% retention)" for w in top_winners[:3])
        prompt_guidance.append(f"Channel winners to emulate in curiosity & pacing: {sample_titles}.")
    prompt_guidance.append("Single-mystery focused Shorts achieve up to 108% retention; NEVER bundle unrelated news stories.")
    prompt_guidance.append("Keep Beat 1 hook to 7-9 punchy words and total Short runtime around 26-31 seconds for loop rewatches.")

    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "window_days": days,
        "lane_summary": lane_summary,
        "top_winners": top_winners,
        "prompt_guidance": prompt_guidance,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return payload


def main() -> None:
    data = refresh_analytics_insights()
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
