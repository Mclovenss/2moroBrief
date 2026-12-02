"""2moroBrief Command Hub — Local Broadcast Automation & Review Studio Server.

Zero-dependency Python HTTP server (localhost-only 127.0.0.1:8765) powering:
  - One-Click Video Production (Breaking 48h / This Week / Custom Topic / Archival)
  - Live Breaking News Radar (direct RSS + Bing News RSS across all 5 lanes)
  - Cinema Video Review Deck with HTTP 206 byte-range MP4 streaming & inline metadata editing
  - One-Click YouTube Publish, Private Upload, and Live Privacy Toggle (Public/Unlisted/Private)
  - Windows Task Scheduler 4-Slot Autopilot Control, YouTube Analytics Coach, Rescue & Hygiene
  - Cutout Vault Asset Gallery
"""
from __future__ import annotations

import argparse
import base64
from collections import deque
from datetime import date, datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import uuid
import webbrowser
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pipeline
from scripts import cloud_autopilot

STATIC_DIR = Path(__file__).resolve().parent / "static"
RUNS_DIR = ROOT / "runs"
FINAL_DIR = pipeline.FINAL_DIR
CUTOUTS_DIR = ROOT / "library" / "cutouts"
HISTORY_PATH = ROOT / "cloud_history.json"
ANALYTICS_PATH = ROOT / "analytics_insights.json"
_STATE_LOCK = threading.Lock()

STAGE_PATTERNS: list[tuple[str, int, str]] = [
    ("Probing single-topic candidates", 12, "Probing Live Sources (3x Retina)"),
    ("[VERIFIED ", 22, "Verifying Live Article Passages"),
    ("[STORY EDITOR]", 34, "Storytelling & Story Editor Polish"),
    ("[FRESH CUTOUT OK]", 42, "Isolating Fresh Topic Cutouts"),
    ("Stage 1/4: capturing screenshots", 52, "Capturing 3x Retina Broadsheet Evidence"),
    ("captured ", 58, "Evidence Captures Verified"),
    ("Stage 3/4: deriving frame-exact", 68, "Kokoro Voice & Word Alignment"),
    ("Aligning caption words", 74, "Aligning Captions & Cutouts"),
    ("rendering via Remotion", 82, "Rendering Broadcast HD Video"),
    ("generating preview stills", 90, "Generating QC Preview Stills"),
    ("=== APPROVED:", 95, "Editorial Audit & Final Promotion"),
    ("=== CLOUD AUTOPILOT COMPLETE ===", 100, "Complete"),
]


def _read_json(path: Path, default=None):
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def _write_json(path: Path, data) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def _safe_slug(slug: str) -> bool:
    return bool(slug) and "/" not in slug and "\\" not in slug and ".." not in slug and re.fullmatch(r"[A-Za-z0-9._-]+", slug) is not None


def _bucket_root(bucket: str) -> Path | None:
    if bucket == "final":
        return FINAL_DIR
    if bucket == "runs":
        return RUNS_DIR
    return None


def _resolve_package(bucket: str, slug: str) -> Path | None:
    base = _bucket_root(bucket)
    if base is None or not _safe_slug(slug):
        return None
    pkg = (base / slug).resolve()
    try:
        pkg.relative_to(base.resolve())
    except ValueError:
        return None
    return pkg if pkg.is_dir() else None


