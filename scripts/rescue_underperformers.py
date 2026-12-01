"""Automated 48-Hour Underperformer Rescue for The 2moroBrief.

Scans `cloud_history.json` for public uploads that are 2 to 14 days old, have fewer
than `min_views` (default 40) on YouTube, and have not yet been rescued. For up to
`max_rescues` per run (default 2):
  1. Uses Gemini Flash + `analytics_insights.json` winners to craft a sharper
     curiosity-gap title (strictly honoring Shorts vs Long-Form hashtag & anti-throttle rules)
     plus 2-line punchy thumbnail text.
  2. Composes a fresh cinema-grade thumbnail via `tools.thumbnail_composer` using the
     video's lane-appropriate hero cutout (and live broadsheet clipping if still on disk).
  3. Updates the live YouTube video via `videos.update` + `thumbnails.set` (when `--apply`
     is passed) and stamps `rescued_at` in `cloud_history.json` so no video is rescued twice.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.cloud_autopilot import gemini_text_json, load_env_key, load_history, save_history
from tools.thumbnail_composer import compose_broadcast_thumbnail


def find_rescue_candidates(
    history: dict,
    live_stats: dict[str, dict],
    today: date | None = None,
    min_age_days: int = 2,
    max_age_days: int = 14,
    view_threshold: int = 40,
) -> list[dict]:
    """Identify eligible public videos underperforming after 48 hours."""
    ref = today or date.today()
    eligible: list[dict] = []
    for entry in (history or {}).get("published", []):
        vid = entry.get("video_id")
        if not vid or entry.get("privacy") != "public" or entry.get("rescued_at"):
            continue
        try:
            pub_date = date.fromisoformat(str(entry.get("date") or ""))
        except ValueError:
            continue
        age = (ref - pub_date).days
        if not (min_age_days <= age <= max_age_days):
            continue
        stats = live_stats.get(vid)
        if not stats:
            continue
        views = int(stats.get("views", 0))
        if views < view_threshold:
            eligible.append({**entry, "age_days": age, "views": views, "live_title": stats.get("title", entry.get("title", ""))})
    eligible.sort(key=lambda r: (r["views"], -r["age_days"]))
    return eligible


def _get_youtube_client():
    from scripts.youtube_upload import service
    return service()


def _fetch_live_video_stats(yt, video_ids: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for i in range(0, len(video_ids), 45):
        batch = video_ids[i:i + 45]
        resp = yt.videos().list(part="snippet,statistics", id=",".join(batch)).execute()
        for item in resp.get("items", []):
            out[item["id"]] = {
                "title": item["snippet"]["title"],
                "description": item["snippet"].get("description", ""),
                "categoryId": item["snippet"].get("categoryId", "28"),
                "tags": item["snippet"].get("tags", []),
                "views": int(item.get("statistics", {}).get("viewCount", 0)),
                "snippet": item["snippet"],
            }
    return out


def _pick_rescue_cutout(entry: dict) -> Path:
    import pipeline
    slug = str(entry.get("slug") or "").strip()
    search_dirs = []
    if slug:
        search_dirs.extend([pipeline.FINAL_DIR / slug / "cutouts", ROOT / "runs" / slug / "cutouts"])
    search_dirs.append(ROOT / "library" / "cutouts")
    for fname in entry.get("cutouts", []):
        for d in search_dirs:
            p = d / fname
            if p.is_file():
                return p
    for d in search_dirs:
        if d.is_dir():
            hit = next(d.glob("*.png"), None)
            if hit:
                return hit
    return next((ROOT / "library" / "cutouts").glob("*.png"))


def rescue_underperformers(apply: bool = False, max_rescues: int = 2, view_threshold: int = 40) -> list[dict]:
    history = load_history()
    all_ids = [e["video_id"] for e in history.get("published", []) if e.get("video_id") and e.get("privacy") == "public"]
    if not all_ids:
        return []

    yt = _get_youtube_client()
    live_stats = _fetch_live_video_stats(yt, all_ids)
    candidates = find_rescue_candidates(history, live_stats, view_threshold=view_threshold)[:max_rescues]
    if not candidates:
        print("[rescue] No underperforming uploads eligible for 48h rescue.", flush=True)
        return []

    insights_hint = ""
    ins_path = ROOT / "analytics_insights.json"
    if ins_path.is_file():
        ins = json.loads(ins_path.read_text(encoding="utf-8-sig"))
        insights_hint = "\n".join(ins.get("prompt_guidance", [])[:3])

    key = load_env_key()
    results: list[dict] = []

    for cand in candidates:
        vid = cand["video_id"]
        fmt = cand.get("format", "short")
        lane = cand.get("lane", "uap")
        old_title = cand["live_title"]
        live_info = live_stats[vid]

        prompt = f"""You are optimizing a stalled YouTube {fmt.upper()} on The 2moroBrief ({lane} lane) that only got {cand['views']} views in {cand['age_days']} days.
