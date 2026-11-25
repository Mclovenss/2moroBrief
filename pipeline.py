"""
2moroBrief autonomous pipeline (Phase 2: Remotion render backend).

This script does the MECHANICAL, deterministic parts of production headlessly:
  - capture screenshots at native 1080x1920 via Playwright (no browser_exec round-trips)
  - generate offline narration via Kokoro v1.0 Heart (subprocess)
  - compute exact-9:16-aspect crop rects per shot (smart_aspect_rect)
  - stage assets into the Remotion project's public/ dir and brief.json
  - render the final video via `npx remotion render` (React/CSS transforms,
    not ffmpeg filter-graph strings -- this replaced the old PIL+ffmpeg render
    stage because it's far easier to debug: real stack traces, not string math)
  - verify the rendered output

It does NOT do the creative parts (topic research, script writing, shot-to-screenshot
mapping, bbox selection) -- those still require judgment and happen in a "brief" JSON
that the orchestrator (Hermes) writes BEFORE calling this script.

Each shot in that brief also picks which Remotion SLIDE COMPONENT renders it, via an
optional "type" field (src/Composition.tsx's ShotSlide dispatches on it; omitted or
unrecognized falls back to "full_bleed"). This is a creative choice like bbox selection
-- pick the type that fits what the shot actually IS, not whatever the previous shot
used. Options, with the extra fields each one reads (all fields live directly on the
shot dict alongside the always-required capture_id/bbox/duration):

  full_bleed (default)  Crops+zooms the screenshot to fill the canvas via `crop`
                         (from compute_crops/smart_aspect_rect -- required for this
                         type only). Right for naturally-vertical content: product
                         screenshots, mobile UI, portrait photos. Wrong for anything
                         with a natural reading width wider than a 9:16 crop allows
                         (article text, wide headlines) -- that's what "evidence" is for.
  evidence               A screenshot shown as a composed card (contain-fit, never
                         force-cropped) using `bbox` as the featured region, padded for
                         context -- not `crop`. Right for article text, headlines, or
                         any screenshot where cramming it into a 9:16 crop would clip
                         or squeeze content. Optional: sourceLabel (e.g. "CNBC").
  stat                   A big animated number over a dimmed/blurred version of the
                         screenshot. Right for a single striking statistic the script
                         calls out. Required: statValue (number), statCaption (string,
                         the supporting line under the number). Optional: statSuffix
                         (e.g. "million"), sourceLabel.
  quote                  A styled direct quote over a dimmed/blurred background (or a
                         solid panel if capture_id is irrelevant to the quote). Right
                         for an actual quoted line worth making its own beat, not just
                         more exposition. Required: quoteText (use the REAL quoted
                         wording, don't paraphrase). Optional: quoteAttribution.
  split                  Two captures stacked top/bottom for a comparison beat (top =
                         this shot's own capture_id/bbox, bottom = a second one). Right
                         for contrasting two things the script is juxtaposing, e.g. "the
                         accuser" vs "the accused". Required: splitBottomCaptureId,
                         splitBottomBbox. Optional: splitTopLabel, splitBottomLabel.

Splitting or merging shots to fit a type is fine as long as the FRAME COUNTS still sum
correctly -- see apply_transition_padding() below; merge/split adjacent shots (same
audio window) rather than inventing new timing.

Usage:
    python pipeline.py run --brief runs/2026-09-10_swe2/brief.json --run-dir runs/2026-09-10_swe2

Exit codes:
    0  = success, final video at <run-dir>/final.mp4
    1  = failure, see <run-dir>/error.json for details and which stage failed
"""
from __future__ import annotations

import argparse
import json
import os
import math
import re
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
_env_path = PROJECT / ".env"
if _env_path.is_file() and os.environ.get("TWOMOROBRIEF_SKIP_DOTENV") != "1":
    for _l in _env_path.read_text(encoding="utf-8").splitlines():
        if _l.strip() and not _l.strip().startswith("#") and "=" in _l:
            _k, _v = _l.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())
# Editorial lanes from AGENTS.md "Channel scope": AI, good-future news, politics,
# and evergreen explainers (the only lane exempt from the seven-day recency limit).
LANES = {"uap", "supernatural", "conspiracy", "tech", "scifi", "ai", "future", "politics", "explainer"}
EVERGREEN_LANES = {"uap", "supernatural", "conspiracy", "scifi", "explainer"}
DOCS_DIR = Path.home() / "Documents"
DRAFT_DIR = Path(os.environ.get("TWOMOROBRIEF_DRAFT_DIR", str(DOCS_DIR / "2moroBrief Draft")))
FINAL_DIR = Path(os.environ.get("TWOMOROBRIEF_FINAL_DIR", str(DOCS_DIR / "2moroBrief Final")))

PAINTED_STOIC_DEFAULT = Path(r"C:\Users\comin\Documents\The Painted Stoic")
PAINTED_STOIC = Path(os.environ.get("PAINTED_STOIC_PATH", str(PAINTED_STOIC_DEFAULT)))


def _resolve_binary(env_var: str, default_path: Path, binary_name: str | None = None) -> Path:
    """Resolve executable path from env var, default path, or system PATH."""
    if env_var in os.environ and os.environ[env_var].strip():
        return Path(os.environ[env_var].strip())
    if default_path.exists():
        return default_path
    if binary_name:
        which_path = shutil.which(binary_name)
        if which_path:
            return Path(which_path)
    return default_path


FFMPEG = _resolve_binary(
    "FFMPEG_PATH",
    PAINTED_STOIC / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe",
    "ffmpeg",
)
ALIGNMENT_PY = _resolve_binary(
    "ALIGNMENT_PYTHON",
    PAINTED_STOIC / "tools" / "chatterbox" / ".venv" / "Scripts" / "python.exe",
    "python",
)
# Keep the historical runtime name for archived alignment fixtures only.
CHATTERBOX_PY = ALIGNMENT_PY
_kokoro_win = PROJECT / "tools" / "kokoro" / ".venv" / "Scripts" / "python.exe"
_kokoro_nix = PROJECT / "tools" / "kokoro" / ".venv" / "bin" / "python"
KOKORO_PY = Path(os.environ.get("KOKORO_PYTHON", str(_kokoro_win if _kokoro_win.exists() or os.name == "nt" else _kokoro_nix)))
KOKORO_MODEL_DIR = Path(os.environ.get("KOKORO_MODEL_DIR", str(PROJECT / "tools" / "kokoro" / "models")))
KOKORO_GEN = PROJECT / "tools" / "kokoro_tts.py"

REMOTION_PROJECT = PROJECT / "remotion" / "2morobrief-render"
REMOTION_COMPOSITION_ID = "2moroBrief"

CANVAS_W, CANVAS_H = 1080, 1920
TARGET_RATIO = CANVAS_W / CANVAS_H  # 0.5625 (9:16)

# Crossfade length for the <TransitionSeries> cuts in Composition.tsx, in frames
# at 30fps. Must match TRANSITION_FRAMES in Composition.tsx exactly -- see
# apply_transition_padding().
TRANSITION_FRAMES = 12

from tools.narration import PAUSE_MS, WORDS_PER_SECOND
NARRATION_PAUSE_MS = str(PAUSE_MS)

# Fixed 3-track background-music library (public/music/<file>, played at low
# constant volume under the narration -- see Composition.tsx). One is picked
# at random per video in stage_remotion_assets(). Approved by Jordan
# 2026-09-11; adding/removing tracks means dropping the file into
# remotion/2morobrief-render/public/music/ and updating this list.
MUSIC_LIBRARY = ["corporate_ambient.wav", "dark_investigative.wav", "cool_analytical.wav"]


class StageError(Exception):
    def __init__(self, stage: str, message: str, detail: str = ""):
        self.stage = stage
        self.message = message
        self.detail = detail
        super().__init__(f"[{stage}] {message}")


def log(run_dir: Path, msg: str) -> None:
    print(msg, flush=True)
    with open(run_dir / "log.txt", "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")


def write_error(run_dir: Path, err: StageError) -> None:
    (run_dir / "error.json").write_text(json.dumps({
        "stage": err.stage,
        "message": err.message,
        "detail": err.detail,
    }, indent=2), encoding="utf-8")


def _hash_inputs(*parts: str) -> str:
    """Stable cache key from arbitrary string/bytes inputs."""
    import hashlib
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8") if isinstance(p, str) else p)
        h.update(b"\x00")
    return h.hexdigest()[:16]


def _read_cache_key(run_dir: Path, name: str) -> str | None:
    f = run_dir / f".cache_key_{name}"
    return f.read_text(encoding="utf-8").strip() if f.exists() else None


def _write_cache_key(run_dir: Path, name: str, key: str) -> None:
    (run_dir / f".cache_key_{name}").write_text(key, encoding="utf-8")


def validate_script_punctuation(script: str) -> list[str]:
    """
    Hard invariant for speech continuity per AGENTS.md:
    Narration scripts must contain ONLY spoken words (numbers spelled out), whitespace,
    commas, periods, quotes (single/double/curly), and apostrophes.
    Hyphens (-), em/en dashes (—, –), colons (:), semicolons (;), parentheses,
    slashes, and symbols disrupt speech continuation and break neural TTS cadence.
    """
    if not isinstance(script, str) or not script.strip():
        return ["<empty_script>"]
    # Allowed: letters, digits, whitespace, commas, periods, quotes, apostrophes
    forbidden = sorted(set(re.findall(r"[^\w\s,.\"“'”’‘]", script)))
    if "_" in script and "_" not in forbidden:
        forbidden.append("_")
    # Numbers must be spelled out and ellipses break TTS continuity (AGENTS.md);
    # catch them here at verify instead of after ~100s of narration.
    forbidden += sorted(set(re.findall(r"\d", script)))
    if "..." in script:
        forbidden.append("...")
    return forbidden


def ensure_outro_shot(brief: dict) -> None:
    """Ensure the standardized 2moroBrief outro shot is present at the end of brief['shots']."""
    shots = brief.get("shots")
    if not isinstance(shots, list) or len(shots) == 0:
        return
    if shots[-1].get("type") != "outro":
        cid = shots[0].get("capture_id", "outro") if isinstance(shots[0], dict) else "outro"
        shots.append({
            "type": "outro",
            "capture_id": cid,
            "duration": 3.5,
            "bbox": [0, 0, 100, 100],
            "sourceLabel": "2moroBrief",
            "headline": "Unexplained files. Frontier tech.",
            "quoteText": "Stay ahead of tomorrow."
        })
    else:
        s = shots[-1]
        s.setdefault("duration", 3.5)
        s.setdefault("bbox", [0, 0, 100, 100])
        s.setdefault("sourceLabel", "2moroBrief")
        s.setdefault("headline", "Unexplained files. Frontier tech.")
        s.setdefault("quoteText", "Stay ahead of tomorrow.")


