"""Speech preparation and measured pacing for local Kokoro Heart narration.

Canonical script stays intact; pronunciation spellings are
TTS-only. Syllable counts are planning heuristics, never pronunciation verdicts.
"""
from __future__ import annotations

import array
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlparse
import wave

VERSION = "sentence-clarity-v1"
PAUSE_MS = 300
WORDS_PER_SECOND = 2.25
SYLLABLES_PER_SECOND = 4.0
MIN_TEMPO = 1.0


def bare_word(token):
    return token.strip('.,\"\'“”‘’').casefold()


def syllables(word):
    """Conservative English vowel-group estimate, for pacing advice only."""
    word = re.sub(r"[^a-z]", "", word.lower())
    groups = len(re.findall(r"[aeiouy]+", word))
    if word.endswith("e") and not word.endswith(("le", "ye")) and groups > 1:
        groups -= 1
    return max(1, groups)


def validate_settings(script, settings=None):
    if settings is None:
        settings = {}
    allowed = {"pace", "pronunciations", "engine", "voice", "model"}
    if not isinstance(settings, dict) or set(settings) - allowed:
        raise ValueError("narration accepts only pace, pronunciations, engine, voice, and model")
    pace = settings.get("pace", "natural")
    if pace not in ("clear", "deliberate", "natural"):
        raise ValueError("narration.pace must be clear, deliberate or natural")
    engine = settings.get("engine", "kokoro")
    if engine != "kokoro":
        raise ValueError("Google/legacy narration engines are retired; narration.engine must be kokoro")
    voice = settings.get("voice", "af_heart")
    model = settings.get("model", "kokoro-v1_0")
    if voice != "af_heart" or model != "kokoro-v1_0":
        raise ValueError("The channel narrator is Kokoro v1.0 Heart; use voice af_heart and model kokoro-v1_0")
    entries = settings.get("pronunciations", [])
    if not isinstance(entries, list):
        raise ValueError("narration.pronunciations must be a list")
    vocabulary = {bare_word(w) for w in script.split()}
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"term", "spoken", "source"}:
            raise ValueError("Each pronunciation needs term, spoken and source")
        term, spoken, source = (entry[k] for k in ("term", "spoken", "source"))
        if not isinstance(term, str) or not re.fullmatch(r"[A-Za-z]+(?:['’][A-Za-z]+)?", term):
            raise ValueError("Pronunciation term must be one word; use one entry per word")
        if term.casefold() in seen or term.casefold() not in vocabulary:
            raise ValueError(f"Duplicate or unused pronunciation term: {term}")
        if not isinstance(spoken, str) or not re.fullmatch(r"[A-Za-z]+(?:['’][A-Za-z]+)?(?: [A-Za-z]+(?:['’][A-Za-z]+)?)*", spoken):
            raise ValueError("Pronunciation spoken form must be words separated by spaces, no punctuation or digits")
        if len(spoken.split()) > 12:
            raise ValueError("Pronunciation spoken form is too long")
        if not isinstance(source, str) or urlparse(source).scheme not in ("http", "https") or not urlparse(source).hostname:
            raise ValueError("Pronunciation source must link to an authoritative pronunciation reference")
        seen.add(term.casefold())
    return {"pace": pace, "pronunciations": entries, "engine": engine, "voice": voice, "model": model}


