"""Continuous speech alignment and sentence boundary derivation using Wav2Vec2 CTC.

Aligns a single continuous audio recording against the multi-sentence script,
finding the exact midpoints in the natural breath pauses between sentences.
"""
from __future__ import annotations

import argparse
import io
import json
import math
from pathlib import Path
import sys

# Ensure tools directory is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.acoustic_alignment import normalize_word


def split_continuous_audio(wav_path: Path, chunks: list[dict]) -> dict:
    import soundfile as sf
    import torch
    import torchaudio

    torch.set_num_threads(6)
    wav_path = Path(wav_path)
    samples, sr = sf.read(str(wav_path), dtype="float32", always_2d=True)
    total_dur = len(samples) / sr
    wave = torch.from_numpy(samples.mean(axis=1)).unsqueeze(0)

    bundle = getattr(torchaudio.pipelines, "WAV2VEC2_ASR_BASE_960H")
    wave = torchaudio.functional.resample(wave, sr, bundle.sample_rate)
    model = bundle.get_model().eval()
    labels = bundle.get_labels()
    dictionary = {letter: i for i, letter in enumerate(labels)}

    all_words = []
    norm = []
    for chunk in chunks:
        words = (chunk.get("spoken_text") or chunk.get("text")).split()
        for w in words:
            all_words.append(w)
            norm.append(normalize_word(w))

    transcript = "|".join(norm)
    targets = torch.tensor([[dictionary[c] for c in transcript]], dtype=torch.int32)

    with torch.inference_mode():
        logits, _ = model(wave)
        emission = torch.log_softmax(logits, dim=-1)
        aligned, scores = torchaudio.functional.forced_align(emission, targets, blank=0)
        spans = torchaudio.functional.merge_tokens(aligned[0], scores[0].exp(), blank=0)

    seconds_per_frame = wave.shape[1] / bundle.sample_rate / emission.shape[1]
    cursor = 0
    word_cues = []
    confidences = []
    for orig, n in zip(all_words, norm):
        letters = spans[cursor:cursor + len(n)]
        score = sum(s.score for s in letters) / len(letters)
        confidences.append(float(score))
        word_cues.append({
            "text": orig,
            "start": round(letters[0].start * seconds_per_frame, 4),
            "end": round(letters[-1].end * seconds_per_frame, 4)
        })
        cursor += len(n) + 1

    # Derive split midpoints between sentences
    idx = 0
    midpoints = []
    for si, chunk in enumerate(chunks):
        words = (chunk.get("spoken_text") or chunk.get("text")).split()
        count = len(words)
        s_words = word_cues[idx:idx + count]
        idx += count
        if si < len(chunks) - 1:
            next_first_word = word_cues[idx]
            mid = round((s_words[-1]["end"] + next_first_word["start"]) / 2, 4)
            midpoints.append(mid)

    splits = [0.0] + midpoints + [total_dur]
    durations = [round(splits[i+1] - splits[i], 4) for i in range(len(chunks))]
    # Minor adjustment so sum(durations) == total_dur exactly
    durations[-1] = round(total_dur - sum(durations[:-1]), 4)

    return {
        "durations": durations,
        "splits": splits,
        "total_duration": total_dur,
        "mean_confidence": sum(confidences) / len(confidences) if confidences else 0.0,
        "words": word_cues,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wav", required=True, type=Path)
    parser.add_argument("--chunks", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    chunks_data = json.loads(args.chunks.read_text(encoding="utf-8"))
    if isinstance(chunks_data, dict) and "chunks" in chunks_data:
        chunks = chunks_data["chunks"]
    elif isinstance(chunks_data, list):
        chunks = chunks_data
    else:
        raise ValueError("Invalid chunks data format")

    result = split_continuous_audio(args.wav, chunks)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Split complete: {len(result['durations'])} chunks, mean confidence: {result['mean_confidence']:.3f}")


if __name__ == "__main__":
    main()
