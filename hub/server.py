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
from collections import deque
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
import webbrowser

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

STAGE_PATTERNS: list[tuple[str, int, str]] = [
    ("Probing single-topic candidates", 12, "Probing Live Sources (3x Retina)"),
    ("[VERIFIED ", 22, "Verifying Live Article Passages"),
    ("[STORY EDITOR]", 34, "Storytelling & Story Editor Polish"),
    ("Stage 1/4: capturing screenshots", 46, "Capturing 3x Retina Broadsheet Evidence"),
    ("captured ", 54, "Evidence Captures Verified"),
    ("Stage 3/4: deriving frame-exact", 66, "Kokoro Voice & Word Alignment"),
    ("Aligning caption words", 72, "Aligning Captions & Cutouts"),
    ("rendering via Remotion", 80, "Rendering Broadcast HD Video"),
    ("generating preview stills", 88, "Generating QC Preview Stills"),
    ("=== APPROVED:", 94, "Editorial Audit & Final Promotion"),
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
    beats = []
    for i, sent in enumerate(sentences):
        src = sources[i] if i < len(sources) else {}
        beats.append({
            "index": i + 1,
            "sentence": sent,
            "publisher": src.get("publisher", ""),
            "date": src.get("date", ""),
            "url": src.get("url", ""),
            "excerpt": src.get("excerpt", ""),
            "claim": src.get("claim", ""),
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


def fetch_trending_stories(lane: str = "tech", max_age_days: int = 3, query: str = "") -> list[dict]:
    """Pull fresh breaking journalism right now from direct publisher RSS + optional Bing News query."""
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
    items.sort(key=lambda r: (r["already_used"], r["date"]), reverse=False)
    # Sort unused first, then newest date first
    items.sort(key=lambda r: (1 if r["already_used"] else 0, -(int(r["date"].replace("-", "")) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["date"]) else 0)))
    return items[:24]


def get_windows_schedule() -> list[dict]:
    """Read live status of the 4 \2moroBrief\ Windows Scheduled Tasks."""
    if os.name != "nt":
        return []
    ps = (
        "$tasks = Get-ScheduledTask -TaskPath '\\2moroBrief\\' -ErrorAction SilentlyContinue; "
        "$out = @(); "
        "foreach ($t in $tasks) { "
        "  $info = Get-ScheduledTaskInfo -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction SilentlyContinue; "
        "  $out += [pscustomobject]@{ "
        "    name = $t.TaskName; "
        "    state = [string]$t.State; "
        "    description = $t.Description; "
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
        return parsed if isinstance(parsed, list) else [parsed]
    except Exception:
        return []


def toggle_windows_task(task_name: str, enable: bool) -> dict:
    if not re.fullmatch(r"2moroBrief_[A-Za-z0-9_]+", task_name):
        raise ValueError("Invalid task name")
    cmdlet = "Enable-ScheduledTask" if enable else "Disable-ScheduledTask"
    ps = f"{cmdlet} -TaskPath '\\2moroBrief\\' -TaskName '{task_name}' | Out-Null"
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, capture_output=True, text=True, timeout=12)
    return {"ok": True, "task": task_name, "enabled": enable}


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
        raw = self.rfile.read(min(length, 2_000_000))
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
                with file_path.open("rb") as fh:
                    fh.seek(start)
                    remaining = chunk_len
                    while remaining > 0:
                        buf = fh.read(min(256 * 1024, remaining))
                        if not buf:
                            break
                        self.wfile.write(buf)
                        remaining -= len(buf)
                return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        if allow_range:
            self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        with file_path.open("rb") as fh:
            while True:
                buf = fh.read(256 * 1024)
                if not buf:
                    break
                self.wfile.write(buf)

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
            self._send_json({
                "counts": {
                    "total": len(videos),
                    "live_public": sum(1 for v in videos if v["status"] == "live_public"),
                    "live_private": sum(1 for v in videos if v["status"] in ("live_private", "live_unlisted")),
                    "ready_to_publish": sum(1 for v in videos if v["status"] == "ready_to_publish"),
                    "drafts": sum(1 for v in videos if v["status"] in ("draft", "draft_rendered")),
                },
                "active_jobs": sum(1 for j in jobs if j["status"] == "running"),
                "analytics_updated": analytics.get("updated_at"),
                "top_winners": (analytics.get("top_winners") or [])[:5],
                "lane_summary": analytics.get("lane_summary") or {},
                "prompt_guidance": analytics.get("prompt_guidance") or [],
            })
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

        if path == "/api/trending":
            lane = (qs.get("lane", ["tech"])[0] or "tech").lower()
            days = int(qs.get("days", ["3"])[0] or 3)
            q = qs.get("q", [""])[0] or ""
            try:
                items = fetch_trending_stories(lane=lane, max_age_days=max(1, min(days, 30)), query=q)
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
            self._send_json({"tasks": get_windows_schedule()})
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
            fmt = body.get("format") if body.get("format") in ("short", "longform") else "short"
            lane = body.get("lane") if body.get("lane") in ("uap", "supernatural", "conspiracy", "tech", "scifi") else "tech"
            freshness = body.get("freshness") if body.get("freshness") in ("auto", "breaking_48h", "breaking_7d", "archival") else "breaking_48h"
            mode = body.get("mode") if body.get("mode") in ("draft", "private", "public") else "draft"
            privacy = "dry_run" if mode == "draft" else mode
            topic = str(body.get("topic") or "").strip()
            source_url = str(body.get("source_url") or "").strip()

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
            job = JOBS.start_job(
                kind="produce",
                label=f"Create {fmt.upper()} ({lane.upper()}, {freshness}, {mode}){label_topic}",
                cmd=cmd,
            )
            self._send_json({"ok": True, "job": job}, status=202)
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
            privacy = body.get("privacy") if body.get("privacy") in ("public", "private") else "public"
            final_pkg = FINAL_DIR / slug
            if bucket == "runs" and not final_pkg.is_dir():
                try:
                    subprocess.run([sys.executable, str(ROOT / "pipeline.py"), "approve", "--run-dir", str(pkg)], check=True, capture_output=True, text=True)
                except subprocess.CalledProcessError as exc:
                    self._send_json({"error": f"Approval gate failed: {(exc.stderr or exc.stdout or str(exc))[-300:]}"}, status=400)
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

        if path == "/api/schedule/run":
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
            cmd = [sys.executable, str(ROOT / "scripts" / "rescue_underperformers.py"), "--max-rescues", "2"]
            if dry:
                cmd.append("--dry-run")
            job = JOBS.start_job(
                kind="rescue",
                label="Run 48h Underperformer Title/Thumb Rescue" + (" (Dry Run)" if dry else ""),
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
        self._send_json({"ok": True, "deleted": f"{bucket}/{slug}"})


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