def prepare_narration(script, settings=None):
    from pipeline import split_sentences, validate_script_punctuation
    if not isinstance(script, str) or not script.strip() or validate_script_punctuation(script):
        raise ValueError("Narration requires a nonempty script with spoken words and safe punctuation")
    settings = validate_settings(script, settings)
    aliases = {e["term"].casefold(): e["spoken"] for e in settings["pronunciations"]}
    sentences = split_sentences(script)
    chunks = []
    for sentence in sentences:
        original = sentence.split()
        spoken_words = []
        for token in original:
            match = re.fullmatch(r"([.,\"'“”‘’]*)(.*?)([.,\"'“”‘’]*)", token)
            lead, core, tail = match.groups()
            spoken_words.append(lead + aliases.get(core.casefold(), core) + tail)
        count = sum(syllables(w) for phrase in spoken_words for w in phrase.split())
        # Names such as Terbium or Parisi can be short. Also flag internal
        # capitals (arXiv) and initialisms without guessing how to say them.
        difficult = list(dict.fromkeys(w.strip('.,\"\'') for i, w in enumerate(original)
                                      if syllables(w) >= 4 or len(bare_word(w)) >= 11
                                      or bare_word(w) in aliases
                                      or (i > 0 and w.strip('.,\"\'')[:1].isupper() and bare_word(w) != 'i')
                                      or any(c.isupper() for c in w.strip('.,\"\'')[1:])))
        dense = bool(difficult) or count / len(original) >= 1.8
        slow = settings["pace"] == "deliberate"
        natural = settings["pace"] == "natural"
        target_wps = 3.0 if natural else (2.05 if slow or dense else WORDS_PER_SECOND)
        target_sps = 5.6 if natural else (3.6 if slow else SYLLABLES_PER_SECOND)
        chunks.append({"text": sentence, "spoken_text": " ".join(spoken_words),
                       "spoken_words": spoken_words, "words": len(original),
                       "estimated_syllables": count, "difficult_terms": difficult,
                       "target_wps": target_wps, "target_sps": target_sps,
                       "base_tempo": 1.0,
                       "estimated_seconds": round(max(len(original) / target_wps, count / target_sps) + .3, 3)})
    return {"version": VERSION, "settings": settings, "pause_ms": 180 if settings["pace"] == "natural" else PAUSE_MS,
            "chunks": chunks,
            "estimated_seconds": sum(c["estimated_seconds"] for c in chunks) + PAUSE_MS / 1000 * (len(chunks) - 1),
            "note": "Syllables and difficult terms are heuristics. Verify names and pronunciations from authoritative audio, then listen to the generated voice. Never change facts or exact quotes for pacing."}


def narration_warnings(plan):
    warnings = []
    for i, chunk in enumerate(plan["chunks"], 1):
        if chunk["difficult_terms"]:
            warnings.append(f"Sentence {i}: pronunciation review candidates: " +
                            ", ".join(chunk["difficult_terms"]) + ". Use a sourced pronunciation override if needed.")
        if chunk["estimated_seconds"] > 8:
            warnings.append(f"Sentence {i} needs about {chunk['estimated_seconds']:.1f}s at a clear pace. Simplify or split the idea; do not accelerate the voice to fit.")
    return warnings