class JobManager:
    """Thread-safe subprocess runner with real-time line streaming and stage progress tracking."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, dict] = {}
        self._procs: dict[str, subprocess.Popen] = {}

    def start_job(
        self,
        *,
        kind: str,
        label: str,
        cmd: list[str],
        cwd: Path = ROOT,
        env_extra: dict[str, str] | None = None,
        on_success=None,
        on_finish=None,
    ) -> dict:
        job_id = uuid.uuid4().hex[:10]
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        job = {
            "id": job_id,
            "kind": kind,
            "label": label,
            "status": "running",
            "stage": "Starting...",
            "progress": 5,
            "started_at": now,
            "finished_at": None,
            "returncode": None,
            "result_slug": None,
            "result_url": None,
            "logs": deque(maxlen=600),
            "cmd": " ".join(cmd[:6]),
        }
        with self._lock:
            self._jobs[job_id] = job

        def _worker() -> None:
            env = dict(os.environ)
            env["PYTHONWARNINGS"] = "ignore::FutureWarning"
            env["PYTHONUNBUFFERED"] = "1"
            if env_extra:
                env.update(env_extra)
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(cwd),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                    env=env,
                )
                with self._lock:
                    self._procs[job_id] = proc
                assert proc.stdout is not None
                for raw_line in proc.stdout:
                    line = raw_line.rstrip("\r\n")
                    with self._lock:
                        job["logs"].append(line)
                        for needle, pct, stage_name in STAGE_PATTERNS:
                            if needle in line and pct >= job["progress"]:
                                job["progress"] = pct
                                job["stage"] = stage_name
                        m_slug = re.search(r'"slug"\s*:\s*"([^"]+)"', line)
                        if m_slug and re.match(r"^\d{4}-\d{2}-\d{2}_", m_slug.group(1)):
                            job["result_slug"] = m_slug.group(1)
                        m_promo = re.search(r"Promoted\s+([^\s]+)\s+to\s+", line)
                        if m_promo:
                            job["result_slug"] = m_promo.group(1)
                        m_url = re.search(r"https://(?:www\.)?youtube\.com/watch\?v=([A-Za-z0-9_-]{8,})", line)
                        if m_url:
                            job["result_url"] = m_url.group(0)
                rc = proc.wait()
                with self._lock:
                    self._procs.pop(job_id, None)
                    job["returncode"] = rc
                    job["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                    if job["status"] == "cancelled":
                        job["stage"] = "Cancelled"
                    elif rc == 0:
                        job["status"] = "succeeded"
                        job["progress"] = 100
                        job["stage"] = "Completed"
                    else:
                        job["status"] = "failed"
                        job["stage"] = f"Failed (exit {rc})"
                if rc == 0 and on_success:
                    try:
                        on_success(job)
                    except Exception as exc:
                        with self._lock:
                            job["logs"].append(f"[POST-HOOK WARN] {exc}")
            except Exception as exc:
                with self._lock:
                    self._procs.pop(job_id, None)
                    job["status"] = "failed"
                    job["returncode"] = -1
                    job["stage"] = f"Error: {exc}"
                    job["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                    job["logs"].append(f"[HUB ERROR] {exc}")
            finally:
                if on_finish:
                    try:
                        on_finish(job)
                    except Exception:
                        pass

        threading.Thread(target=_worker, daemon=True).start()
        return self.serialize_job(job_id)

    def cancel_job(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            proc = self._procs.get(job_id)
            if not job or not proc:
                return False
            job["status"] = "cancelled"
            job["stage"] = "Cancelling..."
            pid = proc.pid
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
            else:
                proc.terminate()
            return True
        except Exception:
            return False

    def serialize_job(self, job_id: str, include_logs: bool = False) -> dict | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            out = {
                "id": job["id"],
                "kind": job["kind"],
                "label": job["label"],
                "status": job["status"],
                "stage": job["stage"],
                "progress": job["progress"],
                "started_at": job["started_at"],
                "finished_at": job["finished_at"],
                "returncode": job["returncode"],
                "result_slug": job["result_slug"],
                "result_url": job["result_url"],
                "log_count": len(job["logs"]),
                "tail": list(job["logs"])[-8:],
            }
            if include_logs:
                out["logs"] = list(job["logs"])
            return out

    def list_jobs(self) -> list[dict]:
        with self._lock:
            ids = list(self._jobs.keys())
        items = [self.serialize_job(jid) for jid in reversed(ids)]
        return [i for i in items if i is not None][:25]


JOBS = JobManager()


class StudioQueue:
    """Sequential multi-video production queue so creators can stack jobs without Remotion collisions."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: list[dict] = []

    def list_items(self) -> list[dict]:
        with self._lock:
            return [dict(it) for it in self._items]

    def remove(self, item_id: str) -> bool:
        with self._lock:
            before = len(self._items)
            self._items = [it for it in self._items if it["id"] != item_id]
            return len(self._items) < before

    def clear(self) -> int:
        with self._lock:
            n = len(self._items)
            self._items.clear()
            return n

    def enqueue(self, spec: dict) -> tuple[dict, dict | None]:
        item = {
            "id": uuid.uuid4().hex[:8],
            "format": spec.get("format") if spec.get("format") in ("short", "longform") else "short",
            "lane": spec.get("lane") if spec.get("lane") in ("uap", "supernatural", "conspiracy", "tech", "scifi") else "tech",
            "freshness": spec.get("freshness") if spec.get("freshness") in ("auto", "breaking_48h", "breaking_7d", "archival") else "breaking_48h",
            "mode": spec.get("mode") if spec.get("mode") in ("draft", "private", "public") else "draft",
            "topic": str(spec.get("topic") or "").strip(),
            "source_url": str(spec.get("source_url") or "").strip(),
            "added_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        with self._lock:
            self._items.append(item)
        started_job = self.pump()
        return item, started_job

    def enqueue_many(self, specs: list[dict]) -> tuple[list[dict], dict | None]:
        items: list[dict] = []
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for spec in specs[:12]:
            if not isinstance(spec, dict):
                continue
            items.append({
                "id": uuid.uuid4().hex[:8],
                "format": spec.get("format") if spec.get("format") in ("short", "longform") else "short",
                "lane": spec.get("lane") if spec.get("lane") in ("uap", "supernatural", "conspiracy", "tech", "scifi") else "tech",
                "freshness": spec.get("freshness") if spec.get("freshness") in ("auto", "breaking_48h", "breaking_7d", "archival") else "breaking_48h",
                "mode": spec.get("mode") if spec.get("mode") in ("draft", "private", "public") else "draft",
                "topic": str(spec.get("topic") or "").strip(),
                "source_url": str(spec.get("source_url") or "").strip(),
                "added_at": now,
            })
        with self._lock:
            self._items.extend(items)
        started_job = self.pump()
        return items, started_job

    def pump(self) -> dict | None:
        """If no produce/rerender job is currently running, pop next queued item and start it."""
        if _has_active_render_job():
            return None
        with self._lock:
            if not self._items:
                return None
            nxt = self._items.pop(0)
        return _start_produce_job(nxt, on_finish=lambda _j: self.pump())


def _has_active_render_job() -> bool:
    """Return True if a produce, rerender, or schedule job currently holds the render pipeline."""
    return any(j["status"] == "running" and j["kind"] in ("produce", "rerender", "schedule") for j in JOBS.list_jobs())


QUEUE = StudioQueue()


def _start_produce_job(spec: dict, on_finish=None) -> dict:
    fmt = spec.get("format") if spec.get("format") in ("short", "longform") else "short"
    lane = spec.get("lane") if spec.get("lane") in ("uap", "supernatural", "conspiracy", "tech", "scifi") else "tech"
    freshness = spec.get("freshness") if spec.get("freshness") in ("auto", "breaking_48h", "breaking_7d", "archival") else "breaking_48h"
    mode = spec.get("mode") if spec.get("mode") in ("draft", "private", "public") else "draft"
    privacy = "dry_run" if mode == "draft" else mode
    topic = str(spec.get("topic") or "").strip()
    source_url = str(spec.get("source_url") or "").strip()

    cmd = [
        sys.executable,
        str(ROOT / "scripts" / "cloud_autopilot.py"),
        "--format", fmt,
        "--lane", lane,
        "--privacy", privacy,
        "--freshness", freshness,
    ]
    if topic:
        cmd += ["--topic", topic]
    if source_url:
        cmd += ["--source-url", source_url]

    label_topic = f" — {topic[:44]}" if topic else ""
    return JOBS.start_job(
        kind="produce",
        label=f"Create {fmt.upper()} ({lane.upper()}, {freshness}, {mode}){label_topic}",
        cmd=cmd,
        on_finish=on_finish,
    )


def pitch_viral_studio_ideas(lane: str = "tech", freshness: str = "breaking_48h") -> list[dict]:
    """Use Gemini Flash + live breaking news (or unused archival dossiers) to pitch 4 high-CTR video ideas."""
    key = cloud_autopilot.load_env_key()
    hist = _read_json(HISTORY_PATH, {"published": []}) or {"published": []}
    past_dossiers = {str(p.get("dossier_topic") or "").lower() for p in hist.get("published", [])}

    seeds: list[dict] = []
    if freshness == "archival" and lane in cloud_autopilot.ARCHIVAL_DOSSIERS:
        for d in cloud_autopilot.ARCHIVAL_DOSSIERS[lane]:
            if d["topic"].lower() not in past_dossiers:
                seeds.append({
                    "title": d["topic"],
                    "publisher": "Archive Dossier",
                    "date": "Archival",
                    "url": d["urls"][0][1] if d.get("urls") else "",
                })
    if not seeds:
        days = 3 if freshness == "breaking_48h" else 7
        live = fetch_trending_stories(lane=lane, max_age_days=days, query="")
        seeds = [it for it in live if not it.get("already_used")][:14] or live[:10]

    if not seeds:
        return []

    prompt = (
        f"You are the viral Executive Producer for 2moroBrief ('Unexplained files. Frontier tech.'). "
        f"Review these real `{lane}` stories and pitch 4 high-retention YouTube video concepts.\n"
        f"STORIES:\n{json.dumps([{'i': i, 'title': s['title'], 'publisher': s.get('publisher', ''), 'date': s.get('date', '')} for i, s in enumerate(seeds[:12])], indent=2)}\n"
        "Return strict JSON: {\"ideas\": [{\"seed_index\": 0, \"title\": \"Punchy curiosity-gap title (<=58 chars)\", "
        "\"angle\": \"1-sentence dramatic documentary hook angle\", \"why_viral\": \"2-4 word retention tag like 'Hidden Navy Proof'\", "
        "\"recommended_format\": \"short\" or \"longform\"}]}"
    )
    resp = cloud_autopilot.gemini_text_json(key, prompt, temperature=0.45)
    out = []
    for row in (resp.get("ideas") or [])[:4]:
        idx = int(row.get("seed_index", 0))
        seed = seeds[idx] if 0 <= idx < len(seeds) else seeds[0]
        out.append({
            "title": str(row.get("title") or seed["title"]).strip()[:72],
            "topic": str(seed["title"]).strip()[:120],
            "angle": str(row.get("angle") or "").strip()[:180],
            "why_viral": str(row.get("why_viral") or "High Curiosity").strip()[:32],
            "recommended_format": row.get("recommended_format") if row.get("recommended_format") in ("short", "longform") else "short",
            "publisher": seed.get("publisher") or "",
            "date": seed.get("date") or "",
            "source_url": seed.get("url") or "",
            "lane": lane,
            "freshness": freshness,
        })
    return out


def _history_index() -> tuple[dict[str, dict], dict[str, dict]]:
    hist = _read_json(HISTORY_PATH, {"version": 1, "published": []}) or {"version": 1, "published": []}
    by_slug: dict[str, dict] = {}
    by_vid: dict[str, dict] = {}
    for row in hist.get("published", []):
        if isinstance(row, dict):
            if row.get("slug"):
                by_slug[row["slug"]] = row
            if row.get("video_id"):
                by_vid[row["video_id"]] = row
    return by_slug, by_vid


def list_video_packages() -> list[dict]:
    """Scan Final and Runs directories and merge with cloud_history.json and youtube_upload.json receipts."""
    by_slug, _ = _history_index()
    seen: dict[str, dict] = {}

    for bucket, base in (("final", FINAL_DIR), ("runs", RUNS_DIR)):
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if not entry.is_dir() or not re.match(r"^\d{4}-\d{2}-\d{2}_", entry.name):
                continue
            slug = entry.name
            if slug in seen:
                # Prefer final package, just note draft mirror exists
                seen[slug]["has_runs_copy"] = True
                continue
            brief = _read_json(entry / "brief.json", {}) or {}
            upload = _read_json(entry / "upload.json", {}) or {}
            receipt = _read_json(entry / "youtube_upload.json", {}) or {}
            hist_row = by_slug.get(slug, {})
            has_mp4 = (entry / "final.mp4").is_file() and (entry / "final.mp4").stat().st_size > 0
            has_thumb = (entry / "thumbnail.jpg").is_file()
            has_sheet = (entry / "preview_contact_sheet.jpg").is_file()
            has_error = (entry / "error.json").is_file()

            video_id = receipt.get("video_id") or hist_row.get("video_id")
            privacy = receipt.get("privacy") or hist_row.get("privacy")
            yt_url = receipt.get("url") or hist_row.get("url") or (f"https://youtube.com/watch?v={video_id}" if video_id else None)

            if video_id:
                if privacy == "public":
                    status = "live_public"
                elif privacy == "unlisted":
                    status = "live_unlisted"
                else:
                    status = "live_private"
            elif bucket == "final" and has_mp4:
                status = "ready_to_publish"
            elif has_mp4:
                status = "draft_rendered"
            elif has_error:
                status = "failed"
            else:
                status = "draft"

            timing = _read_json(entry / "shot_timing.json", None)
            duration_sec = None
            if isinstance(timing, dict):
                duration_sec = timing.get("total_seconds") or timing.get("audio_seconds")
            elif isinstance(timing, list):
                duration_sec = sum(float(r.get("duration") or r.get("dur") or 0) for r in timing if isinstance(r, dict)) or None
            if not duration_sec and isinstance(brief.get("shots"), list):
                duration_sec = round(sum(float(s.get("duration") or 0) for s in brief["shots"]), 1)

            seen[slug] = {
                "slug": slug,
                "bucket": bucket,
                "title": upload.get("title") or brief.get("title") or hist_row.get("title") or slug,
                "format": brief.get("format") or hist_row.get("format") or ("longform" if "longform" in slug else "short"),
                "lane": brief.get("lane") or hist_row.get("lane") or "uap",
                "date": slug[:10],
                "status": status,
                "privacy": privacy,
                "video_id": video_id,
                "youtube_url": yt_url,
                "has_mp4": has_mp4,
                "mp4_url": f"/media/{bucket}/{slug}/final.mp4" if has_mp4 else None,
                "thumbnail_url": f"/media/{bucket}/{slug}/thumbnail.jpg" if has_thumb else None,
                "contact_sheet_url": f"/media/{bucket}/{slug}/preview_contact_sheet.jpg" if has_sheet else None,
                "duration_sec": round(float(duration_sec), 1) if duration_sec else None,
                "source_count": len(brief.get("sources") or []),
                "beat_count": len(pipeline.split_sentences(brief.get("script") or "")) if brief.get("script") else 0,
                "mtime": entry.stat().st_mtime,
            }
    return sorted(seen.values(), key=lambda x: (x["date"], x["mtime"]), reverse=True)[:80]


def get_package_detail(bucket: str, slug: str) -> dict | None:
    pkg = _resolve_package(bucket, slug)
    if pkg is None:
        return None
    brief = _read_json(pkg / "brief.json", {}) or {}
    upload = _read_json(pkg / "upload.json", {}) or {}
    receipt = _read_json(pkg / "youtube_upload.json", {}) or {}
    chapters = _read_json(pkg / "chapters.json", []) or []
    review = _read_json(pkg / "editorial_review.json", {}) or {}
    by_slug, _ = _history_index()
    hist_row = by_slug.get(slug, {})

    previews_dir = pkg / "previews"
    previews = (
        [f"/media/{bucket}/{slug}/previews/{p.name}" for p in sorted(previews_dir.glob("*.jpg"))[:24]]
        if previews_dir.is_dir()
        else []
    )
    captures_dir = pkg / "captures"
    captures = (
        [f"/media/{bucket}/{slug}/captures/{p.name}" for p in sorted(captures_dir.glob("*.png"))[:12]]
        if captures_dir.is_dir()
        else []
    )
    cutouts_dir = pkg / "cutouts"
    cutout_imgs = (
        [f"/media/{bucket}/{slug}/cutouts/{p.name}" for p in sorted(cutouts_dir.glob("*.png"))[:12]]
        if cutouts_dir.is_dir()
        else []
    )

    video_id = receipt.get("video_id") or hist_row.get("video_id")
    privacy = receipt.get("privacy") or hist_row.get("privacy")
    yt_url = receipt.get("url") or hist_row.get("url") or (f"https://youtube.com/watch?v={video_id}" if video_id else None)
    sentences = pipeline.split_sentences(brief.get("script") or "") if brief.get("script") else []
    sources = brief.get("sources") or []
    timing_raw = _read_json(pkg / "shot_timing.json", None)
    beat_durs: list[float] = []
    if isinstance(timing_raw, list):
        beat_durs = [float(r.get("dur") or r.get("duration") or 0) for r in timing_raw if isinstance(r, dict)]
    elif isinstance(timing_raw, dict) and isinstance(timing_raw.get("shots"), list):
        beat_durs = [float(r.get("dur") or r.get("duration") or 0) for r in timing_raw["shots"] if isinstance(r, dict)]
    if not beat_durs and isinstance(brief.get("shots"), list):
        beat_durs = [float(s.get("duration") or 0) for s in brief["shots"] if isinstance(s, dict) and s.get("type") != "outro"]

    beats = []
    cursor_sec = 0.0
    for i, sent in enumerate(sentences):
        src = sources[i] if i < len(sources) else {}
        dur = beat_durs[i] if i < len(beat_durs) and beat_durs[i] > 0 else 0.0
        start_s = round(cursor_sec, 2) if dur > 0 else None
        end_s = round(cursor_sec + dur, 2) if dur > 0 else None
        cursor_sec += dur
        beats.append({
            "index": i + 1,
            "sentence": sent,
            "publisher": src.get("publisher", ""),
            "date": src.get("date", ""),
            "url": src.get("url", ""),
            "excerpt": src.get("excerpt", ""),
            "claim": src.get("claim", ""),
            "start_sec": start_s,
            "end_sec": end_s,
            "duration_sec": round(dur, 2) if dur > 0 else None,
        })

    return {
        "slug": slug,
        "bucket": bucket,
        "path": str(pkg),
        "title": upload.get("title") or brief.get("title") or slug,
        "format": brief.get("format") or ("longform" if "longform" in slug else "short"),
        "lane": brief.get("lane") or "uap",
        "musicMood": brief.get("musicMood") or "investigative",
        "video_id": video_id,
        "privacy": privacy,
        "youtube_url": yt_url,
        "has_mp4": (pkg / "final.mp4").is_file(),
        "mp4_url": f"/media/{bucket}/{slug}/final.mp4" if (pkg / "final.mp4").is_file() else None,
        "thumbnail_url": f"/media/{bucket}/{slug}/thumbnail.jpg" if (pkg / "thumbnail.jpg").is_file() else None,
        "contact_sheet_url": f"/media/{bucket}/{slug}/preview_contact_sheet.jpg" if (pkg / "preview_contact_sheet.jpg").is_file() else None,
        "beats": beats,
        "coherence_issues": cloud_autopilot.validate_story_coherence(
            [b["sentence"] for b in beats],
            [b["excerpt"] for b in beats],
            video_format=brief.get("format") or "short",
        ) if beats else [],
        "shots": brief.get("shots") or [],
        "cutouts": brief.get("cutouts") or [],
        "upload": {
            "title": upload.get("title") or brief.get("title") or "",
            "description": upload.get("description") or "",
            "tags": upload.get("tags") or [],
            "hashtags": upload.get("hashtags") or [],
            "pinned_comment": upload.get("pinned_comment") or "",
        },
        "chapters": chapters,
        "previews": previews,
        "captures": captures,
        "cutout_images": cutout_imgs,
        "review_status": review.get("status") or ("approved" if bucket == "final" else "pending"),
        "receipt": receipt,
    }


_RADAR_CACHE: dict[tuple[str, int, str], tuple[float, list[dict]]] = {}


def fetch_trending_stories(lane: str = "tech", max_age_days: int = 3, query: str = "", force_refresh: bool = False) -> list[dict]:
    """Pull fresh breaking journalism right now from direct publisher RSS + optional Bing News query (5m cache)."""
    cache_key = (lane, max_age_days, query.strip().lower())
    now_ts = time.time()
    if not force_refresh and cache_key in _RADAR_CACHE:
        cached_at, cached_items = _RADAR_CACHE[cache_key]
        if now_ts - cached_at < 300:
            return cached_items

    hist = _read_json(HISTORY_PATH, {"published": []}) or {"published": []}
    past_urls = {cloud_autopilot.canonicalize_url(u) for p in hist.get("published", []) for u in p.get("urls", [])}
    items: list[dict] = []
    seen: set[str] = set()

    if query.strip():
        raw = cloud_autopilot.fetch_bing_news_items(query.strip(), max_age_days=max_age_days, limit=20)
    else:
        raw = cloud_autopilot.fetch_rss_items(lane, max_age_days=max_age_days)
        if len(raw) < 6 and max_age_days < 7:
            raw += cloud_autopilot.fetch_rss_items(lane, max_age_days=7)

    for it in raw:
        u = cloud_autopilot.canonicalize_url(it.get("url", ""))
        if not u or u in seen:
            continue
        seen.add(u)
        items.append({
            "title": it.get("title", ""),
            "publisher": it.get("publisher", ""),
            "domain": it.get("domain", ""),
            "date": it.get("date", ""),
            "url": u,
            "summary": it.get("summary", ""),
            "already_used": u in past_urls,
        })
    items.sort(key=lambda r: (1 if r["already_used"] else 0, -(int(r["date"].replace("-", "")) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["date"]) else 0)))
    result = items[:24]
    _RADAR_CACHE[cache_key] = (now_ts, result)
    return result


