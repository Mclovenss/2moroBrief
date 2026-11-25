"""Local, reproducible speech-first mastering; no model calls or downloaded music.

Filter reference: https://ffmpeg.org/ffmpeg-filters.html (loudnorm,
sidechaincompress, amix, afade, alimiter). Targets are editorial defaults,
not a claim that any platform requires a specific loudness.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import wave

VERSION = 2
TRACKS = ("cool_analytical.wav", "corporate_ambient.wav", "dark_investigative.wav")
MOODS = {"analytical": TRACKS[0], "coding": TRACKS[0], "tools": TRACKS[0],
         "upbeat": TRACKS[1], "announcement": TRACKS[1], "ambient": TRACKS[1],
         "investigative": TRACKS[2], "security": TRACKS[2], "dark": TRACKS[2],
         "civic": TRACKS[0], "hopeful": TRACKS[1]}


def _hash(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def select_music(brief: dict, music_dir: Path) -> Path | None:
    explicit = brief.get("music")
    if explicit is False:
        return None
    if isinstance(explicit, str) and explicit:
        # Support the renderer's music/<filename> form but never arbitrary paths.
        name = explicit.removeprefix("music/")
        if name not in TRACKS:
            raise ValueError(f"Unknown soundtrack {explicit!r}; choose from {TRACKS}")
    else:
        mood = str(brief.get("musicMood", "")).lower()
        seed = str(brief.get("slug") or brief.get("title") or brief.get("script") or "2moroBrief")
        name = MOODS.get(mood) or TRACKS[int(hashlib.sha256(seed.encode()).hexdigest(), 16) % len(TRACKS)]
    path = Path(music_dir) / name
    if not path.is_file():
        raise FileNotFoundError(f"Soundtrack missing: {path}")
    return path


def _duration(path: Path, ffmpeg: Path) -> float:
    try:
        with wave.open(str(path), "rb") as audio:
            value = audio.getnframes() / audio.getframerate()
    except (wave.Error, EOFError):
        probe = ffmpeg.with_name("ffprobe.exe" if ffmpeg.suffix == ".exe" else "ffprobe")
        if probe.exists():
            result = subprocess.run([str(probe), "-v", "error", "-show_entries", "format=duration",
                                     "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                                    check=True, capture_output=True, text=True, timeout=30)
            value = float(result.stdout.strip())
        else:
            # imageio supplies ffmpeg without a sibling ffprobe; approved music
            # may be float WAV, which Python 3.11's wave reader cannot open.
            result = subprocess.run([str(ffmpeg), "-hide_banner", "-nostdin", "-i", str(path),
                                     "-t", "0", "-f", "null", "-"],
                                    check=True, capture_output=True, text=True, timeout=30)
            match = re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)', result.stderr)
            if not match:
                raise ValueError(f'Cannot measure audio duration: {path.name}')
            h, m, s = map(float, match.groups())
            value = h * 3600 + m * 60 + s
    if not math.isfinite(value) or value <= 0:
        raise ValueError("Narration has no positive finite duration")
    return value


def prepare_audio(run_dir: Path, brief: dict, ffmpeg: Path, music_dir: Path) -> dict:
    """Write mixed_audio.wav and audio_master_report.json; reuse verified cache.

    music=False disables music, music selects an existing approved filename,
    musicMood selects an optional preset; musicVolume is clamped to 0..0.12.
    The returned path is a Path, and report is JSON serializable.
    """
    run_dir, ffmpeg = Path(run_dir), Path(ffmpeg)
    narration = run_dir / "narration.wav"
    volume = float(brief.get("musicVolume", 0.06))
    if not math.isfinite(volume):
        raise ValueError("musicVolume must be finite")
    volume = max(0.0, min(0.12, volume))
    music = select_music(brief, music_dir) if volume > 0 else None
    narration_duration = _duration(narration, ffmpeg)
    total_shots_duration = sum(s.get("duration", 0) for s in brief.get("shots", []))
    duration = max(narration_duration, total_shots_duration) if total_shots_duration > 0 else narration_duration
    music_duration = _duration(music, ffmpeg) if music else 0
    seed = str(brief.get("slug") or brief.get("title") or brief.get("script") or "2moroBrief")
    fraction = int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16) / 0xffffffff
    music_start = float(brief.get("musicStart", round(max(0, music_duration - duration) * fraction, 3))) if music else 0
    if not math.isfinite(music_start) or music_start < 0 or (music and music_start >= music_duration):
        raise ValueError("musicStart must be a finite time inside the selected track")
    settings = {"version": VERSION, "narration_sha256": _hash(narration),
                "music_sha256": _hash(music) if music else None,
                "music": music.name if music else None, "music_volume": volume, "music_start": music_start,
                "duration": round(duration, 3),
                "ffmpeg": str(ffmpeg.resolve()),
                "ffmpeg_mtime_ns": ffmpeg.stat().st_mtime_ns if ffmpeg.exists() else None}
    key = hashlib.sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()
    output, report_path = run_dir / "mixed_audio.wav", run_dir / "audio_master_report.json"
    if output.exists() and report_path.exists():
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
            if report.get("cache_key") == key and report.get("output_sha256") == _hash(output):
                return {"path": output, "music": settings["music"], "report": report, "cached": True}
        except (ValueError, OSError):
            pass
    cmd = [str(ffmpeg), "-hide_banner", "-nostdin", "-y", "-i", str(narration)]
    speech = "[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=70,loudnorm=I=-16:TP=-2:LRA=7,apad"
    if music:
        cmd += ["-stream_loop", "-1", "-ss", str(music_start), "-i", str(music)]
        fade = min(1.2, duration / 3)
        graph = (speech + ",asplit=2[voice][key];"
                 f"[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={duration:.6f},"
                 f"asetpts=PTS-STARTPTS,highpass=f=90,lowpass=f=10000,equalizer=f=2500:t=o:w=2:g=-3,"
                 f"volume={volume},afade=t=in:d={fade:.6f},"
                 f"afade=t=out:st={duration-min(2.5,duration/3):.6f}:d={min(2.5,duration/3):.6f}[bed];"
                 "[bed][key]sidechaincompress=threshold=0.025:ratio=8:attack=15:release=350:makeup=1[ducked];"
                 "[voice][ducked]amix=inputs=2:duration=first:normalize=0[mix];")
    else:
        graph = speech + "[mix];"
    graph += ("[mix]loudnorm=I=-16:TP=-1.5:LRA=7:print_format=json,aresample=48000,"
              "alimiter=limit=0.841395:level=false:latency=true[out]")
    temporary = run_dir / "mixed_audio.tmp.wav"
    cmd += ["-filter_complex", graph, "-map", "[out]", "-t", f"{duration:.6f}",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(temporary)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=max(120, duration * 8))
        if result.returncode:
            raise RuntimeError(f"Audio mastering failed: {result.stderr[-4000:]}")
        measurements = [json.loads(block) for block in re.findall(r'\{[^{}]*"input_i"[^{}]*\}', result.stderr)]
        scan = subprocess.run([str(ffmpeg), "-hide_banner", "-nostdin", "-i", str(temporary),
                               "-af", "loudnorm=I=-16:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
                              check=True, capture_output=True, text=True, timeout=max(120, duration * 4))
        measured = [json.loads(block) for block in re.findall(r'\{[^{}]*"input_i"[^{}]*\}', scan.stderr)]
        report = {**settings, "cache_key": key, "duration_seconds": duration,
                  "sample_rate": 48000, "channels": 2, "target_lufs": -16,
                  "target_true_peak_db": -1.5, "ducking": bool(music),
                  "loudnorm": measurements[-1] if measurements else {},
                  "measured_output": measured[-1] if measured else {},
                  "music_eq": "90Hz highpass, 10kHz lowpass, -3dB at 2.5kHz" if music else None,
                  "output_sha256": _hash(temporary)}
        temporary.replace(output)
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    finally:
        temporary.unlink(missing_ok=True)
    return {"path": output, "music": settings["music"], "report": report, "cached": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--brief", type=Path, required=True)
    parser.add_argument("--ffmpeg", type=Path, required=True)
    parser.add_argument("--music-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare_audio(args.run_dir, json.loads(args.brief.read_text(encoding="utf-8")),
                                  args.ffmpeg, args.music_dir), default=str, indent=2))