CURRENT TITLE: {old_title}
DESCRIPTION: {live_info['description'][:500]}
PROVEN CHANNEL WINNERS:
{insights_hint}

Rewrite a MUCH stronger, curiosity-gap title that stays 100% factual to the description (no clickbait lies, no angle brackets, NO throttle trigger words like MKUltra/mind control/torture/murder/suicide, NO hashtags inside title — max 62 chars) AND 2 ultra-short punchy uppercase lines for the refreshed thumbnail (2-4 words total).
Return JSON ONLY: {{"new_title": "string", "thumbnail_lines": ["LINE ONE", "LINE TWO"]}}"""

        plan = gemini_text_json(key, prompt, temperature=0.45)
        new_base = re.sub(r"[<>]", "", str(plan.get("new_title") or old_title).strip())
        new_base = re.sub(r"(?:\s+#[\w]+)+\s*$", "", new_base).strip()[:64]
        if fmt == "short":
            tags_suffix = f" #{lane.upper()} #2moroBrief"
            new_title = (new_base[: max(20, 98 - len(tags_suffix))].rstrip(" ,.-:") + tags_suffix)
        else:
            new_title = new_base[:98]
        thumb_lines = [str(x).strip().upper() for x in (plan.get("thumbnail_lines") or [lane.upper(), "FILES"]) if str(x).strip()][:2]

        record = {
            "video_id": vid,
            "old_title": old_title,
            "new_title": new_title,
            "thumbnail_lines": thumb_lines,
            "views_before": cand["views"],
            "applied": False,
        }

        if apply:
            from googleapiclient.http import MediaFileUpload

            snippet = dict(live_info["snippet"])
            snippet["title"] = new_title
            yt.videos().update(part="snippet", body={"id": vid, "snippet": snippet}).execute()

            tmp_thumb = ROOT / "logs" / f"_rescue_{vid}.jpg"
            evidence_png = None
            slug = cand.get("slug", "")
            if slug:
                cap_dir = ROOT / "runs" / slug / "captures"
                if cap_dir.is_dir():
                    pngs = sorted(cap_dir.glob("*.png"))
                    evidence_png = pngs[0] if pngs else None

            compose_broadcast_thumbnail(
                out_path=tmp_thumb,
                title_lines=thumb_lines,
                cutout_png=_pick_rescue_cutout(cand),
                video_format=fmt,
                lane=lane,
                evidence_png=evidence_png,
            )
            media = MediaFileUpload(str(tmp_thumb), mimetype="image/jpeg")
            yt.thumbnails().set(videoId=vid, media_body=media).execute()
            tmp_thumb.unlink(missing_ok=True)

            now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
            for entry in history.get("published", []):
                if entry.get("video_id") == vid:
                    entry["rescued_at"] = now_iso
                    entry["title_before_rescue"] = old_title
                    entry["title"] = new_base
            save_history(history)
            record["applied"] = True
            print(f"[rescue] Updated {vid}: '{old_title}' -> '{new_title}' + refreshed thumbnail", flush=True)
        else:
            print(f"[rescue dry-run] Would update {vid}: '{old_title}' -> '{new_title}' | thumb={thumb_lines}", flush=True)

        results.append(record)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="48h Underperformer Title & Thumbnail Rescue")
    parser.add_argument("--apply", action="store_true", help="Apply live YouTube title + thumbnail updates (default is dry-run)")
    parser.add_argument("--dry-run", action="store_true", help="Preview eligible rescues without modifying YouTube (default)")
    parser.add_argument("--max", "--max-rescues", type=int, default=2, dest="max_rescues", help="Max videos to rescue per run")
    parser.add_argument("--threshold", type=int, default=40, help="View count threshold below which a 48h+ video qualifies")
    args = parser.parse_args()
    do_apply = bool(args.apply) and not bool(args.dry_run)
    res = rescue_underperformers(apply=do_apply, max_rescues=args.max_rescues, view_threshold=args.threshold)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