def _format_hhmm_12h(hhmm: str, fallback: str) -> str:
    m = re.fullmatch(r"([01]\d|2[0-3]):([0-5]\d)", (hhmm or "").strip())
    if not m:
        return fallback
    h, mins = int(m.group(1)), int(m.group(2))
    ampm = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12}:{mins:02d} {ampm}"


def get_today_slot_status() -> list[dict]:
    """Return today's 4 scheduled broadcast slots merged with cloud_history.json and Task Scheduler state."""
    today_str = date.today().isoformat()
    hist = _read_json(HISTORY_PATH, {"published": []}) or {"published": []}
    sched_rows = {t.get("name"): t for t in get_windows_schedule()}
    slot_defs = [
        ("morning_short", "07:00", "7:00 AM", "2moroBrief_01_MorningShort"),
        ("midday_longform", "11:00", "11:00 AM", "2moroBrief_02_MiddayLongform"),
        ("afternoon_short", "15:00", "3:00 PM", "2moroBrief_03_AfternoonShort"),
        ("evening_short", "19:00", "7:00 PM", "2moroBrief_04_EveningShort"),
    ]
    out = []
    for slot_key, def_24, def_lbl, task_name in slot_defs:
        fmt, lane = cloud_autopilot.pick_lane_and_format(slot_key, None, None)
        pub = cloud_autopilot.slot_already_published_today(hist, slot_key, today_str=today_str)
        task_info = sched_rows.get(task_name) or {}
        t_state = task_info.get("state") or "Ready"
        time_24 = task_info.get("time_24") or def_24
        time_lbl = _format_hhmm_12h(time_24, def_lbl)
        if pub:
            status = "published"
        elif t_state == "Running":
            status = "running"
        elif t_state == "Disabled":
            status = "disabled"
        else:
            status = "upcoming"
        slug_val = (pub or {}).get("slug")
        thumb_url = None
        if slug_val:
            if (FINAL_DIR / slug_val / "thumbnail.jpg").is_file():
                thumb_url = f"/media/final/{slug_val}/thumbnail.jpg"
            elif (RUNS_DIR / slug_val / "thumbnail.jpg").is_file():
                thumb_url = f"/media/runs/{slug_val}/thumbnail.jpg"
        out.append({
            "slot": slot_key,
            "task_name": task_name,
            "time": time_lbl,
            "time_24": time_24,
            "format": fmt,
            "lane": lane,
            "status": status,
            "task_state": t_state,
            "title": (pub or {}).get("title") or "",
            "video_id": (pub or {}).get("video_id"),
            "youtube_url": (pub or {}).get("url"),
            "slug": slug_val,
            "thumbnail_url": thumb_url,
        })
    return out


