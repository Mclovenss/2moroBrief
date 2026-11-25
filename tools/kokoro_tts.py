"""Offline production narration: official Kokoro v1.0, af_heart, CPU only."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import random
import socket
import sys
import tempfile
import time
import wave

VERSION = "kokoro-heart-v1"
ENGINE = "kokoro"
VOICE = "af_heart"
MODEL = "kokoro-v1_0"
REPO = "hexgrad/Kokoro-82M"
REVISION = "f3ff3571791e39611d31c381e3a41a3af07b4987"
SAMPLE_RATE = 24000
ASSETS = {
    "config.json": "5abb01e2403b072bf03d04fde160443e209d7a0dad49a423be15196b9b43c17f",
    "kokoro-v1_0.pth": "496dba118d1a58f5f3db2efc88dbdc216e0483fc89fe6e47ee1f2c53f18ad1e4",
    "voices/af_heart.pt": "0ab5709b8ffab19bfd849cd11d98f75b60af7733253ad0d67b12382a102cb4ff",
}
DEPENDENCIES = ("kokoro", "torch", "transformers", "misaki", "numpy", "soundfile", "spacy", "en_core_web_sm", "espeakng-loader")
SETUP_MESSAGE = "See PRODUCTION.md, Local Kokoro Heart setup. Restore/install the pinned local runtime and model assets; narration has no cloud fallback."


def assets_identity(model_dir):
    """Bind cached speech to verified local model and voice bytes."""
    model_dir = Path(model_dir)
    records = {}
    for name, expected in ASSETS.items():
        path = model_dir / name
        if not path.is_file():
            raise FileNotFoundError(f"Missing local Kokoro asset: {path}. {SETUP_MESSAGE}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != expected:
            raise ValueError(f"Local Kokoro checksum mismatch: {path}. {SETUP_MESSAGE}")
        records[name] = {"sha256": digest, "bytes": path.stat().st_size}
    return {"version": VERSION, "engine": ENGINE, "voice": VOICE, "model": MODEL,
            "repository": REPO, "revision": REVISION, "assets": records}


def doctor(model_dir):
    result = assets_identity(model_dir)
    versions = {}
    for name in DEPENDENCIES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError as exc:
            raise RuntimeError(f"Missing Kokoro dependency: {name}. {SETUP_MESSAGE}") from exc
    if versions["kokoro"] != "0.9.4" or versions["torch"] != "2.6.0+cpu":
        raise RuntimeError(f"Unexpected Kokoro/Torch runtime versions. {SETUP_MESSAGE}")
    return {**result, "versions": versions, "device": "cpu", "voice_label": "Heart", "ok": True}


def block_network():
    """Offline defaults plus a process-only guard; never modify host networking."""
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_IMPLICIT_TOKEN="1", HF_HUB_DISABLE_TELEMETRY="1")
    attempts = []
    def denied(*args, **kwargs):
        attempts.append(True)
        raise RuntimeError("Kokoro production narration is offline; network access is disabled")
    socket.socket.connect = denied
    socket.socket.connect_ex = denied
    socket.create_connection = denied
    return attempts


def generate(plan, model_dir, output, metrics_path, seed=73021, threads=8):
    identity = doctor(model_dir)
    settings = plan.get("settings", {})
    if settings.get("engine") != ENGINE or settings.get("voice") != VOICE or settings.get("model") != MODEL:
        raise ValueError("Production narration requires Kokoro v1.0 voice af_heart")
    chunks = plan.get("chunks")
    if not isinstance(chunks, list) or not chunks:
        raise ValueError("Kokoro narration plan needs at least one sentence")
    attempts = block_network()
    try:
        import numpy as np
        import torch
        from kokoro import KModel, KPipeline
    except ImportError as exc:
        raise RuntimeError(f"Kokoro runtime could not import a dependency. {SETUP_MESSAGE}") from exc
    torch.set_num_threads(threads)
    torch.set_num_interop_threads(1)
    # Avoid the observed slow Windows CPU LSTM/convolution initialization.
    torch.backends.mkldnn.enabled = False
    model_dir = Path(model_dir)
    started = time.perf_counter()
    model = KModel(repo_id=REPO, config=str(model_dir / "config.json"),
                   model=str(model_dir / "kokoro-v1_0.pth")).to("cpu").eval()
    pipeline = KPipeline(lang_code="a", repo_id=REPO, model=model, device="cpu", trf=False)
    voice = torch.load(model_dir / "voices" / "af_heart.pt", map_location="cpu", weights_only=True)
    load_seconds = time.perf_counter() - started
    parts, rows = [], []
    for index, chunk in enumerate(chunks, 1):
        text = chunk.get("spoken_text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Kokoro sentence {index} has no spoken text")
        random.seed(seed + index)
        torch.manual_seed(seed + index)
        np.random.seed(seed + index)
        began = time.perf_counter()
        pieces, covered = [], []
        with torch.inference_mode():
            # Kokoro bounds long sentences internally to its 510-phoneme limit.
            for graphemes, phonemes, audio in pipeline(text, voice=voice, speed=1.0, split_pattern=None):
                piece = audio.detach().cpu().numpy().astype(np.float32)
                if not len(piece) or not np.isfinite(piece).all():
                    raise ValueError(f"Invalid Kokoro audio in sentence {index}")
                pieces.append(piece)
                covered.append(graphemes)
        seconds = time.perf_counter() - began
        if " ".join(" ".join(covered).split()) != " ".join(text.split()):
            raise ValueError(f"Kokoro sentence {index} text coverage does not match the script")
        values = np.concatenate(pieces)
        peak = float(np.max(np.abs(values)))
        if peak <= 0 or peak >= 1:
            raise ValueError(f"Kokoro sentence {index} is silent or clips PCM16")
        parts.append((values * 32768).astype("<i2").tobytes())
        duration = len(values) / SAMPLE_RATE
        rows.append({"index": index, "text": text, "characters": len(text),
                     "audio_seconds": duration, "generation_seconds": seconds,
                     "real_time_factor": seconds / duration, "peak": peak,
                     "internal_chunks": len(pieces)})
    if attempts:
        raise RuntimeError("A Kokoro dependency attempted network access; no narration was accepted")
    output, metrics_path = Path(output), Path(metrics_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".wav", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with wave.open(str(temporary), "wb") as wav:
            wav.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
            wav.writeframes(b"".join(parts))
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    with wave.open(str(output), "rb") as wav:
        frames = wav.getnframes()
    duration = frames / SAMPLE_RATE
    inference_seconds = sum(row["generation_seconds"] for row in rows)
    measured = {"sample_rate_hz": SAMPLE_RATE, "channels": 1, "sample_width_bytes": 2,
                "frames": frames, "duration_seconds": duration, "bytes": output.stat().st_size,
                "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}
    metrics = {**identity, "voice_label": "Heart", "device": "cpu", "cpu_threads": threads,
               "seed_base": seed, "speed": 1.0, "mkldnn_enabled": False, "pause_ms": 0,
               "continuous": False, "model_load_seconds": load_seconds,
               "total_inference_seconds": inference_seconds,
               "overall_real_time_factor": inference_seconds / duration,
               "offline": True, "network_attempts": len(attempts), "chunks": rows, "output": measured}
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Local Kokoro Heart production narration; no cloud fallback")
    parser.add_argument("--model-dir", type=Path, default=Path(__file__).resolve().parents[1] / "tools" / "kokoro" / "models")
    parser.add_argument("--doctor", action="store_true")
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--metrics", type=Path)
    parser.add_argument("--voice", choices=[VOICE], default=VOICE)
    args = parser.parse_args()
    try:
        if args.doctor:
            result = doctor(args.model_dir)
        else:
            if not args.plan or not args.output or not args.metrics:
                parser.error("generation needs --plan, --output and --metrics")
            plan = json.loads(args.plan.read_text(encoding="utf-8"))
            result = generate(plan, args.model_dir, args.output, args.metrics)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"ok": False, "engine": ENGINE, "voice": VOICE, "message": str(exc)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