def load_brief(brief_path: Path) -> dict:
    try:
        brief = json.loads(brief_path.read_text(encoding="utf-8-sig"))
    except Exception as e:
        raise StageError("brief", f"failed to parse JSON from {brief_path}: {e}")

    required = ["script", "captures", "shots"]
    for key in required:
        if key not in brief:
            raise StageError("brief", f"missing required key '{key}' in brief JSON")

    lane = brief.get("lane", "ai")
    if lane not in LANES:
        raise StageError("brief", f"'lane' must be one of {sorted(LANES)} (see AGENTS.md, Channel scope); got {lane!r}")
    video_format = brief.get("format", "short")
    if video_format not in {"short", "longform"}:
        raise StageError("brief", f"'format' must be 'short' or 'longform'; got {video_format!r}")

    script = brief.get("script", "")
    forbidden = validate_script_punctuation(script)
    if forbidden:
        raise StageError(
            "brief",
            f"Speech Continuity Invariant Failed: Script contains forbidden character(s) {forbidden}. "
            f"Scripts must contain ONLY words, commas, periods, and quotes (no hyphens '-', dashes, colons ':', or symbols). "
            f"Replace hyphens with spaces ('twenty four' instead of 'twenty-four') and dashes/colons with commas or periods to protect TTS flow. "
            f"Spell out every number ('twenty four billion dollars')."
        )
    from tools.narration import prepare_narration, narration_warnings
    try:
        voice_plan = prepare_narration(script, brief.get("narration"))
    except ValueError as exc:
        raise StageError("brief", str(exc)) from exc
    for w in pacing_warnings(script, video_format=video_format) + narration_warnings(voice_plan):
        print(f"  [WARN] {w}")

    if not isinstance(brief["captures"], list) or len(brief["captures"]) == 0:
        raise StageError("brief", "'captures' must be a non-empty list in brief JSON")

    capture_ids = set()
    capture_filenames = set()
    for ci, cap in enumerate(brief["captures"], 1):
        if not isinstance(cap, dict) or "id" not in cap:
            raise StageError("brief", f"capture {ci} missing required 'id'")
        if not isinstance(cap["id"], str) or not re.fullmatch(r"[A-Za-z0-9_-]+", cap["id"]):
            raise StageError("brief", f"capture {ci} id must be a safe filename identifier")
        if cap["id"].casefold() in capture_filenames:
            raise StageError("brief", f"duplicate capture filename (case-insensitive): {cap['id']}")
        capture_ids.add(cap["id"])
        capture_filenames.add(cap["id"].casefold())
    check_capture_urls(brief["captures"])

    if not isinstance(brief["shots"], list) or len(brief["shots"]) == 0:
        raise StageError("brief", "'shots' must be a non-empty list in brief JSON")

    ensure_outro_shot(brief)

    for si, shot in enumerate(brief["shots"], 1):
        if not isinstance(shot, dict):
            raise StageError("brief", f"shot {si} must be a dict")
        stype = shot.get("type", "full_bleed")
        if stype == "outro":
            shot.setdefault("capture_id", list(capture_ids)[0] if capture_ids else "outro")
            shot.setdefault("bbox", [0, 0, 100, 100])
        for req_field in ("capture_id", "bbox", "duration"):
            if req_field not in shot:
                raise StageError("brief", f"shot {si} missing required '{req_field}'")

        cid = shot["capture_id"]
        if not isinstance(shot["duration"], (int, float)) or not math.isfinite(shot["duration"]) or shot["duration"] <= 0:
            raise StageError("brief", f"shot {si} duration must be positive and finite")
        if stype != "outro" and cid not in capture_ids:
            raise StageError("brief", f"shot {si} references unknown capture_id '{cid}'")
        from tools.production_review import validate_camera
        try:
            validate_camera(shot)
        except ValueError as exc:
            raise StageError("brief", f"shot {si}: {exc}") from exc

        bbox = shot["bbox"]
        if not (isinstance(bbox, (list, tuple)) and len(bbox) == 4 and all(isinstance(x, (int, float)) for x in bbox)):
            raise StageError("brief", f"shot {si} bbox must be a list/tuple of 4 numbers [x, y, w, h]")
        if not all(math.isfinite(v) for v in bbox) or bbox[0] < 0 or bbox[1] < 0:
            raise StageError("brief", f"shot {si} bbox has negative coordinates [x, y]: {bbox}")
        if stype != "outro" and (bbox[2] < 40 or bbox[3] < 30):
            raise StageError("brief", f"shot {si} bbox too small (min 40x30 required to prevent black/collapsed crops): {bbox}")

        stype = shot.get("type", "full_bleed")
        if stype == "stat":
            if ("statValue" not in shot or isinstance(shot["statValue"], bool)
                    or not isinstance(shot["statValue"], (int, float)) or not math.isfinite(shot["statValue"])):
                raise StageError("brief", f"shot {si} (stat) requires a finite numeric 'statValue'")
            if "statCaption" not in shot or not isinstance(shot["statCaption"], str):
                raise StageError("brief", f"shot {si} (stat) requires a string 'statCaption'")
        elif stype == "quote":
            if "quoteText" not in shot or not isinstance(shot["quoteText"], str) or not shot["quoteText"].strip():
                raise StageError("brief", f"shot {si} (quote) requires non-empty string 'quoteText'")
        elif stype == "split":
            bot_id = shot.get("splitBottomCaptureId")
            if not bot_id or not isinstance(bot_id, str):
                raise StageError("brief", f"shot {si} (split) requires string 'splitBottomCaptureId'")
            if bot_id not in capture_ids:
                raise StageError("brief", f"shot {si} (split) references unknown splitBottomCaptureId '{bot_id}'")
            bot_bbox = shot.get("splitBottomBbox")
            if not (isinstance(bot_bbox, (list, tuple)) and len(bot_bbox) == 4 and all(isinstance(x, (int, float)) for x in bot_bbox)):
                raise StageError("brief", f"shot {si} (split) requires 4-element numeric 'splitBottomBbox'")
            if bot_bbox[0] < 0 or bot_bbox[1] < 0:
                raise StageError("brief", f"shot {si} splitBottomBbox has negative coordinates: {bot_bbox}")
            if bot_bbox[2] < 40 or bot_bbox[3] < 30:
                raise StageError("brief", f"shot {si} splitBottomBbox too small (min 40x30 required): {bot_bbox}")

    # Model freshness check: warn if script references obsolete legacy models
    reg_path = PROJECT / "reference" / "frontier_models.json"
    if reg_path.exists():
        try:
            reg = json.loads(reg_path.read_text(encoding="utf-8"))
            dep_models = reg.get("deprecated_models", [])
            script_lower = brief.get("script", "").lower()
            for dm in dep_models:
                if re.search(r"(?<![a-z0-9])" + re.escape(dm) + r"(?![a-z0-9])", script_lower):
                    print(f"  [WARN] Script references deprecated AI model '{dm}'. Verify reference/frontier_models.json.")
        except Exception:
            pass

    # Factual grounding provenance enforcement per AGENTS.md
    sources = brief.get("sources")
    if not isinstance(sources, list) or len(sources) == 0:
        raise StageError("brief", "Factual Grounding Failure: 'sources' array is missing or empty in brief.json. All 2moroBrief content requires verified primary source documentation per AGENTS.md.")

    for i, s in enumerate(sources, 1):
        if not isinstance(s, dict):
            raise StageError("brief", f"Factual Grounding Failure: source #{i} must be a dict with 'claim', 'publisher', 'url', and 'date'.")
        for key in ("claim", "publisher", "url", "date"):
            if key not in s or not str(s[key]).strip():
                raise StageError("brief", f"Factual Grounding Failure: source #{i} is missing required field '{key}'.")
        url = str(s["url"]).strip()
        if not (url.startswith("http://") or url.startswith("https://") or url.startswith("sec://") or url.startswith("filing://")):
            raise StageError("brief", f"Factual Grounding Failure: source #{i} url '{url}' is invalid. Must start with http:// or https://.")

    check_source_recency(sources, lane=lane)
    check_evidence_targets(brief["captures"], sources)
    warn_shot_plan(brief)
    check_shot_relevance(brief)
    print(f"  [Provenance] Brief declares {len(sources)} sources; live grounding is checked separately.")
    _assert_no_duplicate_captures(brief["shots"])
    return brief


MAX_SOURCE_AGE_DAYS = 7   # hard limit: nothing older than a week (AGENTS.md, Recency)
FRESH_SOURCE_AGE_DAYS = 1  # preferred: the story happened today or yesterday


def check_source_recency(sources: list[dict], today=None, lane: str = "ai") -> None:
    """News sources must be from the current ISO calendar week (Monday onward).

    The explainer lane is evergreen (AGENTS.md, Explainer lane rules): its sources still need a real,
    non-future ISO date, but may be any age because they are datasets, statutes and reference works."""
    from datetime import date
    today = today or date.today()
    ages = []
    for i, s in enumerate(sources, 1):
        try:
            published = date.fromisoformat(str(s["date"]).strip())
        except ValueError:
            raise StageError("brief", f"Recency Failure: source #{i} date {s['date']!r} must be ISO YYYY-MM-DD.")
        age = (today - published).days
        if age < 0:
            raise StageError("brief", f"Recency Failure: source #{i} is dated in the future ({published}).")
        if age > MAX_SOURCE_AGE_DAYS and lane not in EVERGREEN_LANES:
            raise StageError("brief", f"Recency Failure: source #{i} ({s.get('publisher')}, {published}) is {age} days old; 2moroBrief covers only events from the last {MAX_SOURCE_AGE_DAYS} days. Choose a current story or a current primary source.")
        if lane not in EVERGREEN_LANES and published.isocalendar()[:2] != today.isocalendar()[:2] and age > MAX_SOURCE_AGE_DAYS:
            raise StageError("brief", f"Recency Failure: source #{i} ({published}) is outside the current calendar week. Choose a primary source published this week, preferably today or yesterday.")
        ages.append(age)
    if ages and lane not in EVERGREEN_LANES and min(ages) > FRESH_SOURCE_AGE_DAYS:
        print(f"  [WARN] Newest source is {min(ages)} days old; prefer stories from today or yesterday (AGENTS.md, Recency).")