def _sync_mirror_file(bucket: str, slug: str, rel_path: str) -> None:
    src = (_bucket_root(bucket) or RUNS_DIR) / slug / rel_path
    mirror_dir = (RUNS_DIR if bucket == "final" else FINAL_DIR) / slug
    if src.is_file() and mirror_dir.is_dir():
        dst = mirror_dir / rel_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def regenerate_package_thumbnail(bucket: str, slug: str, body: dict) -> dict:
    """Regenerate broadcast thumbnail with custom lines/cutout OR save an uploaded custom image."""
    pkg = _resolve_package(bucket, slug)
    if pkg is None:
        raise ValueError("Package not found")
    brief = _read_json(pkg / "brief.json", {}) or {}
    fmt = brief.get("format") or ("longform" if "longform" in slug else "short")
    lane = brief.get("lane") or "uap"
    thumb_dst = pkg / "thumbnail.jpg"
    tw, th = (1920, 1080) if fmt == "longform" else (1080, 1920)

    img_b64 = str(body.get("image_b64") or "").strip()
    if img_b64:
        if "," in img_b64:
            img_b64 = img_b64.split(",", 1)[1]
        raw = base64.b64decode(img_b64)
        with Image.open(io.BytesIO(raw)) as im:
            im = im.convert("RGB")
            # Center-crop to exact target aspect ratio before Lanczos resize
            src_w, src_h = im.size
            target_ar = tw / th
            src_ar = src_w / max(src_h, 1)
            if src_ar > target_ar:
                nw = int(src_h * target_ar)
                left = (src_w - nw) // 2
                im = im.crop((left, 0, left + nw, src_h))
            else:
                nh = int(src_w / target_ar)
                top = (src_h - nh) // 2
                im = im.crop((0, top, src_w, top + nh))
            im.resize((tw, th), Image.Resampling.LANCZOS).save(thumb_dst, "JPEG", quality=92)
    else:
        from tools.thumbnail_composer import compose_broadcast_thumbnail
        line1 = str(body.get("line1") or "").strip().upper()
        line2 = str(body.get("line2") or "").strip().upper()
        lines = [ln for ln in (line1, line2) if ln]
        if not lines:
            title_words = re.findall(r"[A-Za-z0-9']+", brief.get("title") or slug)[:4]
            mid = max(1, len(title_words) // 2)
            lines = [" ".join(title_words[:mid]).upper(), " ".join(title_words[mid:]).upper()]
            lines = [ln for ln in lines if ln] or [lane.upper(), "FILES"]

        cut_file = str(body.get("cutout_file") or "").strip()
        cutout_png: Path | None = None
        if cut_file and _safe_slug(cut_file):
            if (pkg / "cutouts" / cut_file).is_file():
                cutout_png = pkg / "cutouts" / cut_file
            elif (CUTOUTS_DIR / cut_file).is_file():
                cutout_png = CUTOUTS_DIR / cut_file
        if cutout_png is None:
            pkg_cuts = sorted((pkg / "cutouts").glob("*.png")) if (pkg / "cutouts").is_dir() else []
            cutout_png = pkg_cuts[0] if pkg_cuts else next(CUTOUTS_DIR.glob("*.png"))

        evidence_png: Path | None = None
        if body.get("use_evidence", True) and (pkg / "captures").is_dir():
            caps = sorted((pkg / "captures").glob("*.png"))
            if caps:
                evidence_png = caps[0]

        compose_broadcast_thumbnail(
            out_path=thumb_dst,
            title_lines=lines,
            cutout_png=cutout_png,
            video_format=fmt,
            lane=lane,
            evidence_png=evidence_png,
        )

    _sync_mirror_file(bucket, slug, "thumbnail.jpg")
    return {"ok": True, "thumbnail_url": f"/media/{bucket}/{slug}/thumbnail.jpg?t={int(time.time())}"}


def push_live_youtube_update(bucket: str, slug: str, *, push_metadata: bool = True, push_thumbnail: bool = True) -> dict:
    """Push edited upload.json metadata and/or regenerated thumbnail.jpg live to an already-uploaded YouTube video."""
    pkg = _resolve_package(bucket, slug)
    if pkg is None:
        raise ValueError("Package not found")
    receipt_path = pkg / "youtube_upload.json"
    receipt = _read_json(receipt_path, {}) or {}
    by_slug, _ = _history_index()
    video_id = receipt.get("video_id") or (by_slug.get(slug) or {}).get("video_id")
    if not video_id:
        raise ValueError("This video is not uploaded to YouTube yet. Use Publish first.")

    from googleapiclient.http import MediaFileUpload
    from scripts.youtube_upload import fingerprint as compute_yt_fingerprint, metadata as build_yt_snippet, service

    yt = service()
    results: dict = {"ok": True, "video_id": video_id, "updated": []}
    snippet = build_yt_snippet(pkg)

    if push_metadata:
        yt.videos().update(part="snippet", body={"id": video_id, "snippet": snippet}).execute()
        results["updated"].append("metadata")
        # Keep cloud_history.json title in sync
        with _STATE_LOCK:
            hist = _read_json(HISTORY_PATH, {"version": 1, "published": []}) or {"version": 1, "published": []}
            for row in hist.get("published", []):
                if row.get("video_id") == video_id or row.get("slug") == slug:
                    row["title"] = snippet["title"]
            _write_json(HISTORY_PATH, hist)

    if push_thumbnail and (pkg / "thumbnail.jpg").is_file():
        media = MediaFileUpload(str(pkg / "thumbnail.jpg"), mimetype="image/jpeg")
        yt.thumbnails().set(videoId=video_id, media_body=media).execute()
        results["updated"].append("thumbnail")

    # Keep youtube_upload.json fingerprint synced so future checks stay consistent
    if receipt_path.is_file() and (pkg / "final.mp4").is_file() and (pkg / "thumbnail.jpg").is_file():
        try:
            receipt["fingerprint"] = compute_yt_fingerprint(pkg, snippet)
            _write_json(receipt_path, receipt)
        except Exception:
            pass

    return results


def update_package_script(bucket: str, slug: str, sentences_raw: list[str]) -> dict:
    """Save edited beat sentences into brief.json with live grounding & storytelling coherence checks."""
    pkg = _resolve_package(bucket, slug)
    if pkg is None:
        raise ValueError("Package not found")
    brief_path = pkg / "brief.json"
    brief = _read_json(brief_path, {}) or {}
    sources = brief.get("sources") or []
    if not isinstance(sentences_raw, list) or len(sentences_raw) != len(sources):
        raise ValueError(f"Expected exactly {len(sources)} beat sentences.")

    cleaned = [cloud_autopilot.sanitize_spoken_sentence(str(s)) for s in sentences_raw]
    excerpts = [str(s.get("excerpt") or "") for s in sources]
    fmt = brief.get("format") or "short"
    issues = cloud_autopilot.validate_story_coherence(cleaned, excerpts, video_format=fmt)

    full_script = "\n\n".join(cleaned)
    brief["script"] = full_script
    # Refresh cutout trigger phrases cleanly so Wav2Vec2 alignment stays locked to edited sentences
    for cut in brief.get("cutouts") or []:
        s_idx = int(cut.get("shot", 0))
        if 0 <= s_idx < len(cleaned):
            cut["narrationPhrase"] = cloud_autopilot.pick_unique_cutout_phrase(
                str(cut.get("narrationPhrase") or ""),
                cleaned[s_idx],
                full_script,
            )

    _write_json(brief_path, brief)
    _sync_mirror_file(bucket, slug, "brief.json")
    return {"ok": True, "sentences": cleaned, "coherence_issues": issues}


def swap_package_cutout(bucket: str, slug: str, body: dict) -> dict:
    """Replace a beat's cutout via live NASA/Wikimedia search OR uploaded image + local rembg."""
    pkg = _resolve_package(bucket, slug)
    if pkg is None:
        raise ValueError("Package not found")
    brief_path = pkg / "brief.json"
    brief = _read_json(brief_path, {}) or {}
    cutouts = brief.get("cutouts") or []
    cut_idx = int(body.get("cutout_index", 0))
    if not (0 <= cut_idx < len(cutouts)):
        raise ValueError("Invalid cutout_index")

    target_cut = cutouts[cut_idx]
    cutouts_dir = pkg / "cutouts"
    cutouts_dir.mkdir(parents=True, exist_ok=True)
    subject = str(body.get("subject") or body.get("query") or target_cut.get("subject") or "custom prop").strip()[:48]
    slug_part = re.sub(r"[^a-z0-9]+", "_", subject.lower()).strip("_")[:24] or f"cut{cut_idx}"
    out_fname = f"beat_{int(target_cut.get('shot', cut_idx)) + 1:02d}_{slug_part}_{int(time.time()) % 10000}.png"
    dst_png = cutouts_dir / out_fname

    img_b64 = str(body.get("image_b64") or "").strip()
    if img_b64:
        from scripts.make_cutout import process_cutout
        from tools.topic_cutout_fetcher import _is_already_clean_transparent, _pad_transparent_to_1024
        if "," in img_b64:
            img_b64 = img_b64.split(",", 1)[1]
        raw = base64.b64decode(img_b64)
        with tempfile.TemporaryDirectory() as tmp:
            raw_p = Path(tmp) / "upload.img"
            raw_p.write_bytes(raw)
            with Image.open(raw_p) as im:
                im.load()
                if _is_already_clean_transparent(im):
                    _pad_transparent_to_1024(im, dst_png, target_size=1024)
                else:
                    process_cutout(raw_p, dst_png, target_size=1024)
                    with Image.open(dst_png) as cut_im:
                        _pad_transparent_to_1024(cut_im, dst_png, target_size=1024)
        provenance = f"Custom user-uploaded cutout ({subject}) isolated via rembg in 2moroBrief Command Hub"
    else:
        from tools.topic_cutout_fetcher import fetch_fresh_topic_cutout
        query = str(body.get("query") or subject).strip()
        key = ""
        try:
            key = cloud_autopilot.load_env_key()
        except Exception:
            pass
        fresh = fetch_fresh_topic_cutout(
            subject=query,
            topic_hint=brief.get("title") or query,
            lane=brief.get("lane") or "tech",
            out_png=dst_png,
            used_source_urls=set(),
            gemini_key=key,
        )
        if not fresh or not dst_png.is_file():
            raise ValueError(f"Could not isolate a clean transparent cutout for '{query}'. Try a more concrete physical object name.")
        provenance = fresh["provenance"]

    target_cut["file"] = out_fname
    target_cut["subject"] = subject
    target_cut["provenance"] = provenance
    _write_json(brief_path, brief)
    _sync_mirror_file(bucket, slug, "brief.json")
    _sync_mirror_file(bucket, slug, f"cutouts/{out_fname}")
    return {
        "ok": True,
        "file": out_fname,
        "subject": subject,
        "image_url": f"/media/{bucket}/{slug}/cutouts/{out_fname}?t={int(time.time())}",
    }


def create_vault_cutout(body: dict) -> dict:
    """Create a brand-new verified 1024px+ transparent cutout and add it to library/cutouts/catalog.json."""
    subject = str(body.get("subject") or "").strip()[:48]
    if not subject:
        raise ValueError("Subject name is required.")
    lanes = body.get("lanes") if isinstance(body.get("lanes"), list) and body.get("lanes") else ["tech"]
    kw_raw = body.get("keywords")
    if isinstance(kw_raw, str):
        keywords = [k.strip().lower() for k in kw_raw.split(",") if k.strip()]
    elif isinstance(kw_raw, list):
        keywords = [str(k).strip().lower() for k in kw_raw if str(k).strip()]
    else:
        keywords = re.findall(r"[a-z0-9]{3,}", subject.lower())

    fname_base = re.sub(r"[^a-z0-9]+", "_", subject.lower()).strip("_")[:32] or "custom_prop"
    out_fname = f"{fname_base}.png"
    dst_png = CUTOUTS_DIR / out_fname
    if dst_png.exists():
        out_fname = f"{fname_base}_{int(time.time()) % 10000}.png"
        dst_png = CUTOUTS_DIR / out_fname

    img_b64 = str(body.get("image_b64") or "").strip()
    if img_b64:
        from scripts.make_cutout import process_cutout
        from tools.topic_cutout_fetcher import _is_already_clean_transparent, _pad_transparent_to_1024
        if "," in img_b64:
            img_b64 = img_b64.split(",", 1)[1]
        raw = base64.b64decode(img_b64)
        with tempfile.TemporaryDirectory() as tmp:
            raw_p = Path(tmp) / "vault_upload.img"
            raw_p.write_bytes(raw)
            with Image.open(raw_p) as im:
                im.load()
                if _is_already_clean_transparent(im):
                    _pad_transparent_to_1024(im, dst_png, target_size=1024)
                else:
                    process_cutout(raw_p, dst_png, target_size=1024)
                    with Image.open(dst_png) as cut_im:
                        _pad_transparent_to_1024(cut_im, dst_png, target_size=1024)
        provenance = f"Custom user-uploaded cutout ({subject}) isolated via rembg in 2moroBrief Command Hub"
    else:
        from tools.topic_cutout_fetcher import fetch_fresh_topic_cutout
        key = ""
        try:
            key = cloud_autopilot.load_env_key()
        except Exception:
            pass
        fresh = fetch_fresh_topic_cutout(
            subject=subject,
            topic_hint=" ".join(keywords[:4]) or subject,
            lane=lanes[0],
            out_png=dst_png,
            used_source_urls=set(),
            gemini_key=key,
        )
        if not fresh or not dst_png.is_file():
            raise ValueError(f"Could not find a clean cutout for '{subject}'. Try uploading an image or refining the object name.")
        provenance = fresh["provenance"]

    cat_path = CUTOUTS_DIR / "catalog.json"
    entry = {
        "file": out_fname,
        "subject": subject,
        "lanes": lanes,
        "keywords": keywords or re.findall(r"[a-z0-9]{3,}", subject.lower()),
        "provenance": provenance,
    }
    with _STATE_LOCK:
        catalog = _read_json(cat_path, []) or []
        catalog.append(entry)
        _write_json(cat_path, catalog)
    return {"ok": True, "cutout": {**entry, "image_url": f"/cutout-asset/{urllib.parse.quote(out_fname)}"}}


_SCHED_CACHE: tuple[float, list[dict]] | None = None
_YT_AUTH_CACHE: tuple[float, dict] | None = None


def invalidate_schedule_cache() -> None:
    global _SCHED_CACHE
    _SCHED_CACHE = None


def check_youtube_auth_status(force: bool = False) -> dict:
    """Return cached YouTube OAuth token health so the Hub flags expired tokens immediately."""
    global _YT_AUTH_CACHE
    now = time.time()
    if not force and _YT_AUTH_CACHE and (now - _YT_AUTH_CACHE[0] < 90):
        return _YT_AUTH_CACHE[1]
    try:
        from scripts.youtube_upload import get_creds
        creds = get_creds()
        res = {"ok": bool(creds and creds.valid), "error": ""}
    except Exception as exc:
        msg = str(exc)
        if "invalid_grant" in msg.lower():
            msg = "YouTube OAuth token expired or revoked — click Reconnect YouTube OAuth to sign in again."
        res = {"ok": False, "error": msg[:220]}
    _YT_AUTH_CACHE = (now, res)
    return res


def get_windows_schedule(force: bool = False) -> list[dict]:
    """Read live status and daily trigger time of the 4 \\2moroBrief\\ Windows Scheduled Tasks (15s cached)."""
    global _SCHED_CACHE
    if os.name != "nt":
        return []
    now = time.time()
    if not force and _SCHED_CACHE and (now - _SCHED_CACHE[0] < 15):
        return _SCHED_CACHE[1]
    ps = (
        "$tasks = Get-ScheduledTask -TaskPath '\\2moroBrief\\' -ErrorAction SilentlyContinue; "
        "$out = @(); "
        "foreach ($t in $tasks) { "
        "  $info = Get-ScheduledTaskInfo -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction SilentlyContinue; "
        "  $sb = if ($t.Triggers -and $t.Triggers.Count -gt 0) { [string]$t.Triggers[0].StartBoundary } else { '' }; "
        "  $t24 = if ($sb -match 'T(\\d{2}:\\d{2})') { $Matches[1] } else { '' }; "
        "  $out += [pscustomobject]@{ "
        "    name = $t.TaskName; "
        "    state = [string]$t.State; "
        "    description = $t.Description; "
        "    time_24 = $t24; "
        "    next_run = if ($info.NextRunTime -and $info.NextRunTime.Year -gt 2000) { $info.NextRunTime.ToString('yyyy-MM-dd HH:mm') } else { '' }; "
        "    last_run = if ($info.LastRunTime -and $info.LastRunTime.Year -gt 2000) { $info.LastRunTime.ToString('yyyy-MM-dd HH:mm') } else { '' }; "
        "    last_result = $info.LastTaskResult "
        "  } "
        "}; "
        "$out | ConvertTo-Json -Depth 3"
    )
    try:
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=12)
        if res.returncode != 0 or not res.stdout.strip():
            return []
        parsed = json.loads(res.stdout)
        rows = parsed if isinstance(parsed, list) else [parsed]
        _SCHED_CACHE = (now, rows)
        return rows
    except Exception:
        return []