def inspect_wav(path):
    with wave.open(str(path), "rb") as wav:
        rate, channels, width, frames = wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes()
    return {"sample_rate_hz": rate, "channels": channels, "sample_width_bytes": width,
            "frames": frames, "duration_seconds": frames / rate,
            "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(), "bytes": Path(path).stat().st_size}


def speech_span(pcm, rate):
    """10ms RMS windows exclude leading/trailing silence from rate measurements.

    Internal pauses remain in the phrase. This is not a phoneme/word detector.
    """
    values = array.array("h", pcm)
    if sys.byteorder != "little":
        values.byteswap()
    step = max(1, round(rate * .01))
    levels = [math.sqrt(sum(v * v for v in values[i:i + step]) / len(values[i:i + step]))
              for i in range(0, len(values), step)]
    threshold = max(32, max(levels, default=0) * .025)
    active = [i for i, level in enumerate(levels) if level >= threshold]
    if not active:
        raise ValueError("Narration sentence is silent")
    return (min(len(values), (active[-1] + 1) * step) - active[0] * step) / rate


def tempo_for(chunk, span):
    # Channel Invariant: Never increase or decrease narration speed.
    # Everything (shots, captions, visuals) matches the natural narration.
    return 1.0


def finish_narration(run_dir, raw_metrics, plan, ffmpeg):
    """Retime individual PCM chunks, then measure the actual final WAV.

    Keep the provider output for inspection. Apply no speedups and cap slowdown
    to avoid severe time-stretch artifacts; unresolved density is a review flag.
    """
    run_dir = Path(run_dir)
    if len(raw_metrics["chunks"]) != len(plan["chunks"]):
        raise ValueError("TTS returned a different sentence count")
    with wave.open(str(run_dir / "narration_raw.wav"), "rb") as wav:
        rate = wav.getframerate()
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ValueError("Expected mono PCM16 narration audio")
        pcm = wav.readframes(wav.getnframes())
    cursor, parts, rows, flags, elapsed = 0, [], [], [], 0.0
    pause_ms = 0 if raw_metrics.get("continuous") else plan["pause_ms"]
    pause = b"\x00\x00" * round(rate * pause_ms / 1000)
    raw_pause_frames = round(rate * raw_metrics.get("pause_ms", 0) / 1000)
    with tempfile.TemporaryDirectory(dir=run_dir, prefix="speech-") as tmp:
        for index, (raw, chunk) in enumerate(zip(raw_metrics["chunks"], plan["chunks"]), 1):
            if raw["text"] != chunk["spoken_text"]:
                raise ValueError("TTS sentence text does not match the pronunciation plan")
            if index == len(plan["chunks"]) and raw_metrics.get("continuous"):
                frames = (len(pcm) // 2) - cursor
            else:
                frames = round(float(raw["audio_seconds"]) * rate)
            segment = pcm[cursor * 2:(cursor + frames) * 2]
            if len(segment) != frames * 2 or frames <= 0:
                raise ValueError("TTS chunk duration exceeds the raw waveform")
            cursor += frames + (raw_pause_frames if index < len(plan["chunks"]) else 0)
            before_span = speech_span(segment, rate)
            tempo = tempo_for(chunk, before_span)
            if abs(tempo - 1.0) < 1e-6:
                paced = segment
            else:
                source, dest = Path(tmp) / "source.wav", Path(tmp) / "paced.wav"
                with wave.open(str(source), "wb") as wav:
                    wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
                    wav.writeframes(segment)
                result = subprocess.run([str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y",
                                         "-i", str(source), "-af", f"atempo={tempo:.6f}",
                                         "-c:a", "pcm_s16le", str(dest)], capture_output=True, text=True, timeout=60)
                if result.returncode:
                    raise ValueError("Narration pacing failed: " + result.stderr[-1200:])
                with wave.open(str(dest), "rb") as wav:
                    paced = wav.readframes(wav.getnframes())
            duration = len(paced) / 2 / rate
            after_span = speech_span(paced, rate)
            wps, sps = chunk["words"] / after_span, chunk["estimated_syllables"] / after_span
            reasons = []
            if wps > chunk["target_wps"] * 1.1 or sps > chunk["target_sps"] * 1.1:
                reasons.append("Dense sentence; simplify or split if pacing feels rushed, but never alter narration speed.")
            if chunk["difficult_terms"]:
                reasons.append("Listen to difficult terms: " + ", ".join(chunk["difficult_terms"]) + ".")
            if chunk["spoken_text"] != chunk["text"]:
                reasons.append("Listen to each sourced pronunciation override; respelling does not guarantee correct synthesis.")
            for reason in reasons:
                flags.append({"sentence": index, "at_seconds": round(elapsed, 3), "action": reason})
            rows.append({**raw, **chunk, "index": index, "audio_seconds": duration,
                         "characters": len(chunk["text"]), "spoken_characters": len(chunk["spoken_text"]),
                         "real_time_factor": raw.get("generation_seconds", 0) / duration,
                         "raw_audio_seconds": raw["audio_seconds"], "tempo": round(tempo, 6),
                         "speech_span_seconds": round(after_span, 3), "words_per_minute": round(wps * 60, 1),
                         "estimated_syllables_per_second": round(sps, 2), "start_seconds": elapsed})
            parts.append(paced)
            elapsed += duration
            if index < len(plan["chunks"]):
                parts.append(pause)
                elapsed += len(pause) / 2 / rate
    if abs(cursor * 2 - len(pcm)) > 4:
        raise ValueError("Raw narration metrics leave unaccounted audio")
    target = run_dir / "narration.wav"
    temporary = run_dir / "narration_pending.wav"
    with wave.open(str(temporary), "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(parts))
    temporary.replace(target)
    metrics = {**raw_metrics, "narration_version": VERSION, "pause_ms": pause_ms,
               "chunks": rows, "output": inspect_wav(target), "pronunciations": plan["settings"]["pronunciations"]}
    metrics["overall_real_time_factor"] = metrics.get("total_inference_seconds", 0) / metrics["output"]["duration_seconds"]
    report = {"status": "needs_listening_review", "version": VERSION, "duration": metrics["output"]["duration_seconds"],
              "settings": plan["settings"], "sentences": rows, "warnings": flags,
              "note": "Native Heart speed, no tempo changes. Rate excludes edge silence. Syllables are approximate. This does not certify pronunciation, completeness or naturalness."}
    (run_dir / "narration_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (run_dir / "narration_review.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return metrics
