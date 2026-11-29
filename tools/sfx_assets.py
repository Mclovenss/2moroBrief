"""Deterministic editorial SFX generator for 2moroBrief documentary transitions and cutouts.

Generates clean, royalty-free, reproducible 48 kHz stereo PCM16 WAV sound effects:
  - paper_whoosh.wav : soft broadsheet page-turn / card-slide air whoosh (0.36s)
  - cutout_slap.wav  : tactile scissor-cut paper slap & pin tap (0.20s)
  - stat_chime.wav   : restrained low-mid documentary pulse chime for stat/quote reveals (0.42s)
"""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

RATE = 48000


def _write_stereo_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(s) for s in samples), default=1.0) or 1.0
    scale = min(1.0, 0.88 / peak)
    buf = bytearray()
    for s in samples:
        v = max(-32767, min(32767, int(round(s * scale * 32767))))
        buf += struct.pack("<hh", v, v)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(bytes(buf))


def _make_paper_whoosh(duration: float = 0.36) -> list[float]:
    rng = random.Random(20261124)
    n = int(RATE * duration)
    out = [0.0] * n
    lp1, lp2, hp = 0.0, 0.0, 0.0
    prev_x = 0.0
    for i in range(n):
        t = i / n
        # Smooth bell envelope peaking at 38% for natural card-slide swoosh
        env = (math.sin(math.pi * (t ** 0.72)) ** 1.8)
        white = rng.uniform(-1.0, 1.0)
        # Sweep cutoff up then down for air movement sensation
        cutoff = 0.03 + 0.16 * math.sin(math.pi * t)
        lp1 += cutoff * (white - lp1)
        lp2 += cutoff * (lp1 - lp2)
        # Remove sub-rumble via gentle 1-pole highpass
        hp = 0.96 * (hp + lp2 - prev_x)
        prev_x = lp2
        # Subtle warm low body underneath the paper brush
        body = 0.14 * math.sin(2 * math.pi * (165.0 - 75.0 * t) * (i / RATE)) * math.exp(-t * 5.0)
        out[i] = (hp * 0.95 + body) * env
    return out


def _make_cutout_slap(duration: float = 0.20) -> list[float]:
    rng = random.Random(20261125)
    n = int(RATE * duration)
    out = [0.0] * n
    lp = 0.0
    for i in range(n):
        t = i / RATE
        # Crisp tactile paper snap (first 45ms) + soft wooden desk thump (145->58Hz)
        snap_env = math.exp(-t / 0.018) * (1.0 - math.exp(-t / 0.0018))
        white = rng.uniform(-1.0, 1.0)
        lp += 0.32 * (white - lp)
        snap = (white - lp * 0.55) * snap_env * 0.72
        freq = 145.0 * math.exp(-t * 16.0) + 56.0
        thump_env = math.exp(-t / 0.042) * (1.0 - math.exp(-t / 0.002))
        thump = math.sin(2 * math.pi * freq * t) * thump_env * 0.65
        out[i] = snap + thump
    return out


def _make_stat_chime(duration: float = 0.42) -> list[float]:
    n = int(RATE * duration)
    out = [0.0] * n
    for i in range(n):
        t = i / RATE
        env = math.exp(-t / 0.13) * (1.0 - math.exp(-t / 0.006))
        # Warm muted documentary fifth (D4 + A4 + subtle harmonic)
        tone = (
            0.58 * math.sin(2 * math.pi * 293.66 * t)
            + 0.30 * math.sin(2 * math.pi * 440.0 * t)
            + 0.12 * math.sin(2 * math.pi * 880.0 * t) * math.exp(-t / 0.06)
        )
        out[i] = tone * env
    return out


def _make_hook_thud(duration: float = 0.38) -> list[float]:
    """Low cinematic documentary impact at Frame 0 to freeze mobile scrollers."""
    rng = random.Random(20261129)
    n = int(RATE * duration)
    out = [0.0] * n
    lp = 0.0
    for i in range(n):
        t = i / RATE
        # Sub-bass pitch drop 105 Hz -> 42 Hz with crisp initial transient click
        freq = 42.0 + 63.0 * math.exp(-t * 14.0)
        sub_env = math.exp(-t / 0.11) * (1.0 - math.exp(-t / 0.003))
        sub = math.sin(2 * math.pi * freq * t) * sub_env * 0.85
        white = rng.uniform(-1.0, 1.0)
        lp += 0.18 * (white - lp)
        click = lp * math.exp(-t / 0.014) * 0.35
        out[i] = sub + click
    return out


def _make_tension_riser(duration: float = 0.65) -> list[float]:
    """Subtle ascending filtered air-and-tone swell leading into stat/quote/split reveals."""
    rng = random.Random(20261130)
    n = int(RATE * duration)
    out = [0.0] * n
    lp1, lp2 = 0.0, 0.0
    for i in range(n):
        u = i / n
        t = i / RATE
        # Smooth exponential crescendo tapering cleanly in the last 10% to avoid any click
        tail = 1.0 if u < 0.90 else max(0.0, (1.0 - u) / 0.10)
        env = (u ** 2.1) * tail
        white = rng.uniform(-1.0, 1.0)
        cutoff = 0.02 + 0.14 * (u ** 1.6)
        lp1 += cutoff * (white - lp1)
        lp2 += cutoff * (lp1 - lp2)
        freq = 180.0 + 140.0 * (u ** 1.5)
        tone = 0.32 * math.sin(2 * math.pi * freq * t)
        out[i] = (lp2 * 0.72 + tone) * env
    return out


def generate_all(out_dir: Path) -> list[Path]:
    files = [
        (out_dir / "paper_whoosh.wav", _make_paper_whoosh()),
        (out_dir / "cutout_slap.wav", _make_cutout_slap()),
        (out_dir / "stat_chime.wav", _make_stat_chime()),
        (out_dir / "hook_thud.wav", _make_hook_thud()),
        (out_dir / "tension_riser.wav", _make_tension_riser()),
    ]
    paths = []
    for p, samples in files:
        _write_stereo_wav(p, samples)
        paths.append(p)
    return paths


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    dst = root / "remotion" / "2morobrief-render" / "public" / "sfx"
    created = generate_all(dst)
    for p in created:
        print(f"Generated {p} ({p.stat().st_size} bytes)")