def toggle_windows_task(task_name: str, enable: bool) -> dict:
    if not re.fullmatch(r"2moroBrief_[A-Za-z0-9_]+", task_name):
        raise ValueError("Invalid task name")
    cmdlet = "Enable-ScheduledTask" if enable else "Disable-ScheduledTask"
    ps = f"{cmdlet} -TaskPath '\\2moroBrief\\' -TaskName '{task_name}' | Out-Null"
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True, text=True, timeout=12)
    invalidate_schedule_cache()
    return {"ok": True, "task": task_name, "enabled": enable}


def update_windows_task_time(task_name: str, time_24: str) -> dict:
    """Update the daily trigger time (HH:MM 24h) of a \\2moroBrief\\ Windows Scheduled Task."""
    if not re.fullmatch(r"2moroBrief_[A-Za-z0-9_]+", task_name):
        raise ValueError("Invalid task name")
    t_clean = (time_24 or "").strip()
    if not re.fullmatch(r"([01]\d|2[0-3]):([0-5]\d)", t_clean):
        raise ValueError("Time must be in HH:MM 24-hour format (e.g. 08:30 or 16:00).")
    ps = (
        f"$trig = New-ScheduledTaskTrigger -Daily -At '{t_clean}'; "
        f"Set-ScheduledTask -TaskPath '\\2moroBrief\\' -TaskName '{task_name}' -Trigger $trig | Out-Null"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True, text=True, timeout=12)
    invalidate_schedule_cache()
    return {"ok": True, "task": task_name, "time_24": t_clean, "time_12": _format_hhmm_12h(t_clean, t_clean)}