def check_evidence_targets(captures: list[dict], sources: list[dict], lane: str | None = None) -> None:
    """Every capture frames the passage that proves its sentence, in every lane.

    A bare h1 capture proves the first sentence at best (AGENTS.md, Evidence targets). Require
    `target_text` (the full proving sentence; the harvester measures its line boxes and the card
    highlights them) or a chart/table `selector`, and an `excerpt` on every source so
    tools/source_grounding.py verifies it on the live page. `lane` is accepted for callers
    that still pass it; the rule no longer varies by lane.
    """
    heading = re.compile(r"^\s*(h[1-6]|title|\.title|p\.title)\s*$", re.I)
    for ci, cap in enumerate(captures, 1):
        selector = str(cap.get("selector", "")).strip()
        chart = bool(selector) and not heading.match(selector)  # a chart/table container, e.g. ".highcharts-container"
        if not str(cap.get("target_text", "")).strip() and not chart:
            raise StageError("brief", f"capture {ci} ('{cap.get('id')}') needs 'target_text' with the proving "
                                      "sentence (or a chart/table 'selector'); a title/h1 capture is not evidence")
    for i, s in enumerate(sources, 1):
        if not str(s.get("excerpt", "")).strip():
            raise StageError("brief", f"source #{i} needs an 'excerpt' quoted from the page so the live "
                                      "grounding check can verify the claim")


check_explainer_evidence = check_evidence_targets  # older callers

