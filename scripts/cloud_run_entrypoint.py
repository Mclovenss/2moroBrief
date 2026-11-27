"""Google Cloud Run Jobs entrypoint for 2moroBrief Always-Free Autopilot.

Responsibilities:
  1. Unpack YouTube OAuth JSON files from Secret Manager env vars into $HOME/.hermes/
     with 0600 permissions (never prints secrets).
  2. Pull and merge cloud_history.json from Google Cloud Storage (GCS_STATE_BUCKET)
     so topic & cutout cooldowns persist across stateless Cloud Run executions.
  3. Map the current UTC hour to the right daily slot when AUTOPILOT_SLOT is auto/unset,
     letting ONE Always-Free Cloud Scheduler job (`0 2,14,18,22 * * *`) drive all 4 slots.
  4. Run pipeline.py doctor, pipeline.py youtube-auth, and scripts/cloud_autopilot.py.
  5. Upload updated cloud_history.json back to GCS on non-dry-run completions.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

VALID_SLOTS = ("morning_short", "midday_longform", "afternoon_short", "evening_short")
VALID_FORMATS = ("short", "longform")
VALID_LANES = ("uap", "supernatural", "conspiracy", "tech", "scifi")
VALID_PRIVACY = ("public", "private", "dry_run")


def resolve_slot_for_utc(now_utc: datetime, explicit_slot: str | None = None) -> str:
    """Resolve daily slot from explicit override or current UTC hour.

    Mountain Time (UTC-7) schedule:
      - 14:00 UTC (7:00 AM MT) -> morning_short
      - 18:00 UTC (11:00 AM MT) -> midday_longform
      - 22:00 UTC (3:00 PM MT) -> afternoon_short
      - 02:00 UTC (7:00 PM MT) -> evening_short
    """
    raw = (explicit_slot or "").strip().lower()
    if raw and raw != "auto":
        if raw not in VALID_SLOTS:
            raise ValueError(f"Unsupported AUTOPILOT_SLOT {explicit_slot!r}; expected one of {VALID_SLOTS}")
        return raw

    hour = now_utc.astimezone(timezone.utc).hour
    if 13 <= hour <= 15:
        return "morning_short"
    if 17 <= hour <= 19:
        return "midday_longform"
    if 21 <= hour <= 23:
        return "afternoon_short"
    if 0 <= hour <= 4:
        return "evening_short"
    return "morning_short"


def configure_youtube_credentials(home_dir: Path | None = None, env: dict[str, str] | None = None) -> Path:
    """Materialize ~/.hermes/youtube_*.json from Secret Manager env vars."""
    source_env = os.environ if env is None else env
    hermes_dir = (home_dir or Path.home()) / ".hermes"
    hermes_dir.mkdir(parents=True, exist_ok=True)

    files: dict[str, str] = {}
    bundle_raw = (source_env.get("YOUTUBE_AUTH_BUNDLE_JSON") or "").strip()
    if bundle_raw:
        bundle = json.loads(bundle_raw)
        if not isinstance(bundle, dict):
            raise ValueError("YOUTUBE_AUTH_BUNDLE_JSON must be a JSON object.")
        for name in ("youtube_token.json", "youtube_client.json", "youtube_channel.json"):
            val = bundle.get(name)
            if val is not None:
                files[name] = val if isinstance(val, str) else json.dumps(val, indent=2)

    individual_map = {
        "youtube_token.json": "YOUTUBE_TOKEN_JSON",
        "youtube_client.json": "YOUTUBE_CLIENT_JSON",
        "youtube_channel.json": "YOUTUBE_CHANNEL_JSON",
    }
    for filename, env_name in individual_map.items():
        val = (source_env.get(env_name) or "").strip()
        if val:
            files[filename] = val

    required = ("youtube_token.json", "youtube_client.json")
    missing = [name for name in required if name not in files or not files[name].strip()]
    if missing:
        raise RuntimeError(
            "Missing YouTube OAuth credentials in environment: "
            + ", ".join(missing)
            + ". Provide YOUTUBE_AUTH_BUNDLE_JSON or YOUTUBE_TOKEN_JSON/YOUTUBE_CLIENT_JSON."
        )

    for filename, content in files.items():
        dest = hermes_dir / filename
        dest.write_text(content, encoding="utf-8")
        try:
            os.chmod(dest, 0o600)
        except OSError:
            pass
    return hermes_dir


def _entry_key(entry: dict) -> str:
    video_id = str(entry.get("video_id") or "").strip()
    if video_id:
        return f"vid:{video_id}"
    slug = str(entry.get("slug") or "").strip()
    if slug:
        return f"slug:{slug}"
    return f"title:{str(entry.get('date') or '')}:{str(entry.get('title') or '').strip().lower()}"


def merge_histories(local_data: dict, remote_data: dict) -> dict:
    """Merge baked-in repo cloud_history.json with remote GCS cloud_history.json."""
    merged: list[dict] = []
    seen: set[str] = set()
    for src in (local_data, remote_data):
        for item in (src or {}).get("published", []):
            if not isinstance(item, dict):
                continue
            key = _entry_key(item)
            if key in seen:
                continue
            seen.add(key)
            merged.append(item)
    return {"version": 1, "published": merged}


def _get_gcs_access_token() -> str:
    import google.auth
    from google.auth.transport.requests import Request

    creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/devstorage.read_write"])
    creds.refresh(Request())
    if not creds.token:
        raise RuntimeError("Failed to obtain Google Cloud access token for GCS state sync.")
    return creds.token


def sync_history_from_gcs(bucket: str, object_name: str, local_path: Path) -> None:
    """Download remote cloud_history.json from GCS and merge with local copy."""
    token = _get_gcs_access_token()
    encoded_obj = urllib.parse.quote(object_name, safe="")
    url = f"https://storage.googleapis.com/storage/v1/b/{bucket}/o/{encoded_obj}?alt=media"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})

    local_data = (
        json.loads(local_path.read_text(encoding="utf-8-sig"))
        if local_path.is_file()
        else {"version": 1, "published": []}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            remote_data = json.loads(resp.read().decode("utf-8-sig"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            print(f"[gcs] No existing gs://{bucket}/{object_name}; seeding from container history.", flush=True)
            upload_history_to_gcs(bucket, object_name, local_path)
            return
        raise

    merged = merge_histories(local_data, remote_data)
    tmp = local_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(local_path)
    print(f"[gcs] Synced {len(merged['published'])} history records from gs://{bucket}/{object_name}", flush=True)


def upload_history_to_gcs(bucket: str, object_name: str, local_path: Path) -> None:
    """Upload updated cloud_history.json back to GCS."""
    token = _get_gcs_access_token()
    encoded_obj = urllib.parse.quote(object_name, safe="")
    url = f"https://storage.googleapis.com/upload/storage/v1/b/{bucket}/o?uploadType=media&name={encoded_obj}"
    payload = local_path.read_bytes()
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        if resp.status not in (200, 201):
            raise RuntimeError(f"Unexpected GCS upload status {resp.status}")
    print(f"[gcs] Persisted cloud_history.json to gs://{bucket}/{object_name}", flush=True)


def build_autopilot_args(env: dict[str, str], now_utc: datetime | None = None) -> tuple[list[str], str]:
    """Build CLI args for scripts/cloud_autopilot.py from environment overrides."""
    now = now_utc or datetime.now(timezone.utc)
    slot = resolve_slot_for_utc(now, env.get("AUTOPILOT_SLOT"))
    privacy = (env.get("AUTOPILOT_PRIVACY") or "public").strip().lower()
    if privacy not in VALID_PRIVACY:
        raise ValueError(f"Unsupported AUTOPILOT_PRIVACY {privacy!r}; expected one of {VALID_PRIVACY}")

    args = ["--slot", slot, "--privacy", privacy]
    fmt = (env.get("AUTOPILOT_FORMAT") or "").strip().lower()
    if fmt and fmt != "auto":
        if fmt not in VALID_FORMATS:
            raise ValueError(f"Unsupported AUTOPILOT_FORMAT {fmt!r}")
        args.extend(["--format", fmt])
    lane = (env.get("AUTOPILOT_LANE") or "").strip().lower()
    if lane and lane != "auto":
        if lane not in VALID_LANES:
            raise ValueError(f"Unsupported AUTOPILOT_LANE {lane!r}")
        args.extend(["--lane", lane])
    return args, privacy


def main() -> None:
    configure_youtube_credentials()

    bucket = (os.environ.get("GCS_STATE_BUCKET") or "").strip()
    object_name = (os.environ.get("GCS_HISTORY_OBJECT") or "cloud_history.json").strip()
    history_path = ROOT / "cloud_history.json"
    if bucket:
        sync_history_from_gcs(bucket, object_name, history_path)

    py = sys.executable
    subprocess.run([py, str(ROOT / "pipeline.py"), "doctor"], check=True)
    subprocess.run([py, str(ROOT / "pipeline.py"), "youtube-auth"], check=True)

    args, privacy = build_autopilot_args(dict(os.environ))
    print(f"[cloud-run] Launching cloud_autopilot.py {' '.join(args)}", flush=True)
    subprocess.run([py, str(ROOT / "scripts" / "cloud_autopilot.py"), *args], check=True)

    if bucket and privacy != "dry_run" and history_path.is_file():
        upload_history_to_gcs(bucket, object_name, history_path)


if __name__ == "__main__":
    main()