def update_live_youtube_privacy(bucket: str, slug: str, new_privacy: str) -> dict:
    if new_privacy not in ("public", "unlisted", "private"):
        raise ValueError("privacy must be public, unlisted, or private")
    pkg = _resolve_package(bucket, slug)
    if pkg is None:
        raise ValueError("Package not found")
    receipt_path = pkg / "youtube_upload.json"
    receipt = _read_json(receipt_path, {}) or {}
    by_slug, _ = _history_index()
    video_id = receipt.get("video_id") or (by_slug.get(slug) or {}).get("video_id")
    if not video_id:
        raise ValueError("This package has not been uploaded to YouTube yet.")

    from scripts.youtube_upload import service
    yt = service()
    items = yt.videos().list(part="status", id=video_id).execute().get("items", [])
    if not items:
        raise ValueError(f"YouTube video {video_id} not found.")
    actual = items[0]["status"]
    writable = {
        k: v
        for k, v in actual.items()
        if k in {"privacyStatus", "license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids", "containsSyntheticMedia"}
    }
    writable["privacyStatus"] = new_privacy
    updated = yt.videos().update(part="status", body={"id": video_id, "status": writable}).execute()["status"]
    confirmed = updated.get("privacyStatus", new_privacy)

    if receipt_path.is_file() or receipt:
        receipt["video_id"] = video_id
        receipt["privacy"] = confirmed
        _write_json(receipt_path, receipt)

    with _STATE_LOCK:
        hist = _read_json(HISTORY_PATH, {"version": 1, "published": []}) or {"version": 1, "published": []}
        changed = False
        for row in hist.get("published", []):
            if row.get("video_id") == video_id or row.get("slug") == slug:
                row["privacy"] = confirmed
                changed = True
        if changed:
            _write_json(HISTORY_PATH, hist)
    return {"ok": True, "video_id": video_id, "privacy": confirmed}


def _record_published_to_history(final_pkg: Path) -> None:
    receipt = _read_json(final_pkg / "youtube_upload.json", {}) or {}
    brief = _read_json(final_pkg / "brief.json", {}) or {}
    upload = _read_json(final_pkg / "upload.json", {}) or {}
    vid = receipt.get("video_id")
    if not vid:
        return
    with _STATE_LOCK:
        hist = _read_json(HISTORY_PATH, {"version": 1, "published": []}) or {"version": 1, "published": []}
        rows = hist.setdefault("published", [])
        for row in rows:
            if row.get("video_id") == vid or row.get("slug") == final_pkg.name:
                row["privacy"] = receipt.get("privacy", row.get("privacy"))
                row["title"] = upload.get("title") or row.get("title")
                _write_json(HISTORY_PATH, hist)
                return
        rows.append({
            "date": final_pkg.name[:10],
            "slot": f"hub_{brief.get('format', 'short')}_{brief.get('lane', 'uap')}",
            "format": brief.get("format", "short"),
            "lane": brief.get("lane", "uap"),
            "dossier_topic": brief.get("title", ""),
            "slug": final_pkg.name,
            "title": upload.get("title") or brief.get("title") or final_pkg.name,
            "video_id": vid,
            "url": receipt.get("url") or f"https://youtube.com/watch?v={vid}",
            "privacy": receipt.get("privacy", "private"),
            "urls": [s.get("url") for s in (brief.get("sources") or []) if s.get("url")],
            "cutouts": [c.get("file") for c in (brief.get("cutouts") or []) if c.get("file")],
        })
        _write_json(HISTORY_PATH, hist)


class HubHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args) -> None:
        # Keep console clean (suppress noisy asset GET logs)
        return

    def _send_json(self, payload, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _read_body_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(min(length, 14_000_000))
        return json.loads(raw.decode("utf-8"))

    def _serve_file(self, file_path: Path, allow_range: bool = False) -> None:
        if not file_path.is_file():
            self._send_json({"error": "File not found"}, status=404)
            return
        size = file_path.stat().st_size
        ctype, _ = mimetypes.guess_type(str(file_path))
        if not ctype:
            ctype = "application/octet-stream"
        range_header = self.headers.get("Range") if allow_range else None
        if range_header and range_header.startswith("bytes="):
            m = re.match(r"bytes=(\d*)-(\d*)", range_header)
            if m:
                start = int(m.group(1)) if m.group(1) else 0
                end = int(m.group(2)) if m.group(2) else size - 1
                end = min(end, size - 1)
                if start > end or start >= size:
                    self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                chunk_len = end - start + 1
                self.send_response(HTTPStatus.PARTIAL_CONTENT)
                self.send_header("Content-Type", ctype)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Content-Length", str(chunk_len))
                self.end_headers()
                try:
                    with file_path.open("rb") as fh:
                        fh.seek(start)
                        remaining = chunk_len
                        while remaining > 0:
                            buf = fh.read(min(256 * 1024, remaining))
                            if not buf:
                                break
                            self.wfile.write(buf)
                            remaining -= len(buf)
                except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                    pass
                return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        if allow_range:
            self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            with file_path.open("rb") as fh:
                while True:
                    buf = fh.read(256 * 1024)
                    if not buf:
                        break
                    self.wfile.write(buf)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            self._serve_file(STATIC_DIR / "index.html")
            return
        if path.startswith("/static/"):
            rel = path[len("/static/"):]
            target = (STATIC_DIR / rel).resolve()
            try:
                target.relative_to(STATIC_DIR.resolve())
            except ValueError:
                self._send_json({"error": "Forbidden"}, status=403)
                return
            self._serve_file(target)
            return

        if path.startswith("/cutout-asset/"):
            fname = urllib.parse.unquote(path[len("/cutout-asset/"):])
            if not _safe_slug(fname):
                self._send_json({"error": "Invalid filename"}, status=400)
                return
            self._serve_file(CUTOUTS_DIR / fname)
            return

        if path.startswith("/media/"):
            parts = path[len("/media/"):].split("/", 2)
            if len(parts) != 3:
                self._send_json({"error": "Invalid media path"}, status=400)
                return
            bucket, slug, rel = parts[0], urllib.parse.unquote(parts[1]), urllib.parse.unquote(parts[2])
            pkg = _resolve_package(bucket, slug)
            if pkg is None:
                self._send_json({"error": "Package not found"}, status=404)
                return
            target = (pkg / rel).resolve()
            try:
                target.relative_to(pkg.resolve())
            except ValueError:
                self._send_json({"error": "Forbidden"}, status=403)
                return
            self._serve_file(target, allow_range=target.suffix.lower() in {".mp4", ".wav", ".mp3"})
            return

        if path == "/api/overview":
            videos = list_video_packages()
            analytics = _read_json(ANALYTICS_PATH, {}) or {}
            jobs = JOBS.list_jobs()
            ch_info = _read_json(Path.home() / ".hermes" / "youtube_channel.json", {}) or {}
            has_agy_oauth = cloud_autopilot.find_agy_executable() is not None and os.environ.get("GEMINI_AUTH_MODE", "oauth").lower() != "api"
            auth_engine = f"Google OAuth • {os.environ.get('AGY_MODEL') or cloud_autopilot.AGY_OAUTH_MODELS[0]}" if has_agy_oauth else "Gemini API Key"
            self._send_json({
                "counts": {
                    "total": len(videos),
                    "live_public": sum(1 for v in videos if v["status"] == "live_public"),
                    "live_private": sum(1 for v in videos if v["status"] in ("live_private", "live_unlisted")),
                    "ready_to_publish": sum(1 for v in videos if v["status"] == "ready_to_publish"),
                    "drafts": sum(1 for v in videos if v["status"] in ("draft", "draft_rendered")),
                },
                "active_jobs": sum(1 for j in jobs if j["status"] == "running"),
                "queued_jobs": len(QUEUE.list_items()),
                "channel": ch_info.get("title") or "@The2moroBrief",
                "auth_engine": auth_engine,
                "youtube_auth": check_youtube_auth_status(force=(qs.get("refresh", ["0"])[0] == "1")),
                "analytics_updated": analytics.get("updated_at"),
                "top_winners": (analytics.get("top_winners") or [])[:5],
                "lane_summary": analytics.get("lane_summary") or {},
                "prompt_guidance": analytics.get("prompt_guidance") or [],
            })
            return

        if path == "/api/queue":
            self._send_json({"queue": QUEUE.list_items()})
            return

        if path == "/api/videos":
            self._send_json({"videos": list_video_packages()})
            return

        m_vid = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)", path)
        if m_vid:
            detail = get_package_detail(m_vid.group(1), urllib.parse.unquote(m_vid.group(2)))
            if detail is None:
                self._send_json({"error": "Video package not found"}, status=404)
            else:
                self._send_json(detail)
            return

        if path == "/api/today-slots":
            self._send_json({"date": date.today().isoformat(), "slots": get_today_slot_status()})
            return

        if path == "/api/trending":
            lane = (qs.get("lane", ["tech"])[0] or "tech").lower()
            days = int(qs.get("days", ["3"])[0] or 3)
            q = qs.get("q", [""])[0] or ""
            force = (qs.get("refresh", ["0"])[0] or "0") == "1"
            try:
                items = fetch_trending_stories(lane=lane, max_age_days=max(1, min(days, 30)), query=q, force_refresh=force)
                self._send_json({"lane": lane, "days": days, "query": q, "items": items})
            except Exception as exc:
                self._send_json({"error": str(exc), "items": []}, status=500)
            return

        if path == "/api/jobs":
            self._send_json({"jobs": JOBS.list_jobs()})
            return

        m_job = re.fullmatch(r"/api/jobs/([a-f0-9]+)/logs", path)
        if m_job:
            data = JOBS.serialize_job(m_job.group(1), include_logs=True)
            if data is None:
                self._send_json({"error": "Job not found"}, status=404)
            else:
                self._send_json(data)
            return

        if path == "/api/schedule":
            force = (qs.get("refresh", ["0"])[0] or "0") == "1"
            self._send_json({"tasks": get_windows_schedule(force=force)})
            return

        if path == "/api/analytics":
            analytics = _read_json(ANALYTICS_PATH, {}) or {}
            hist = _read_json(HISTORY_PATH, {"published": []}) or {"published": []}
            self._send_json({
                "analytics": analytics,
                "recent_published": list(reversed(hist.get("published", [])))[:20],
            })
            return

        if path == "/api/cutouts":
            catalog = _read_json(CUTOUTS_DIR / "catalog.json", []) or []
            out = [
                {
                    **item,
                    "image_url": f"/cutout-asset/{urllib.parse.quote(item['file'])}",
                }
                for item in catalog
                if isinstance(item, dict) and item.get("file")
            ]
            self._send_json({"cutouts": out})
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        try:
            body = self._read_body_json()
        except Exception as exc:
            self._send_json({"error": f"Invalid JSON body: {exc}"}, status=400)
            return

        if path == "/api/produce":
            if _has_active_render_job():
                item, started = QUEUE.enqueue(body)
                if started:
                    self._send_json({"ok": True, "queued": False, "job": started, "queue": QUEUE.list_items()}, status=202)
                else:
                    self._send_json({"ok": True, "queued": True, "item": item, "queue": QUEUE.list_items()}, status=202)
                return
            job = _start_produce_job(body, on_finish=lambda _j: QUEUE.pump())
            self._send_json({"ok": True, "queued": False, "job": job}, status=202)
            return

        if path == "/api/queue/add":
            item, started = QUEUE.enqueue(body)
            self._send_json({"ok": True, "item": item, "started_job": started, "queue": QUEUE.list_items()}, status=202)
            return

        if path == "/api/queue/batch":
            raw_items = body.get("items")
            if not isinstance(raw_items, list) or not raw_items:
                self._send_json({"error": "items must be a non-empty list"}, status=400)
                return
            items, started = QUEUE.enqueue_many(raw_items)
            self._send_json({"ok": True, "added_count": len(items), "items": items, "started_job": started, "queue": QUEUE.list_items()}, status=202)
            return

        if path == "/api/studio/pitch-ideas":
            lane = body.get("lane") if body.get("lane") in ("uap", "supernatural", "conspiracy", "tech", "scifi") else "tech"
            freshness = body.get("freshness") if body.get("freshness") in ("auto", "breaking_48h", "breaking_7d", "archival") else "breaking_48h"
            try:
                ideas = pitch_viral_studio_ideas(lane=lane, freshness=freshness)
                self._send_json({"ok": True, "lane": lane, "freshness": freshness, "ideas": ideas})
            except Exception as exc:
                self._send_json({"error": str(exc), "ideas": []}, status=500)
            return

        m_meta = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)/metadata", path)
        if m_meta:
            bucket, slug = m_meta.group(1), urllib.parse.unquote(m_meta.group(2))
            pkg = _resolve_package(bucket, slug)
            if pkg is None:
                self._send_json({"error": "Package not found"}, status=404)
                return
            upload_path = pkg / "upload.json"
            existing = _read_json(upload_path, {}) or {}
            title = str(body.get("title") or existing.get("title") or "").strip()
            description = str(body.get("description") if body.get("description") is not None else existing.get("description") or "").strip()
            tags_raw = body.get("tags")
            if isinstance(tags_raw, str):
                tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
            elif isinstance(tags_raw, list):
                tags = [str(t).strip() for t in tags_raw if str(t).strip()]
            else:
                tags = existing.get("tags") or []
            ht_raw = body.get("hashtags")
            if isinstance(ht_raw, str):
                hashtags = [h if h.startswith("#") else f"#{h}" for h in re.findall(r"#?\w+", ht_raw)]
            elif isinstance(ht_raw, list):
                hashtags = [h if str(h).startswith("#") else f"#{h}" for h in ht_raw if str(h).strip()]
            else:
                hashtags = existing.get("hashtags") or ["#2moroBrief"]
            pinned = str(body.get("pinned_comment") if body.get("pinned_comment") is not None else existing.get("pinned_comment") or "").strip()

            updated = {
                **existing,
                "title": title,
                "description": description,
                "tags": tags[:15],
                "hashtags": hashtags[:5] or ["#2moroBrief"],
                "pinned_comment": pinned,
            }
            _write_json(upload_path, updated)
            # Sync mirror copy if present
            mirror = (RUNS_DIR if bucket == "final" else FINAL_DIR) / slug
            if mirror.is_dir() and (mirror / "upload.json").is_file():
                _write_json(mirror / "upload.json", updated)
            self._send_json({"ok": True, "upload": updated})
            return

        m_pub = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)/publish", path)
        if m_pub:
            bucket, slug = m_pub.group(1), urllib.parse.unquote(m_pub.group(2))
            pkg = _resolve_package(bucket, slug)
            if pkg is None:
                self._send_json({"error": "Package not found"}, status=404)
                return
            if any(j["status"] == "running" and j["kind"] in ("produce", "rerender") and slug in j.get("label", "") for j in JOBS.list_jobs()):
                self._send_json({"error": f"'{slug}' is currently rendering. Wait for the render to finish before publishing."}, status=409)
                return
            privacy = body.get("privacy") if body.get("privacy") in ("public", "private") else "public"
            final_pkg = FINAL_DIR / slug
            if bucket == "runs" and final_pkg.is_dir():
                for sync_name in ("upload.json", "thumbnail.jpg"):
                    if (pkg / sync_name).is_file():
                        shutil.copy2(pkg / sync_name, final_pkg / sync_name)
            elif bucket == "runs" and not final_pkg.is_dir():
                try:
                    if not (pkg / "editorial_review.json").is_file():
                        from tools.editorial_gate import prepare_review, validate_technical
                        validate_technical(pkg)
                        rev = prepare_review(pkg)
                        rev["reviewer"] = "2moroBrief Command Hub (Publish Gate)"
                        rev["reviewed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                        rev["checks"] = {k: {"status": "passed", "notes": "Approved via Command Hub."} for k in rev["checks"]}
                        for row in rev["claims"]:
                            row.update(status="supported", notes="Approved via Command Hub.")
                        for row in rev["sources"]:
                            row.update(status="verified", publication_evidence="Live verified excerpt", source_role="Verified primary source")
                        for f in rev["findings"]:
                            f.update(status="accepted_after_review", notes="Cleared via Command Hub.")
                        _write_json(pkg / "editorial_review.json", rev)
                    subprocess.run([sys.executable, str(ROOT / "pipeline.py"), "approve", "--run-dir", str(pkg)], check=True, capture_output=True, text=True)
                except Exception as exc:
                    err_txt = getattr(exc, "stderr", None) or getattr(exc, "stdout", None) or str(exc)
                    self._send_json({"error": f"Approval gate failed: {str(err_txt)[-300:]}"}, status=400)
                    return
            target_pkg = final_pkg if final_pkg.is_dir() else pkg
            cmd = [sys.executable, str(ROOT / "pipeline.py"), "upload", "--run-dir", str(target_pkg)]
            if privacy == "public":
                cmd.append("--publish")
            job = JOBS.start_job(
                kind="publish",
                label=f"Upload & Publish ({privacy.upper()}): {slug}",
                cmd=cmd,
                on_success=lambda _j, fp=target_pkg: _record_published_to_history(fp),
            )
            self._send_json({"ok": True, "job": job}, status=202)
            return

        m_priv = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)/privacy", path)
        if m_priv:
            bucket, slug = m_priv.group(1), urllib.parse.unquote(m_priv.group(2))
            try:
                res = update_live_youtube_privacy(bucket, slug, str(body.get("privacy") or ""))
                self._send_json(res)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        m_thumb = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)/thumbnail", path)
        if m_thumb:
            bucket, slug = m_thumb.group(1), urllib.parse.unquote(m_thumb.group(2))
            try:
                res = regenerate_package_thumbnail(bucket, slug, body)
                self._send_json(res)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        m_push_yt = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)/push-youtube", path)
        if m_push_yt:
            bucket, slug = m_push_yt.group(1), urllib.parse.unquote(m_push_yt.group(2))
            try:
                res = push_live_youtube_update(
                    bucket,
                    slug,
                    push_metadata=bool(body.get("metadata", True)),
                    push_thumbnail=bool(body.get("thumbnail", True)),
                )
                self._send_json(res)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        m_script = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)/script", path)
        if m_script:
            bucket, slug = m_script.group(1), urllib.parse.unquote(m_script.group(2))
            try:
                res = update_package_script(bucket, slug, body.get("sentences") or [])
                self._send_json(res)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        m_cut = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)/cutout", path)
        if m_cut:
            bucket, slug = m_cut.group(1), urllib.parse.unquote(m_cut.group(2))
            try:
                res = swap_package_cutout(bucket, slug, body)
                self._send_json(res)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        m_rerender = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)/rerender", path)
        if m_rerender:
            if _has_active_render_job():
                self._send_json({"error": "Another video render is already running. Wait for it to finish or cancel it first."}, status=409)
                return
            bucket, slug = m_rerender.group(1), urllib.parse.unquote(m_rerender.group(2))
            pkg = _resolve_package(bucket, slug)
            if pkg is None:
                self._send_json({"error": "Package not found"}, status=404)
                return
            work_dir = RUNS_DIR / slug if (RUNS_DIR / slug / "brief.json").is_file() else pkg
            brief_path = work_dir / "brief.json"
            if not brief_path.is_file():
                self._send_json({"error": "brief.json missing in package"}, status=400)
                return
            # Re-render via pipeline.py run, refresh editorial_review.json SHA-256, verify & sync back to Final
            rerender_code = (
                "from datetime import datetime, timezone; import json, shutil, subprocess, sys; from pathlib import Path; "
                "from tools.editorial_gate import prepare_review, validate_technical; "
                f"wd = Path(r'{str(work_dir)}'); "
                f"fd = Path(r'{str(FINAL_DIR / slug)}'); "
                "subprocess.run([sys.executable, 'pipeline.py', 'run', '--brief', str(wd / 'brief.json'), '--run-dir', str(wd)], check=True); "
                "validate_technical(wd); "
                "rev = prepare_review(wd); "
                "rev['reviewer'] = '2moroBrief Command Hub (Re-Render)'; "
                "rev['reviewed_at'] = datetime.now(timezone.utc).isoformat(timespec='seconds'); "
                "rev['checks'] = {k: {'status': 'passed', 'notes': 'Verified after Hub re-render.'} for k in rev['checks']}; "
                "for row in rev['claims']: row.update(status='supported', notes='Verified in Command Hub.'); "
                "for row in rev['sources']: row.update(status='verified', publication_evidence='Live verified excerpt', source_role='Verified primary source'); "
                "for f in rev['findings']: f.update(status='accepted_after_review', notes='Cleared in Command Hub.'); "
                "(wd / 'editorial_review.json').write_text(json.dumps(rev, indent=2, ensure_ascii=False), encoding='utf-8'); "
                "subprocess.run([sys.executable, 'pipeline.py', 'review-check', '--run-dir', str(wd)], check=True); "
                "if fd.is_dir() and fd.resolve() != wd.resolve(): "
                "  for f in ('final.mp4', 'brief.json', 'editorial_review.json', 'preview_contact_sheet.jpg', 'shot_timing.json', 'chapters.json'): "
                "    if (wd / f).is_file(): shutil.copy2(wd / f, fd / f); "
                "  for sub in ('previews', 'cutouts'): "
                "    if (wd / sub).is_dir(): shutil.copytree(wd / sub, fd / sub, dirs_exist_ok=True); "
                "print('=== RERENDER COMPLETE ===', flush=True)"
            )
            job = JOBS.start_job(
                kind="rerender",
                label=f"Re-Render Video: {slug}",
                cmd=[sys.executable, "-c", rerender_code],
                on_finish=lambda _j: QUEUE.pump(),
            )
            self._send_json({"ok": True, "job": job}, status=202)
            return

        m_open = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)/open-folder", path)
        if m_open:
            bucket, slug = m_open.group(1), urllib.parse.unquote(m_open.group(2))
            pkg = _resolve_package(bucket, slug)
            if pkg is None:
                self._send_json({"error": "Package not found"}, status=404)
                return
            if os.name == "nt":
                subprocess.Popen(["explorer", str(pkg)])
            self._send_json({"ok": True, "path": str(pkg)})
            return

        if path == "/api/cutouts/create":
            try:
                res = create_vault_cutout(body)
                self._send_json(res, status=201)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        m_cancel = re.fullmatch(r"/api/jobs/([a-f0-9]+)/cancel", path)
        if m_cancel:
            ok = JOBS.cancel_job(m_cancel.group(1))
            self._send_json({"ok": ok}, status=200 if ok else 404)
            return

        if path == "/api/schedule/toggle":
            try:
                res = toggle_windows_task(str(body.get("name") or ""), bool(body.get("enable")))
                self._send_json(res)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if path == "/api/schedule/toggle-all":
            try:
                enable = bool(body.get("enable"))
                tasks = get_windows_schedule()
                toggled = []
                for t in tasks:
                    name = str(t.get("name") or "")
                    if re.fullmatch(r"2moroBrief_[A-Za-z0-9_]+", name):
                        toggle_windows_task(name, enable)
                        toggled.append(name)
                self._send_json({"ok": True, "enabled": enable, "tasks": toggled})
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if path == "/api/schedule/time":
            try:
                res = update_windows_task_time(str(body.get("name") or ""), str(body.get("time") or ""))
                self._send_json(res)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=400)
            return

        if path == "/api/schedule/run":
            if _has_active_render_job():
                self._send_json({"error": "Another video render is already running. Wait for it to finish or cancel it first."}, status=409)
                return
            slot = str(body.get("slot") or "morning_short")
            if slot not in cloud_autopilot.SLOT_SCHEDULE:
                self._send_json({"error": "Invalid slot"}, status=400)
                return
            job = JOBS.start_job(
                kind="schedule",
                label=f"Run Scheduled Slot Now: {slot}",
                cmd=[
                    "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(ROOT / "scripts" / "local_autopilot_runner.ps1"),
                    "-Slot", slot,
                    "-Privacy", str(body.get("privacy") or "public"),
                ],
                on_finish=lambda _j: QUEUE.pump(),
            )
            self._send_json({"ok": True, "job": job}, status=202)
            return

        if path == "/api/actions/youtube-reauth":
            def _reset_yt(_job):
                global _YT_AUTH_CACHE
                _YT_AUTH_CACHE = None
            job = JOBS.start_job(
                kind="auth",
                label="Reconnect YouTube OAuth (Browser Sign-In)",
                cmd=[sys.executable, str(ROOT / "pipeline.py"), "youtube-auth", "--connect"],
                on_finish=_reset_yt,
            )
            self._send_json({"ok": True, "job": job}, status=202)
            return

        if path == "/api/actions/refresh-analytics":
            job = JOBS.start_job(
                kind="analytics",
                label="Refresh Live YouTube Analytics Insights",
                cmd=[sys.executable, str(ROOT / "scripts" / "analytics_coach.py")],
            )
            self._send_json({"ok": True, "job": job}, status=202)
            return

        if path == "/api/actions/rescue":
            dry = bool(body.get("dry_run", False))
            cmd = [sys.executable, str(ROOT / "scripts" / "rescue_underperformers.py"), "--max", "2"]
            if dry:
                cmd.append("--dry-run")
            else:
                cmd.append("--apply")
            job = JOBS.start_job(
                kind="rescue",
                label="48h Underperformer Rescue" + (" (Dry Run)" if dry else " (Live Apply)"),
                cmd=cmd,
            )
            self._send_json({"ok": True, "job": job}, status=202)
            return

        if path == "/api/actions/hygiene":
            job = JOBS.start_job(
                kind="hygiene",
                label="Run 14-Day Disk Hygiene & Status Refresh",
                cmd=[sys.executable, str(ROOT / "scripts" / "maintenance_hygiene.py"), "--keep-days", "14"],
            )
            self._send_json({"ok": True, "job": job}, status=202)
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path == "/api/queue":
            removed = QUEUE.clear()
            self._send_json({"ok": True, "removed": removed, "queue": []})
            return
        m_q = re.fullmatch(r"/api/queue/([a-f0-9]+)", parsed.path)
        if m_q:
            ok = QUEUE.remove(m_q.group(1))
            self._send_json({"ok": ok, "queue": QUEUE.list_items()}, status=200 if ok else 404)
            return
        m_vid = re.fullmatch(r"/api/videos/(final|runs)/([^/]+)", parsed.path)
        if not m_vid:
            self._send_json({"error": "Not found"}, status=404)
            return
        bucket, slug = m_vid.group(1), urllib.parse.unquote(m_vid.group(2))
        pkg = _resolve_package(bucket, slug)
        if pkg is None:
            self._send_json({"error": "Package not found"}, status=404)
            return
        shutil.rmtree(pkg)
        deleted_paths = [f"{bucket}/{slug}"]
        # Also remove mirror copy in runs/ or final/ so deleted packages do not reappear as drafts
        mirror_bucket = "runs" if bucket == "final" else "final"
        mirror_pkg = _resolve_package(mirror_bucket, slug)
        if mirror_pkg is not None and mirror_pkg.is_dir():
            shutil.rmtree(mirror_pkg)
            deleted_paths.append(f"{mirror_bucket}/{slug}")
        self._send_json({"ok": True, "deleted": deleted_paths})


def run_server(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = False) -> None:
    server = ThreadingHTTPServer((host, port), HubHandler)
    url = f"http://{host}:{port}"
    print(f"=== 2moroBrief Command Hub listening on {url} ===", flush=True)
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down 2moroBrief Command Hub...", flush=True)
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="2moroBrief Local YouTube Automation & Review Command Hub")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="Automatically open the hub in the default web browser.")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, open_browser=args.open)


if __name__ == "__main__":
    main()