NUMBER_WORDS = re.compile(
    r"\b(hundred|thousand|million|billion|trillion|percent|dollars|point)\b|"
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\s+(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|trillion|percent|dollars|point)\b", re.I)


# Clear speech budget; complex sentences also receive a syllable-based estimate.
NARRATION_WORDS_PER_SECOND = WORDS_PER_SECOND
TARGET_NARRATION_SECONDS = 40


def pacing_warnings(script: str, video_format: str = "short") -> list[str]:
    """Script pacing advice (PRODUCTION.md, Script pacing): long sentences become 8s+ shots."""
    warnings = []
    sentences = split_sentences(script)
    for i, sentence in enumerate(sentences):
        n, limit = len(sentence.split()), (12 if i == 0 else (22 if video_format == "longform" else 18))
        if n > limit:
            which = "opening hook" if i == 0 else f"sentence {i + 1}"
            warnings.append(f"{which} has {n} words (aim for {limit} or fewer): {sentence[:60]!r}...")
    words = len(script.split())
    from tools.narration import prepare_narration
    est = prepare_narration(script)["estimated_seconds"] if script.strip() and not validate_script_punctuation(script) else words / NARRATION_WORDS_PER_SECOND
    if video_format != "longform" and est > TARGET_NARRATION_SECONDS:
        warnings.append(f"{words} words is about {est:.0f}s at a clear pace; target 60 to 75 words, fewer for technical stories. Shorten copy instead of accelerating speech")
    return warnings


_RELEVANCE_STOP = set("that this with from have will their they them were been into over under about after before "
                      "which while when where what your ours than then also more most such only just very said says "
                      "would could should must each other some many much does being because these those there here "
                      "upon amid among within without again against across".split())
_DIGIT_WORDS = dict(zip("1 2 3 4 5 6 7 8 9 10".split(), "one two three four five six seven eight nine ten".split()))
_COUNT_WORDS = set("one two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty sixty "
                   "seventy eighty ninety hundred thousand million billion trillion percent".split())


def _content_stems(text: str) -> set[str]:
    text = re.sub(r"\b(\d+)\b", lambda m: _DIGIT_WORDS.get(m.group(1), m.group(1)), text.lower())
    words = re.findall(r"[a-z]+", text)
    # ponytail: 4-letter prefix stemming, swap in a real stemmer if paraphrases keep failing
    return {w if w in _COUNT_WORDS else w[:4] for w in words
            if w in _COUNT_WORDS or (len(w) >= 4 and w not in _RELEVANCE_STOP)}


def check_shot_relevance(brief: dict) -> None:
    """The highlighted target_text must prove the sentence spoken over it (sentence shot timing).

    Calibrated September 22, 2026 on 41 evidence shots: every on-topic target shared at least
    two content words with its sentence; unrelated fillers (an EPA newsroom blurb under a
    mining sentence) shared zero or one.
    """
    if brief.get("shotTiming") != "sentences":
        return
    caps = {c["id"]: c for c in brief.get("captures", [])}
    bad = []
    for i, (sentence, shot) in enumerate(zip(split_sentences(brief.get("script", "")), brief.get("shots", [])), 1):
        if shot.get("type", "full_bleed") in ("stat", "quote", "outro"):
            continue  # figures and quotes are checked against source_url by live grounding; outro has no capture
        texts = [caps.get(cid, {}).get("target_text") or "" for cid in (shot.get("capture_id"), shot.get("splitBottomCaptureId")) if cid]
        if not any(texts):
            continue  # chart/table selector captures carry no sentence to compare
        shared = _content_stems(sentence) & _content_stems(" ".join(texts))
        if len(shared) < 2:
            bad.append(f"shot {i} ({shot.get('capture_id')}) says {sentence[:70]!r} but highlights {texts[0][:70]!r}")
    if bad:
        raise StageError("brief", f"{len(bad)} shot(s) highlight text that does not prove the narration spoken over them. "
                         "Pick a target_text sentence on that page (or another primary page) that states this "
                         "sentence's fact, or reword the narration in the source's own words; each needs two "
                         "shared content words", "\n".join(bad))


def check_capture_urls(captures: list[dict]) -> None:
    """The harvester visits each URL once per run; two captures on one page fail mid-run."""
    from urllib.parse import urldefrag
    seen = {}
    for cap in captures:
        url = urldefrag(str(cap.get("url", "")).strip())[0]
        if url and url in seen:
            raise StageError("brief", f"captures '{seen[url]}' and '{cap['id']}' share one URL; the harvester "
                             "visits each URL once per run, so prove the second sentence from another primary page",
                             url)
        seen[url] = cap["id"]


def update_progress(run_dir: Path, stage: str, new_attempt: bool = False, **fields) -> None:
    """Pipeline-owned production_progress.json (PRODUCTION.md, Bounded preparation)."""
    path = run_dir / "production_progress.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        data = data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        data = {}
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    if not data.get("started_at"):
        data["started_at"] = now
    if new_attempt:
        data["attempts"] = (data["attempts"] if isinstance(data.get("attempts"), int) else 0) + 1
    data.update(stage=stage, updated_at=now, **fields)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def warn_shot_plan(brief: dict) -> list[str]:
    """Non-fatal shot-plan advice printed by verify/run (AGENTS.md, Evidence targets).

    1. A sentence that speaks a number wants a `stat` (or `quote`) beat, not a plain evidence card.
    2. Two captures whose target text mostly overlaps are the same headline from two outlets.
    3. Every shot `static` throws away the highlighter push-in that carries the eye.
    """
    warnings = []
    shots = brief.get("shots", [])
    if brief.get("shotTiming") == "sentences":
        for i, (sentence, shot) in enumerate(zip(split_sentences(brief.get("script", "")), shots), 1):
            if NUMBER_WORDS.search(sentence) and shot.get("type", "full_bleed") not in ("stat", "quote"):
                warnings.append(f"sentence {i} speaks a number but shot {i} is '{shot.get('type', 'full_bleed')}'; "
                                f"a stat card with source_url puts the figure on screen and verifies it: {sentence[:60]!r}")
    caps = brief.get("captures", [])
    words = [set(w for w in re.findall(r"[a-z0-9]+", str(c.get("target_text", "")).lower()) if len(w) > 3) for c in caps]
    for a in range(len(caps)):
        for b in range(a + 1, len(caps)):
            if words[a] and words[b] and len(words[a] & words[b]) / len(words[a] | words[b]) > 0.6:
                warnings.append(f"captures '{caps[a].get('id')}' and '{caps[b].get('id')}' target nearly the same text; "
                                "one headline is enough, prove the next sentence with a primary record instead")
    if len(shots) > 1 and all((s.get("camera") or {}).get("move") == "static" for s in shots):
        warnings.append("every shot is camera 'static'; omit camera (auto push-in cycle) so the highlighter sweep has motion behind it")
    for w in warnings:
        print(f"  [WARN] {w}")
    return warnings


def _assert_no_duplicate_captures(shots: list[dict]) -> None:
    """Every screenshot may occur once per video, including split panels.

    No opening/closing exception. Different crops, zooms, or labels do not
    make a repeated capture distinct. Harvest/cache gates additionally reject
    duplicate URLs and identical or perceptually similar image files.
    """
    seen = {}
    dupes = {}
    for pos, s in enumerate(shots, 1):
        if s.get("type") == "outro":
            continue
        cids = [s["capture_id"]]
        if s.get("type") == "split" and s.get("splitBottomCaptureId"):
            cids.append(s["splitBottomCaptureId"])
        for cid in cids:
            if cid in seen:
                dupes.setdefault(cid, [seen[cid]]).append(pos)
            else:
                seen[cid] = pos

    if dupes:
        detail_lines = [f"'{cid}' used in shots at positions {idxs}" for cid, idxs in dupes.items()]
        raise StageError(
            "brief",
            f"duplicate capture_id reuse detected ({len(dupes)} capture(s) reused) -- "
            f"every shot and split panel must use a distinct screenshot; "
            f"opening/closing repeats are prohibited",
            "\n".join(detail_lines),
        )


def split_sentences(text: str) -> list[str]:
    # Include a closing quote in its sentence instead of joining two TTS chunks.
    return [p.strip() for p in re.findall(r'.+?(?:[.!?]["\'”’]*(?=\s|$)|$)', text.strip(), re.S) if p.strip()]


def _dismiss_overlays(page) -> None:
    """Auto-dismiss common cookie consent banners and overlays."""
    try:
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        selectors = [
            "button[aria-label='close' i]",
            "button:has-text('Accept')",
            "button:has-text('Accept all')",
            "button:has-text('Accept All')",
            "button:has-text('I agree')",
            "button:has-text('Agree')",
            "button:has-text('Got it')",
            "button:has-text('Dismiss')",
            "#onetrust-accept-btn-handler",
            ".consent-give",
        ]
        for sel in selectors:
            btn = page.locator(sel).first
            if btn.is_visible(timeout=600):
                btn.click(timeout=1000)
                page.wait_for_timeout(300)
                break
        try:
            page.evaluate("""() => {
                document.querySelectorAll('.ad-overlay, [data-ad-template="overlay"], .overlay-ad, .mcforms-wrapper, [id^="mcforms-"]').forEach(el => el.remove());
            }""")
        except Exception:
            pass
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Stage 1: captures (Playwright, headless, native 1080x1920)
# ---------------------------------------------------------------------------

def _capture_key(captures: list[dict]) -> str:
    """Invalidate screenshots when source specifications or capture rules change."""
    from tools.swarm_runtime import capture_rules_key
    return _hash_inputs(json.dumps(captures, sort_keys=True), capture_rules_key())


def _valid_measured_assets(run_dir: Path, captures: list[dict]) -> bool:
    from PIL import Image
    from tools.swarm_screenshot_harvester import compute_sha256, compute_dhash, hamming_distance, validate_viewport_bbox
    try:
        assets = json.loads((run_dir / "assets.json").read_text(encoding="utf-8"))
        if not isinstance(assets, list):
            return False
        indexed = {a["id"]: a for a in assets}
        if len(indexed) != len(assets):
            return False
        hashes = []
        urls = set()
        for spec in captures:
            asset = indexed[spec["id"]]
            if spec.get("target_text") and (not asset.get("highlights") or not (asset.get("text_coverage") or {}).get("complete")):
                return False
            if asset.get("url") != spec["url"] or asset.get("found") is not True:
                return False
            if asset["url"] in urls:
                return False
            urls.add(asset["url"])
            path = run_dir / "captures" / f"{spec['id']}.png"
            if Path(asset["png_path"]).resolve() != path.resolve():
                return False
            sha = compute_sha256(path)
            if sha != asset.get("image_sha256"):
                return False
            with Image.open(path) as img:
                img.load()
                if (img.width, img.height) != (asset.get("png_w"), asset.get("png_h")):
                    return False
                x, y, w, h = asset["bbox"]
                clipped = validate_viewport_bbox(dict(x=x, y=y, width=w, height=h), img.width, img.height)
                if clipped != asset["bbox"]:
                    return False
                dhash = compute_dhash(img)
            if any(sha == other_sha or hamming_distance(dhash, other_hash) <= 5 for other_sha, other_hash in hashes):
                return False
            hashes.append((sha, dhash))
        return bool(captures)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return False


def validate_capture_cache(run_dir: Path, captures: list[dict]) -> bool:
    return (_read_cache_key(run_dir, "captures") == _capture_key(captures)
            and _valid_measured_assets(run_dir, captures))


def run_captures(run_dir: Path, captures: list[dict], max_per_agent: int = 5) -> dict[str, Path]:
    """Harvest through the shared deterministic swarm; never guess bboxes."""
    from tools.swarm_screenshot_harvester import AgentSwarmCoordinator, HarvestTarget
    targets = [HarvestTarget(
        target_id=c["id"], url=c["url"], target_text=c.get("target_text"),
        selector=c.get("selector"), role=c.get("role"), exact=c.get("exact", False),
        source_label=c.get("source_label", "WEB"), agent=c.get("agent"),
    ) for c in captures]
    measured = AgentSwarmCoordinator(run_dir, max_per_agent=max_per_agent).run(targets)
    if measured is None or any(c is None or not c.found or c.bbox is None for c in measured):
        raise StageError("captures", "Swarm returned an unmeasured capture")
    results = {c.id: Path(c.png_path) for c in measured}
    missing = {c["id"] for c in captures} - set(results)
    if missing:
        reasons = {}
        try:
            summary = json.loads((run_dir / "swarm_harvest_summary.json").read_text(encoding="utf-8"))
            reasons = {e["target_id"]: f'{e["status"]}: {e["reason"]}' for e in summary.get("audit_log", []) if e.get("target_id") in missing}
        except (OSError, ValueError, KeyError):
            pass
        raise StageError("captures", "Swarm rejected required captures: " + "; ".join(
                             f"{i} ({reasons.get(i, 'see swarm_harvest_summary.json')})" for i in sorted(missing)),
                         "Select distinct sources or valid visible targets (selector or target_text).")
    if not _valid_measured_assets(run_dir, captures):
        raise StageError("captures", "Swarm assets failed measurement, provenance, or deduplication validation")
    return results


# ---------------------------------------------------------------------------
# Stage 2: offline Kokoro Heart narration
# ---------------------------------------------------------------------------

def run_narration(run_dir: Path, script_text: str, settings=None) -> dict:
    from tools.narration import prepare_narration, finish_narration
    try:
        plan = prepare_narration(script_text, settings)
    except ValueError as exc:
        raise StageError("narration", str(exc)) from exc
    script_path = run_dir / "script.txt"
    script_path.write_text(script_text, encoding="utf-8")
    spoken_path = run_dir / "script_spoken.txt"
    spoken_path.write_text("\n\n".join(c["spoken_text"] for c in plan["chunks"]), encoding="utf-8")
    (run_dir / "narration_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    narration_wav = run_dir / "narration_raw.wav"
    metrics_json = run_dir / "narration_raw_metrics.json"

    if not KOKORO_PY.is_file():
        raise StageError("narration", "Missing local Kokoro Python runtime. See PRODUCTION.md, Local Kokoro Heart setup. No cloud fallback is available.")
    # Heart is selected explicitly; legacy NARRATION_ENGINE variables cannot route to Google.
    cmd = [str(KOKORO_PY), str(KOKORO_GEN), "--plan", str(run_dir / "narration_plan.json"),
           "--model-dir", str(KOKORO_MODEL_DIR), "--voice", "af_heart",
           "--output", str(narration_wav), "--metrics", str(metrics_json)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise StageError("narration", "Local Kokoro Heart could not run; no cloud fallback is available", str(exc)) from exc
    if result.returncode != 0:
        raise StageError("narration", "Local Kokoro Heart generation failed; no cloud fallback is available", result.stderr[-2000:])
    if not narration_wav.is_file() or narration_wav.stat().st_size == 0 or not metrics_json.is_file():
        raise StageError("narration", "Local Kokoro did not produce narration_raw.wav and metrics", result.stdout[-1000:])
    metrics = json.loads(metrics_json.read_text(encoding="utf-8"))
    if metrics.get("engine") != "kokoro" or metrics.get("voice") != "af_heart":
        raise StageError("narration", "Narration must be produced by local Kokoro Heart")
    try:
        return finish_narration(run_dir, metrics, plan, FFMPEG)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise StageError("narration", str(exc)) from exc


def sentence_durations(metrics: dict) -> list[dict]:
    chunks = metrics["chunks"]
    pause = metrics.get("pause_ms", 450) / 1000.0
    sentences = []
    for ci, c in enumerate(chunks):
        sents = split_sentences(c["text"])
        total_chars = sum(len(s) for s in sents)
        for si, s in enumerate(sents):
            dur = c["audio_seconds"] * (len(s) / total_chars)
            add_pause = (si == len(sents) - 1) and (ci != len(chunks) - 1)
            sentences.append({"text": s, "dur": dur + (pause if add_pause else 0)})
    return sentences


def narration_identity() -> dict:
    """Verify the offline runtime and bind caches to actual model/voice/dependency identity."""
    if not KOKORO_PY.is_file():
        raise StageError("narration", "Missing local Kokoro Python runtime. See PRODUCTION.md, Local Kokoro Heart setup. No cloud fallback is available.")
    try:
        result = subprocess.run([str(KOKORO_PY), str(KOKORO_GEN), "--doctor", "--model-dir", str(KOKORO_MODEL_DIR)],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if result.returncode:
            raise StageError("narration", "Local Kokoro Heart is unavailable; no cloud fallback is available", result.stderr[-2000:])
        return json.loads(result.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        raise StageError("narration", "Local Kokoro Heart health check failed; no cloud fallback is available", str(exc)) from exc


def ensure_narration(run_dir: Path, brief: dict) -> dict:
    """Shared by early voice checks and production; reuse only verified audio."""
    from tools.editorial_gate import file_hash
    from tools.narration import validate_settings
    settings = validate_settings(brief['script'], brief.get('narration'))
    identity = narration_identity()
    key = _hash_inputs(brief['script'], json.dumps(settings, sort_keys=True),
                       json.dumps(identity, sort_keys=True), KOKORO_GEN.read_bytes(),
                       (PROJECT / 'tools/narration.py').read_bytes(), 'kokoro-heart-v1', '73021')
    metrics_path = run_dir / 'narration_metrics.json'
    if _read_cache_key(run_dir, 'narration') == key and metrics_path.is_file() and (run_dir / 'narration_review.json').is_file():
        try:
            metrics = json.loads(metrics_path.read_text(encoding='utf-8'))
            if metrics.get('engine') == 'kokoro' and metrics.get('voice') == 'af_heart' and metrics['output']['sha256'] == file_hash(run_dir / 'narration.wav'):
                return metrics
        except (OSError, ValueError, KeyError):
            pass
    metrics = run_narration(run_dir, brief['script'], brief.get('narration'))
    _write_cache_key(run_dir, 'narration', key)
    return metrics


def check_sources_early(brief_path: Path) -> dict:
    """Primary-source gate before image generation; no asset prerequisites."""
    from tools.source_grounding import audit_live
    from tools.editorial_gate import save
    brief = load_brief(brief_path)
    report = audit_live(brief)
    save(brief_path.parent / 'source_verification.json', report)
    if not report['ok']:
        raise StageError('sources', 'Source checks failed; see source_verification.json')
    return brief


def check_voice_early(brief_path: Path) -> dict:
    from tools.acoustic_alignment import ensure_alignment, reviewed_override
    from tools.caption_timing import caption_cues
    from tools.editorial_gate import save
    brief = check_sources_early(brief_path)
    folder = brief_path.parent
    metrics = ensure_narration(folder, brief)
    words = (reviewed_override(folder, metrics) if (folder / 'aligned_words.json').is_file()
             else ensure_alignment(folder, metrics, ALIGNMENT_PY))
    save(folder / 'captions.json', caption_cues(metrics, aligned_words=words))
    return {'status': 'needs_listening_review', 'duration': metrics['output']['duration_seconds'],
            'audio': str(folder / 'narration.wav'), 'report': str(folder / 'narration_review.json'),
            'note': 'Listen against the script and authoritative pronunciations before completing assets. Production reuses matching audio. This does not approve the voice or the video.'}


def apply_sentence_timing(shots: list[dict], metrics: dict) -> list[dict]:
    spoken = sentence_durations(metrics)
    content_shots = [s for s in shots if s.get("type") != "outro"]
    if len(spoken) != len(content_shots):
        raise StageError("shot_plan", f"Sentence timing requires one shot per spoken sentence: {len(content_shots)} content shots, {len(spoken)} sentences")
    from tools.production_review import validate_camera
    for shot, sentence in zip(content_shots, spoken):
        shot["duration"] = sentence["dur"]
        try:
            validate_camera(shot)
        except ValueError as exc:
            raise StageError("shot_plan", str(exc)) from exc
    for shot in shots:
        if shot.get("type") == "outro":
            shot.setdefault("duration", 3.5)
    return spoken


def compute_frame_boundaries(shot_durations: list[float], fps: int, actual_wav_duration: float) -> list[int]:
    """
    Derive integer frame boundaries from CUMULATIVE audio time, not independently
    rounded per-shot durations. Independent per-shot rounding can silently open
    gaps or overlaps between adjacent shots as rounding error accumulates; this
    guarantees every shot's start == the previous shot's end exactly.

    Returns durationInFrames per shot (len == len(shot_durations)), summing to
    exactly ceil(actual_wav_duration * fps).
    """
    import math
    cumulative = 0.0
    boundaries = [0]
    for d in shot_durations:
        cumulative += d
        boundaries.append(round(cumulative * fps))
    final_boundary = math.ceil(actual_wav_duration * fps)
    # let the last shot absorb any residual so the WHOLE timeline covers the
    # actual audio (a shot ending mid-frame just gets a <1-frame extension --
    # at 30fps that's under 33ms, not a reason to stretch the narration).
    boundaries[-1] = max(boundaries[-1], final_boundary)

    frame_lengths = []
    for i in range(len(shot_durations)):
        length = boundaries[i + 1] - boundaries[i]
        if length <= 0:
            raise StageError("frame_boundaries",
                              f"shot {i} has non-positive frame length ({length}) after "
                              f"cumulative rounding -- durations too close together for {fps}fps")
        frame_lengths.append(length)
    return frame_lengths


def apply_transition_padding(frame_lengths: list[int], transition_frames: int) -> list[int]:
    """
    Composition.tsx renders shots with <TransitionSeries> (crossfades between
    adjacent shots), which OVERLAPS transition_frames of each cut -- the combined
    duration of two adjacent sequences is d1 + d2 - transition_frames, not d1 + d2
    (see @remotion/transitions docs). Left unpadded, the whole video would end
    transition_frames * (num_shots - 1) short of the narration.

    Pads every INTERIOR boundary by transition_frames (half taken from each side,
    since two boundaries touch it) and every edge shot's outer boundary by
    transition_frames / 2 (only one side touches a transition there). This keeps
    the audio-aligned CENTER of each shot anchored to compute_frame_boundaries'
    original cumulative-audio timing -- only the edges stretch into the overlap --
    while the padded total exactly cancels the TransitionSeries overlap:
    sum(padded) - transition_frames * (num_shots - 1) == sum(frame_lengths).
    """
    n = len(frame_lengths)
    if n < 2 or transition_frames <= 0:
        return frame_lengths
    half = transition_frames / 2
    padded = []
    for i, length in enumerate(frame_lengths):
        pad = half if i in (0, n - 1) else transition_frames
        padded.append(round(length + pad))
    return padded


# ---------------------------------------------------------------------------
# Stage 3: exact-9:16-aspect crop rects (replaces the old PIL letterbox/cover
# composite -- Remotion consumes these rects directly via CSS transforms)
# ---------------------------------------------------------------------------

def smart_aspect_rect(bbox: tuple[float, float, float, float], img_w: int, img_h: int) -> list[float]:
    """
    Pad a content bbox out to EXACTLY the canvas aspect ratio (9:16) using
    surrounding page context, edge-aware so we don't silently under-grow when
    the bbox sits near an image boundary (that bug clipped headline text and
    dates in earlier iterations -- fixed by iterating and reallocating room
    from the opposite side when one side is clamped).
    """
    bx, by, bw, bh = bbox
    pad = min(bw, bh) * 0.10 + 16
    x0, y0 = bx - pad, by - pad
    x1, y1 = bx + bw + pad, by + bh + pad

    for _ in range(20):
        cw, ch = x1 - x0, y1 - y0
        ratio = cw / ch
        if abs(ratio - TARGET_RATIO) < 0.001:
            break
        if ratio > TARGET_RATIO:
            want_h = cw / TARGET_RATIO
            need = want_h - ch
            room_top, room_bot = y0, img_h - y1
            take_top = min(need / 2, room_top)
            take_bot = min(need - take_top, room_bot)
            remainder = need - take_top - take_bot
            take_top = min(take_top + remainder, room_top)
            y0 -= take_top
            y1 += take_bot
            if take_top + take_bot < need - 0.5:
                break  # edge-limited both sides; accept near-target ratio
        else:
            want_w = ch * TARGET_RATIO
            need = want_w - cw
            room_left, room_right = x0, img_w - x1
            take_left = min(need / 2, room_left)
            take_right = min(need - take_left, room_right)
            remainder = need - take_left - take_right
            take_left = min(take_left + remainder, room_left)
            x0 -= take_left
            x1 += take_right
            if take_left + take_right < need - 0.5:
                break

    return [round(x0, 1), round(y0, 1), round(x1 - x0, 1), round(y1 - y0, 1)]


def compute_crops(shots: list[dict]) -> None:
    """Mutates each shot dict in place, adding a 'crop' key."""
    for shot in shots:
        shot["crop"] = smart_aspect_rect(tuple(shot["bbox"]), CANVAS_W, CANVAS_H)


# ---------------------------------------------------------------------------
# Stage 4: Remotion render
# ---------------------------------------------------------------------------

def generate_caption_cues(metrics: dict, fps: int = 30) -> list[dict]:
    from tools.caption_timing import caption_cues
    return caption_cues(metrics, fps)


def stage_remotion_assets(run_dir: Path, brief: dict, capture_paths: dict[str, Path]) -> Path:
    """Copy captures + narration + brief.json into the Remotion project's public/src dirs."""
    public_captures = REMOTION_PROJECT / "public" / "captures"
    public_captures.mkdir(parents=True, exist_ok=True)
    # Stage only this run's assets (earlier runs piled 300 MB into every bundle copy),
    # keeping the Studio test fixtures Root.tsx reads from public/captures.
    fixtures = set(re.findall(r'[cC]aptureId="([^"]+)"', (REMOTION_PROJECT / "src" / "Root.tsx").read_text(encoding="utf-8")))
    for old in public_captures.glob("*.png"):
        if old.stem not in fixtures:
            old.unlink()
    shutil.rmtree(REMOTION_PROJECT / "public" / "cutouts", ignore_errors=True)
    for cid, src_path in capture_paths.items():
        shutil.copyfile(src_path, public_captures / f"{cid}.png")

    shutil.copyfile(run_dir / "narration.wav", REMOTION_PROJECT / "public" / "narration.wav")
    ref_outro = PROJECT / "reference" / "outro_narration.wav"
    if ref_outro.is_file():
        shutil.copyfile(ref_outro, REMOTION_PROJECT / "public" / "outro_narration.wav")

    from tools.cutouts import stage_cutouts
    try:
        stage_cutouts(brief, run_dir, REMOTION_PROJECT / "public")
    except ValueError as exc:
        raise StageError("cutouts", str(exc)) from exc

    # A single mastered mix avoids browser-dependent audio mixing differences.
    from tools.audio_master import prepare_audio
    audio = prepare_audio(run_dir, brief, FFMPEG, REMOTION_PROJECT / "public" / "music")
    brief["music"] = audio["music"]
    shutil.copyfile(audio["path"], REMOTION_PROJECT / "public" / "mixed_audio.wav")
    brief["mixedAudio"] = "mixed_audio.wav"
    brief_out = run_dir / "render_brief.json"
    brief_out.write_text(json.dumps(brief, indent=2), encoding="utf-8")
    (REMOTION_PROJECT / "src" / "brief.json").write_text(json.dumps(brief, indent=2), encoding="utf-8")

    return brief_out


def run_remotion_render(run_dir: Path, out_mp4: Path, brief_path: Path | None = None) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["node", str(REMOTION_PROJECT / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"), "render", REMOTION_COMPOSITION_ID, str(out_mp4.resolve()),
           "--codec=h264", "--crf=18", "--pixel-format=yuv420p", "--audio-bitrate=320k"]
    if brief_path and brief_path.exists():
        cmd.extend(["--props", str(brief_path)])
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(REMOTION_PROJECT),
                             timeout=1800, shell=False)
    if result.returncode != 0:
        raise StageError("remotion_render", "npx remotion render failed",
                          (result.stdout[-2000:] + "\n---STDERR---\n" + result.stderr[-2000:]))
    if not out_mp4.exists() or out_mp4.stat().st_size == 0:
        raise StageError("remotion_render", "remotion render exited 0 but produced no output file",
                          result.stdout[-1500:])


def run_remotion_still(frame: int, out_png: Path, brief_path: Path | None = None) -> None:
    """Render ONE frame of the composition via `npx remotion still --frame N`.
    Used for pre-full-render preview checks -- catches framing/black-frame/
    clipped-content bugs (like the Astra closing-headline bug) on a single
    still image instead of only discovering them after a full ~30-60s render.
    out_png MUST be absolute -- the subprocess cwd is REMOTION_PROJECT, so a
    relative path would land nested inside the Remotion project dir instead
    of the actual run_dir (hit this exact bug during Phase 2 testing)."""
    out_png = out_png.resolve()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["node", str(REMOTION_PROJECT / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"), "still", REMOTION_COMPOSITION_ID, str(out_png),
           "--frame", str(frame), "--overwrite"]
    if brief_path:
        cmd.extend(["--props", str(brief_path.resolve())])
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(REMOTION_PROJECT),
                             timeout=120, shell=False)
    if result.returncode != 0 or not out_png.exists() or out_png.stat().st_size == 0:
        raise StageError("remotion_still", f"still render of frame {frame} failed",
                          (result.stdout[-1500:] + "\n---STDERR---\n" + result.stderr[-1500:]))


def preview_shot_frames(
    run_dir: Path,
    shots: list[dict],
    transition_frames: int = TRANSITION_FRAMES,
    brief_path: Path | None = None,
) -> list[dict]:
    """
    Render start/mid/end preview stills for every shot BEFORE the full render.
    Uses batch render_previews.mjs when available to avoid spinning up Node/Chromium
    36 times sequentially.
    """
    preview_dir = run_dir / "previews"
    from tools.production_review import image_hash, build_review
    preview_key = _hash_inputs(
        "readable-preview-boundaries-v2",
        json.dumps(shots, sort_keys=True),
        brief_path.read_bytes() if brief_path else b"",
        *[p.read_bytes() for p in sorted((REMOTION_PROJECT / "src").rglob("*")) if p.is_file()],
        *[p.read_bytes() for p in sorted((run_dir / "captures").glob("*.png"))],
    )
    manifest = run_dir / "preview_manifest.json"
    if _read_cache_key(run_dir, "previews") == preview_key and manifest.exists():
        existing = json.loads(manifest.read_text(encoding="utf-8"))
        if existing and all(Path(p["png_path"]).is_file() and p.get("sha256") == image_hash(p["png_path"]) for p in existing):
            build_review(run_dir, shots, existing)
            return existing
    preview_dir.mkdir(parents=True, exist_ok=True)

    cumulative_frame = 0
    previews = []
    targets = []
    for i, shot in enumerate(shots):
        frames = shot["frames"]
        start_f = cumulative_frame + (min(transition_frames, frames // 3) if i else 0)
        mid_f = cumulative_frame + frames // 2
        end_f = cumulative_frame + max(frames - 1 - (transition_frames if i < len(shots) - 1 else 0), 0)
        samples = [("start", start_f), ("mid", mid_f), ("end", end_f)]
        cutouts = shot.get("cutouts", [shot["cutout"]] if shot.get("cutout") else [])
        for n, cue in enumerate(cutouts):
            tag = "cutout" if len(cutouts) == 1 else f"cutout_{n+1}"
            samples.append((tag, cumulative_frame + round((cue["start"] + cue["duration"] / 2) * 30)))
            if "narrationStartFrame" in cue:
                samples.append((tag + "_onset", cue["narrationStartFrame"] + 3))
            if cue.get('paperSrc'):
                samples.append((tag + '_settled', cumulative_frame + round(cue['start'] * 30) + 12))
                samples.append((tag + '_exit', cumulative_frame + round(cue['start'] * 30) + round(cue['duration'] * 30) - 4))
        for n, left in enumerate(cutouts):
            for m, right in enumerate(cutouts[n+1:], n+1):
                start = max(left['start'], right['start'])
                end = min(left['start'] + left['duration'], right['start'] + right['duration'])
                if end > start:
                    samples.append((f"cutout_pair_{n+1}_{m+1}", cumulative_frame + round((start + end) / 2 * 30)))
        for tag, f in samples:
            out_png = (preview_dir / f"shot{i+1:02d}_{tag}.png").resolve()
            previews.append({
                "shot_index": i + 1,
                "label": shot.get("label", ""),
                "tag": tag,
                "frame": f,
                "png_path": str(out_png),
            })
            targets.append({"frame": f, "path": str(out_png)})
        cumulative_frame += frames - transition_frames

    # Fast batch preview rendering
    batch_script = (REMOTION_PROJECT / "render_previews.mjs").resolve()
    batch_success = False
    if batch_script.exists():
        targets_file = (run_dir / "preview_targets.json").resolve()
        try:
            targets_file.write_text(json.dumps(targets), encoding="utf-8")
            cmd = ["node", str(batch_script), "--targets", str(targets_file)]
            if brief_path and Path(brief_path).exists():
                cmd.extend(["--brief", str(Path(brief_path).resolve())])
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(REMOTION_PROJECT), timeout=180)
            if res.returncode == 0 and all(Path(t["path"]).exists() and Path(t["path"]).stat().st_size > 0 for t in targets):
                batch_success = True
                log(run_dir, "  batch preview stills generated successfully via render_previews.mjs")
            else:
                log(run_dir, f"  batch preview script exited {res.returncode}; falling back to per-frame still runner")
        except Exception as e:
            log(run_dir, f"  batch preview error ({e}); falling back to per-frame still runner")
            batch_success = False
        finally:
            if targets_file.exists():
                targets_file.unlink(missing_ok=True)

    if not batch_success:
        # Fallback to individual remotion still execution
        for p in previews:
            out_png = Path(p["png_path"])
            run_remotion_still(p["frame"], out_png, brief_path)

    for preview in previews:
        preview['sha256'] = image_hash(preview['png_path'])
    build_review(run_dir, shots, previews)
    manifest.write_text(json.dumps(previews, indent=2), encoding="utf-8")
    _write_cache_key(run_dir, "previews", preview_key)
    return previews


def verify_final(out_mp4: Path, expected_duration: float, video_format: str = "short") -> dict:
    cmd = [str(FFMPEG), "-v", "error", "-i", str(out_mp4), "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise StageError("verify", "final decode failed", r.stderr[-1500:])

    probe = subprocess.run([str(FFMPEG), "-i", str(out_mp4)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    stderr = probe.stderr
    dur_match = re.search(r"Duration: (\d+):(\d+):([\d.]+)", stderr)
    if not dur_match:
        raise StageError("verify", "could not parse duration from ffmpeg output", stderr[-800:])
    h, m, s = dur_match.groups()
    actual_duration = int(h) * 3600 + int(m) * 60 + float(s)
    if abs(actual_duration - expected_duration) > 1.0:
        raise StageError("verify",
                          f"duration mismatch: expected {expected_duration:.2f}s, got {actual_duration:.2f}s",
                          stderr[-800:])
    has_video = "Video: h264" in stderr
    has_audio = "Audio: aac" in stderr
    if not (has_video and has_audio):
        raise StageError("verify", "missing expected video/audio streams", stderr[-800:])
    if video_format == "longform":
        if not re.search(r"\b1920x1080\b", stderr):
            raise StageError("verify", "Output must be 1920x1080 widescreen video for longform", stderr[-800:])
    else:
        if not re.search(r"\b1080x1920\b", stderr):
            raise StageError("verify", "Output must be 1080x1920 vertical video", stderr[-800:])
    if not re.search(r"\b30 fps\b", stderr):
        raise StageError("verify", "Output must use the 30fps caption/transition timeline", stderr[-800:])
    return {"duration": actual_duration, "decode_ok": True}


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def run_pipeline(brief_path: Path, run_dir: Path) -> None:
    """Serialize use of the shared Remotion public directory across agent hosts."""
    from contextlib import contextmanager

    @contextmanager
    def renderer_lock():
        lock_path = REMOTION_PROJECT / ".production.lock"
        with lock_path.open("a+b") as handle:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                handle.write(b"0")
                handle.flush()
                handle.seek(0)
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError as exc:
                    raise StageError("lock", "Another production run owns the renderer; resume when it finishes") from exc
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                yield
            finally:
                if os.name == "nt":
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(handle, fcntl.LOCK_UN)

    with renderer_lock():
        _run_pipeline(brief_path.resolve(), run_dir.resolve())


def _run_pipeline(brief_path: Path, run_dir: Path) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    log(run_dir, f"=== 2moroBrief pipeline start: {brief_path} ===")
    update_progress(run_dir, "pipeline_running", new_attempt=True, last_error=None,
                    next_action="Wait for produce.ps1 run to finish, then read status")

    try:
        update_progress(run_dir, "validating_inputs", next_action="Validate the brief and required cutout assets")
        brief = load_brief(brief_path)
        from tools.story_plan import write_story_plan
        write_story_plan(brief, run_dir)
        from tools.verify_sources import verify_brief_claims
        from tools.source_grounding import audit_live
        update_progress(run_dir, "verifying_sources", next_action="Check primary sources before capture or narration")
        schema_report = verify_brief_claims(brief_path)
        source_report = audit_live(brief) if schema_report["ok"] else schema_report
        (run_dir / "source_verification.json").write_text(json.dumps(source_report, indent=2), encoding="utf-8")
        if not source_report["ok"]:
            raise StageError("sources", "Source audit failed before narration/rendering", "See source_verification.json")
        from tools.cutouts import validate_cutouts
        try:
            validate_cutouts(brief, run_dir)
        except ValueError as exc:
            raise StageError("cutouts", str(exc)) from exc
        # Keep the original editorial input distinct from derived renderer props.
        if brief_path != run_dir / "brief.json":
            shutil.copyfile(brief_path, run_dir / "brief.json")
        video_format = brief.get("format", "short")
        thumbnail = run_dir / "thumbnail.jpg"
        if not thumbnail.exists():
            raise StageError("thumbnail", f"Generate the required {'16:9' if video_format == 'longform' else '9:16'} AI thumbnail as thumbnail.jpg before production")
        from PIL import Image
        with Image.open(thumbnail) as img:
            if video_format == "longform":
                if img.width < 1280 or abs(img.width / img.height - 16 / 9) > .015:
                    raise StageError("thumbnail", "thumbnail.jpg must be a landscape 16:9 image at least 1280 pixels wide for longform")
            else:
                if img.width < 720 or abs(img.width / img.height - 9 / 16) > .01:
                    raise StageError("thumbnail", "thumbnail.jpg must be a portrait 9:16 image at least 720 pixels wide")

        captures_dir = run_dir / "captures"
        update_progress(run_dir, "capturing_evidence", next_action="Capture or reuse audited source images")
        captures_key = _capture_key(brief["captures"])
        expected_capture_files = {c["id"]: captures_dir / f"{c['id']}.png" for c in brief["captures"]}
        assets_json = run_dir / "assets.json"
        captures_cache_ok = validate_capture_cache(run_dir, brief["captures"])
        if captures_cache_ok:
            log(run_dir, "Stage 1/4: verified measured captures unchanged, skipping (resume)")
            capture_paths = expected_capture_files
        else:
            log(run_dir, "Stage 1/4: capturing screenshots...")
            capture_paths = run_captures(run_dir, brief["captures"], max_per_agent=5)
            _write_cache_key(run_dir, "captures", captures_key)
            log(run_dir, f"  captured {len(capture_paths)} screenshots")

        if assets_json.exists():
            measured = {a["id"]: a for a in json.loads(assets_json.read_text(encoding="utf-8"))}
            for shot in brief["shots"]:
                asset = measured.get(shot["capture_id"])
                if asset:
                    shot["bbox"] = asset["bbox"]
                    if asset.get("highlights"):
                        shot["highlights"] = asset["highlights"]
                        shot["highlightTheme"] = asset.get("highlight_theme") or "light"
                bottom = measured.get(shot.get("splitBottomCaptureId"))
                if bottom:
                    shot["splitBottomBbox"] = bottom["bbox"]

        from tools.capture_readability import assess_readability
        readability = assess_readability(brief, json.loads(assets_json.read_text(encoding="utf-8")), run_dir, make_sheet=True)
        for row in readability['shots']:
            for warning in row['warnings']:
                log(run_dir, f"  [Readability] shot {row['shot']}: {warning}")

        update_progress(run_dir, "generating_narration", next_action="Generate or reuse the narration audio")
        metrics = ensure_narration(run_dir, brief)
        total_dur = metrics["output"]["duration_seconds"]
        log(run_dir, f"  narration: {total_dur:.2f}s")

        shots = brief["shots"]
        if brief.get("shotTiming") == "sentences":
            spoken = apply_sentence_timing(shots, metrics)
            (run_dir / "shot_timing.json").write_text(json.dumps(spoken, indent=2), encoding="utf-8")
            write_story_plan(brief, run_dir, measured_shots=shots)
        try:
            validate_cutouts(brief, run_dir)
        except ValueError as exc:
            raise StageError("cutouts", str(exc)) from exc
        total_shot_dur = sum(s["duration"] for s in shots)
        outro_dur = sum(s.get("duration", 3.5) for s in shots if s.get("type") == "outro")
        expected_dur = total_dur + outro_dur
        if abs(total_shot_dur - expected_dur) > 1.0:
            raise StageError("shot_plan",
                              f"shot durations sum to {total_shot_dur:.2f}s but expected duration is {expected_dur:.2f}s (narration {total_dur:.2f}s + outro {outro_dur:.2f}s)")
        for i, shot in enumerate(shots, 1):
            if shot.get("type") != "outro" and shot["capture_id"] not in capture_paths:
                raise StageError("shot_plan", f"shot {i} references unknown capture_id '{shot['capture_id']}'")

        log(run_dir, "Stage 3/4: computing exact-aspect crop rects...")
        compute_crops(shots)

        log(run_dir, "Stage 3/4: deriving frame-exact shot timing & subtitle cues...")
        shot_durations = [s["duration"] for s in shots]
        frame_lengths = compute_frame_boundaries(shot_durations, fps=30, actual_wav_duration=expected_dur)
        # TRANSITION_FRAMES must match Composition.tsx's TransitionSeries crossfade
        # length exactly, or the padded total stops matching the narration length.
        frame_lengths = apply_transition_padding(frame_lengths, transition_frames=TRANSITION_FRAMES)
        for shot, frames in zip(shots, frame_lengths):
            shot["frames"] = frames

        chapters = []
        cum_f = 0
        seen_chapter = None
        for s in shots:
            ch = str(s.get("chapter") or "").strip()
            if ch and ch != seen_chapter and s.get("type") != "outro":
                sec = int(cum_f // 30) if chapters else 0
                chapters.append({"seconds": sec, "timestamp": f"{sec // 60:02d}:{sec % 60:02d}", "title": ch})
                seen_chapter = ch
            cum_f += s["frames"] - TRANSITION_FRAMES
        if chapters:
            (run_dir / "chapters.json").write_text(json.dumps(chapters, indent=2), encoding="utf-8")

        # Generate synchronized subtitle cues
        from tools.caption_timing import caption_cues
        update_progress(run_dir, "aligning_captions", next_action="Align caption and cutout onsets to actual speech")
        aligned_path = run_dir / "aligned_words.json"
        if aligned_path.exists():
            from tools.acoustic_alignment import reviewed_override
            try:
                aligned = reviewed_override(run_dir, metrics)
            except (ValueError, OSError) as exc:
                raise StageError("caption_alignment", str(exc)) from exc
        else:
            from tools.acoustic_alignment import ensure_alignment
            log(run_dir, "Aligning caption words to narration audio...")
            try:
                aligned = ensure_alignment(run_dir, metrics, ALIGNMENT_PY)
            except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                raise StageError("caption_alignment", str(exc)) from exc
        brief["captions"] = caption_cues(metrics, fps=30, aligned_words=aligned)
        (run_dir / "captions.json").write_text(json.dumps(brief["captions"], indent=2), encoding="utf-8")

        log(run_dir, "Stage 3/4: staging assets + rendering via Remotion...")
        update_progress(run_dir, "mastering_audio", next_action="Stage graphics and master the speech-first audio mix")
        brief_out = stage_remotion_assets(run_dir, brief, capture_paths)

        log(run_dir, "Stage 3/4: generating preview stills (start/mid/end per shot)...")
        update_progress(run_dir, "rendering_previews", next_action="Render phone-size review frames and cutout onsets")
        previews = preview_shot_frames(run_dir, shots, brief_path=brief_out)
        log(run_dir, f"  {len(previews)} preview stills at {run_dir / 'previews'}")

        final_mp4 = run_dir / "final.mp4"
        update_progress(run_dir, "rendering_video", next_action="Render or reuse the video; encoding is not editorial approval")
        renderer_files = sorted((REMOTION_PROJECT / "src").rglob("*"))
        render_key = _hash_inputs(brief_out.read_bytes(), (run_dir / "mixed_audio.wav").read_bytes(),
                                 *[p.read_bytes() for p in renderer_files if p.is_file()],
                                 *[p.read_bytes() for p in capture_paths.values()], "h264-crf18-v1")
        if final_mp4.exists() and _read_cache_key(run_dir, "render") == render_key:
            log(run_dir, "  Render inputs unchanged; reusing existing video")
        else:
            run_remotion_render(run_dir, final_mp4, brief_path=brief_out)
            _write_cache_key(run_dir, "render", render_key)

        log(run_dir, "Stage 4/4: verifying final video...")
        update_progress(run_dir, "checking_output", next_action="Check encoded video duration and format")
        verify_result = verify_final(final_mp4, expected_dur, video_format=video_format)

        (run_dir / "result.json").write_text(json.dumps({
            "status": "done",
            "format": video_format,
            "final_video": str(final_mp4),
            "duration": verify_result["duration"],
            "shot_count": len(shots),
            "renderer": "remotion",
            "caption_timing": "aligned" if aligned is not None else "estimated",
            "source_report": "source_verification.json",
            "audio_report": "audio_master_report.json",
            "cutout_report": "cutout_manifest.json",
        }, indent=2), encoding="utf-8")
        log(run_dir, f"=== DONE: {final_mp4} ({verify_result['duration']:.2f}s, {len(shots)} shots) ===")

        # Automatically stage freshly rendered video and package to Documents/2moroBrief Draft
        (run_dir / "error.json").unlink(missing_ok=True)
        from tools.editorial_gate import prepare_review
        prepare_review(run_dir)
        update_progress(run_dir, "staging_draft", next_action="Package the video, assets and review reports into Draft")
        draft_video = stage_to_draft(run_dir, final_mp4)
        log(run_dir, f"[Draft] Staged video and run folder to: {draft_video}")
        update_progress(run_dir, "draft_staged", last_error=None,
                        next_action="Editorial review of the Draft (contact sheets, video, audio); approve only on user command")

    except StageError as e:
        write_error(run_dir, e)
        update_progress(run_dir, f"failed_{e.stage}", last_error=e.message,
                        next_action="Fix that input per error.json, then rerun produce.ps1 run on this same run dir")
        log(run_dir, f"=== FAILED at stage '{e.stage}': {e.message} ===")
        sys.exit(1)
    except Exception as e:
        err = StageError("unknown", str(e), traceback.format_exc())
        write_error(run_dir, err)
        update_progress(run_dir, "failed_unknown", last_error=str(e),
                        next_action="Read error.json traceback, repair the pipeline defect, rerun on this same run dir")
        log(run_dir, f"=== FAILED (unexpected): {e} ===")
        sys.exit(1)


def stage_to_draft(run_dir: Path, final_mp4: Path) -> Path:
    """Stage rendered video and run package to a self-contained folder in Documents/2moroBrief Draft."""
    DRAFT_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    slug = re.sub(r"^\d{4}-\d{2}-\d{2}_", "", run_dir.name).replace("_", "-")
    folder_name = f"{today}_{slug}"
    dest_folder = DRAFT_DIR / folder_name
    return _copy_package(run_dir, dest_folder, archive_existing=True)


def _copy_package(run_dir: Path, destination: Path, archive_existing=False) -> Path:
    """Stage before committing; preserve old Draft notes and immutable Final files."""
    import tempfile
    import uuid
    root, source = destination.parent.resolve(), run_dir.resolve()
    destination = root / destination.name
    if destination.resolve().is_relative_to(source) or source.is_relative_to(destination.resolve()):
        raise StageError('packaging', 'Source and destination packages cannot contain one another')
    root.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix='.staging-', dir=root)).resolve()
    if not temporary.is_relative_to(root):
        raise StageError('packaging', 'Invalid staging destination')
    shutil.copytree(source, temporary, dirs_exist_ok=True)
    shutil.copyfile(temporary / 'final.mp4', temporary / f'{destination.name}.mp4')
    archived = None
    if destination.exists():
        if not archive_existing:
            raise StageError('approval', 'Final destination already exists; use a separately named revision run')
        history = root / '.history'
        history.mkdir(exist_ok=True)
        archived = history / f'{destination.name}-{uuid.uuid4().hex[:12]}'
        # Both move targets are explicit children of the selected package root.
        if not destination.resolve().is_relative_to(root) or not archived.resolve().is_relative_to(root):
            raise StageError('packaging', 'Invalid archive destination')
        destination.rename(archived)
    try:
        temporary.rename(destination)
    except OSError:
        if archived and not destination.exists():
            archived.rename(destination)
        raise
    return destination


def promote_to_final(run_dir: Path) -> Path:
    """Promote approved video, thumbnail, and all related assets into a dedicated self-contained folder in Final."""
    from tools.editorial_gate import validate_review, production_digest, read, save
    run_dir = run_dir.resolve()
    try:
        review = validate_review(run_dir)
        res_meta = read(run_dir / 'result.json')
        verify_final(run_dir / 'final.mp4', res_meta['duration'], video_format=res_meta.get('format', 'short'))
    except (ValueError, OSError) as exc:
        raise StageError('approval', str(exc)) from exc
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    slug = re.sub(r'^\d{4}-\d{2}-\d{2}_', '', run_dir.name).replace("_", "-")
    folder_name = f"{today}_{slug}"
    dest_folder = run_dir if run_dir.parent == FINAL_DIR.resolve() else FINAL_DIR / folder_name
    if dest_folder.exists():
        approval = read(dest_folder / 'approval.json') if (dest_folder / 'approval.json').is_file() else {}
        if approval.get('production_sha256') == review['production_sha256'] == production_digest(dest_folder):
            return dest_folder  # Idempotent: leave destination receipts and operator notes untouched.
        if dest_folder != run_dir or approval:
            raise StageError('approval', 'Existing Final package is immutable. Preserve its upload receipt and use a separately named revision run')
    else:
        dest_folder = _copy_package(run_dir, dest_folder)
        try:
            validate_review(dest_folder)
        except ValueError as exc:
            raise StageError('approval', 'Copied package changed during staging: ' + str(exc)) from exc
    save(dest_folder / 'approval.json', {'version': 1, 'production_sha256': review['production_sha256'],
         'editorial_review_sha256': review['input_sha256'], 'approved_at': datetime.now().astimezone().isoformat(),
         'basis': 'Explicit user Final approval executed through produce.ps1 approve; does not authorize publication'})
    return dest_folder


def preparation_status(run_dir: Path) -> dict:
    """Read-only inventory, including runs that never reached the pipeline."""
    required = ("brief.json", "thumbnail.jpg")
    missing = [name for name in required if not (run_dir / name).is_file()]
    cutouts = sorted(p.name for p in (run_dir / "cutouts").glob("*.png"))
    if len(cutouts) < 3:
        missing.append("at least 3 cutout PNGs")
    started = (run_dir / "log.txt").is_file()
    progress_path = run_dir / "production_progress.json"
    progress = None
    if progress_path.is_file():
        try:
            data = json.loads(progress_path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict):
                raise ValueError("checkpoint must be an object")
            progress = {k: data[k] for k in ("stage", "started_at", "updated_at", "attempts", "last_error", "next_action") if k in data}
        except (ValueError, TypeError):
            progress = {"error": "production_progress.json is invalid; inspect and repair it"}
    return {
        "run_exists": run_dir.is_dir(),
        "pipeline_has_started": started,
        "missing_input_files": missing,
        "cutout_files": cutouts,
        "capture_count": len(list((run_dir / "captures").glob("*.png"))),
        "image_handoff_available": (run_dir / "image_handoff.md").is_file(),
        "review_files": [name for name in ("story_plan.md", "cutout_plan.md", "image_handoff.md",
                         "editorial_review.json", "approval.json",
                         "narration_plan.json", "narration_review.json", "script_spoken.txt",
                         "pretest_targets.json", "capture_readability.json", "capture_phone_sheet.jpg",
                         "cutout_quality.json", "cutout_contact_sheet.jpg", "review.html", "review_checklist.md")
                         if (run_dir / name).is_file()],
        "progress": progress,
        "note": "File inventory only, not quality validation or proof that a process is running.",
        "next_action": ("Inspect progress/image_handoff and prepare missing inputs in this same run; then use verify and run."
                        if missing else "Read existing reports and use verify/run to validate or resume this same run."),
    }


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    from scripts.youtube_upload import add_commands
    add_commands(sub)

    run_p = sub.add_parser("run")
    run_p.add_argument("--brief", required=True, type=Path)
    run_p.add_argument("--run-dir", required=True, type=Path)

    app_p = sub.add_parser("approve")
    app_p.add_argument("--run-dir", required=True, type=Path)

    ver_p = sub.add_parser("verify")
    ver_p.add_argument("--brief", required=True, type=Path)
    for command, help_text in (
            ('source-check', 'Check live sources before image generation; writes the bound source report'),
            ('voice-check', 'Check sources and generate reusable narration for early listening before assets')):
        command_p = sub.add_parser(command, help=help_text)
        command_p.add_argument('--brief', required=True, type=Path)
    for command, help_text in (
            ('review-template', 'Prepare a pending operator review; preserve old notes when artifacts change'),
            ('review-check', 'Validate recorded operator review and artifact integrity; grants no Final approval')):
        command_p = sub.add_parser(command, help=help_text)
        command_p.add_argument('--run-dir', required=True, type=Path)
    plan_p = sub.add_parser("plan", help="Write an offline storyboard and editorial checks before asset generation")
    plan_p.add_argument("--brief", required=True, type=Path)
    plan_p.add_argument("--output-dir", type=Path, help="Defaults to the brief directory")
    cut_p = sub.add_parser("cutout-check", help="Validate and preview one native transparent PNG before generating the remaining cutouts")
    cut_p.add_argument("--file", required=True, type=Path)
    cut_p.add_argument("--output-dir", type=Path, help="Defaults to checks/<asset-name> beside the input PNG")
    pre_p = sub.add_parser("pretest", help="Check every capture target in headless Chromium before harvesting")
    pre_p.add_argument("--brief", required=True, type=Path)
    ret_p = sub.add_parser("retention", help="Per-shot YouTube audience retention for an uploaded package")
    ret_p.add_argument("--run-dir", required=True, type=Path)
    sub.add_parser("doctor", help="Print compact runtime/dependency readiness JSON")
    status_p = sub.add_parser("status", help="Read run result/error reports without rerunning work")
    status_p.add_argument("--run-dir", required=True, type=Path)

    args = parser.parse_args()

    if args.command in {"upload", "youtube-auth"}:
        from scripts.youtube_upload import run, auth
        try:
            report = auth(args) if args.command == "youtube-auth" else run(args, FINAL_DIR)
            print(json.dumps(report, indent=2))
        except Exception as exc:
            print(json.dumps({"status": "error", "message": str(exc)}))
            sys.exit(1)
    elif args.command in {'source-check', 'voice-check', 'review-template', 'review-check'}:
        try:
            if args.command == 'voice-check':
                report = check_voice_early(args.brief.resolve())
            elif args.command == 'source-check':
                check_sources_early(args.brief.resolve())
                report = {'status': 'source_matching_complete', 'report': str(args.brief.parent / 'source_verification.json'),
                          'note': 'Still requires editorial meaning and publication-date review'}
            else:
                from tools.editorial_gate import prepare_review, validate_review
                if args.command == 'review-template':
                    prepare_review(args.run_dir)
                    report = {'status': 'review_template_ready', 'file': str(args.run_dir / 'editorial_review.json')}
                else:
                    report = validate_review(args.run_dir)
            print(json.dumps(report, indent=2))
        except (OSError, ValueError, StageError) as exc:
            print(json.dumps({'status': 'error', 'message': str(exc)}))
            sys.exit(1)
    elif args.command == "doctor":
        import importlib.util
        try:
            narration_health = narration_identity()
        except StageError as exc:
            narration_health = {"ok": False, "message": str(exc), "detail": exc.detail}
        checks = {"python": sys.executable, "ffmpeg": FFMPEG.is_file(),
                  "narration_python": KOKORO_PY.is_file(), "narration_script": KOKORO_GEN.is_file(),
                  "narration_runtime": bool(narration_health.get("ok")), "narration_details": narration_health,
                  "alignment_python": ALIGNMENT_PY.is_file(), "outro_voice": (PROJECT / "reference" / "outro_narration.wav").is_file(),
                  "node": bool(shutil.which("node")),
                  "remotion": (REMOTION_PROJECT / "node_modules" / "@remotion" / "cli" / "remotion-cli.js").is_file(),
                  "pillow": importlib.util.find_spec("PIL") is not None,
                  "playwright": importlib.util.find_spec("playwright") is not None,
                  "music": all((REMOTION_PROJECT / "public" / "music" / f).is_file() for f in MUSIC_LIBRARY)}
        checks["ok"] = all(v for k, v in checks.items() if k not in ("python", "narration_details"))
        print(json.dumps(checks, indent=2))
        if not checks["ok"]:
            sys.exit(1)
    elif args.command == "cutout-check":
        from tools.cutout_assets import check_single_asset
        try:
            report = check_single_asset(args.file, args.output_dir)
            print(json.dumps(report, indent=2))
            if not report['ok']:
                sys.exit(1)
        except (OSError, ValueError) as exc:
            print(json.dumps({'ok': False, 'status': 'error', 'message': str(exc)}))
            sys.exit(1)
    elif args.command == "plan":
        from tools.story_plan import write_story_plan
        try:
            brief = json.loads(args.brief.read_text(encoding="utf-8-sig"))
            ensure_outro_shot(brief)
            report = write_story_plan(brief, args.output_dir or args.brief.parent)
            print(json.dumps(report, indent=2))
        except (OSError, ValueError, TypeError) as exc:
            print(json.dumps({"status": "error", "message": str(exc)}))
            sys.exit(1)
    elif args.command == "pretest":
        from tools.pretest_targets import main as pretest_main
        sys.argv = [sys.argv[0], "--brief", str(args.brief)]
        pretest_main()
    elif args.command == "retention":
        from tools.retention_report import main as retention_main
        sys.argv = [sys.argv[0], "--run-dir", str(args.run_dir)]
        retention_main()
    elif args.command == "status":
        reports = {}
        for name in ("result.json", "error.json", "story_plan.json", "narration_review.json", "quality_review.json", "cutout_manifest.json", "cutout_quality.json", "audio_master_report.json", "source_verification.json", "swarm_harvest_summary.json", "capture_readability.json"):
            path = args.run_dir / name
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                reports[name] = {k: v for k, v in data.items() if k in {"ok", "status", "stage", "message", "duration", "shot_count", "caption_timing", "cached", "target_lufs", "ducking", "total_approved", "total_rejected", "total_reused", "elapsed_seconds", "concurrency", "contact_sheet", "preview_count", "long_shots", "review_page", "shot_sheets", "next_action", "measured_output", "word_count", "timing", "issues", "warnings", "priorities"}}
        print(json.dumps({"run_dir": str(args.run_dir), "preparation": preparation_status(args.run_dir), "reports": reports}, indent=2))
    elif args.command == "run":
        run_pipeline(args.brief, args.run_dir)
    elif args.command == "approve":
        try:
            promoted = promote_to_final(args.run_dir)
            print(f"=== APPROVED: Promoted {args.run_dir.name} to {promoted} ===")
        except (OSError, ValueError, StageError) as exc:
            print(json.dumps({'status': 'error', 'message': str(exc)}))
            sys.exit(1)
    elif args.command == "verify":
        brief = load_brief(args.brief)
        from tools.cutouts import validate_cutouts
        try:
            validate_cutouts(brief, args.brief.parent)
        except ValueError as exc:
            print(json.dumps({"ok": False, "stage": "cutouts", "error": str(exc)}))
            sys.exit(1)
        from tools.source_grounding import audit_live
        report = audit_live(brief)
        print(json.dumps(report, indent=2))
        if not report["ok"]:
            sys.exit(1)


if __name__ == "__main__":
    main()
