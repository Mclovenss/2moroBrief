"""Local English CTC alignment against the actual narration, before music mixing.

Uses the existing Chatterbox torch/torchaudio runtime. Wav2Vec2 base 960h
weights are Apache-2.0; downloaded once into the normal Torch cache.
https://huggingface.co/facebook/wav2vec2-base-960h
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

MODEL = "WAV2VEC2_ASR_BASE_960H"


def normalize_word(word):
    text = unicodedata.normalize("NFKD", word.replace("’", "'"))
    text = text.encode("ascii", "ignore").decode().upper()
    text = re.sub("[^A-Z']", "", text).strip("'")
    if not text:
        raise ValueError(f"Cannot align unspoken token {word!r}; spell out numbers")
    return text


def alignment_key(wav, metrics):
    return hashlib.sha256(Path(wav).read_bytes() +
                          json.dumps(metrics, sort_keys=True).encode() +
                          Path(__file__).read_bytes() + MODEL.encode()).hexdigest()


def reviewed_override(run_dir, metrics):
    """Only a reviewed transcript bound to this exact waveform can override CTC."""
    from tools.caption_timing import caption_cues
    path = Path(run_dir) / 'aligned_words.json'
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    digest = hashlib.sha256((Path(run_dir) / 'narration.wav').read_bytes()).hexdigest()
    if not isinstance(data, dict) or data.get('audio_sha256') != digest or not isinstance(data.get('words'), list):
        raise ValueError('aligned_words.json must contain audio_sha256 matching narration.wav and reviewed words. Re-align changed audio; never stamp its hash onto old timings without reviewing them')
    caption_cues(metrics, aligned_words=data['words'])
    return data['words']


def alignment_tokens(chunk):
    """One acoustic span per canonical word, including multi-part respellings.

    Align the actual TTS input (not a made-up spelling pronunciation), keeping
    internal word separators inside that canonical word's measured span.
    """
    originals = chunk["text"].split()
    spoken = chunk.get("spoken_words", originals)
    if not isinstance(spoken, list) or len(spoken) != len(originals):
        raise ValueError("Pronunciation mapping must preserve canonical word count")
    if "spoken_text" in chunk and " ".join(spoken) != chunk["spoken_text"]:
        raise ValueError("Pronunciation mapping does not match synthesized text")
    if any(not isinstance(phrase, str) or not phrase.strip() for phrase in spoken):
        raise ValueError("Empty pronunciation mapping")
    return originals, ["|".join(normalize_word(w) for w in phrase.split()) for phrase in spoken]


def ensure_alignment(run_dir, metrics, python):
    from tools.caption_timing import caption_cues
    run_dir = Path(run_dir)
    wav = run_dir / "narration.wav"
    output = run_dir / "acoustic_words.json"
    report_path = run_dir / "alignment_report.json"
    key = alignment_key(wav, metrics)
    if output.exists() and report_path.exists():
        report = json.loads(report_path.read_text())
        if report.get("cache_key") == key and report.get("words_sha256") == hashlib.sha256(output.read_bytes()).hexdigest():
            words = json.loads(output.read_text())
            caption_cues(metrics, aligned_words=words)
            return words
    result = subprocess.run([str(python), str(Path(__file__).resolve()),
                             "--run-dir", str(run_dir.resolve())],
                            capture_output=True, text=True, timeout=900)
    if result.returncode:
        raise ValueError("Acoustic alignment failed; no estimated highlights will be rendered. " + result.stderr[-1800:])
    words = json.loads(output.read_text())
    caption_cues(metrics, aligned_words=words)
    return words


def align(run_dir):
    import torch
    import torchaudio
    import soundfile as sf

    torch.set_num_threads(6)
    run_dir = Path(run_dir)
    metrics = json.loads((run_dir / "narration_metrics.json").read_text())
    wav = run_dir / "narration.wav"
    samples, sample_rate = sf.read(str(wav), dtype="float32", always_2d=True)
    wave = torch.from_numpy(samples.mean(axis=1)).unsqueeze(0)
    bundle = getattr(torchaudio.pipelines, MODEL)
    wave = torchaudio.functional.resample(wave, sample_rate, bundle.sample_rate)
    model = bundle.get_model().eval()
    labels = bundle.get_labels()
    dictionary = {letter: i for i, letter in enumerate(labels)}
    words, confidences = [], []
    offset = 0.0
    for chunk in metrics["chunks"]:
        duration = float(chunk["audio_seconds"])
        start_sample = round(offset * bundle.sample_rate)
        end_sample = round((offset + duration) * bundle.sample_rate)
        if end_sample > wave.shape[1] + 2:
            raise ValueError("Narration chunk metrics exceed waveform")
        segment = wave[:, start_sample:end_sample]
        originals, normalized = alignment_tokens(chunk)
        transcript = "|".join(normalized)
        targets = torch.tensor([[dictionary[c] for c in transcript]], dtype=torch.int32)
        with torch.inference_mode():
            logits, _ = model(segment)
            emission = torch.log_softmax(logits, dim=-1)
            aligned, scores = torchaudio.functional.forced_align(emission, targets, blank=0)
            spans = torchaudio.functional.merge_tokens(aligned[0], scores[0].exp(), blank=0)
        if [s.token for s in spans] != targets[0].tolist():
            raise ValueError("Acoustic token coverage mismatch")
        seconds_per_frame = segment.shape[1] / bundle.sample_rate / emission.shape[1]
        cursor = 0
        for original, token in zip(originals, normalized):
            letters = spans[cursor:cursor + len(token)]
            score = sum(s.score for s in letters) / len(letters)
            confidences.append(float(score))
            words.append({"text": original,
                          "start": offset + letters[0].start * seconds_per_frame,
                          "end": offset + letters[-1].end * seconds_per_frame})
            cursor += len(token) + 1
        offset += duration + metrics.get("pause_ms", 450) / 1000
    if not confidences or sum(confidences) / len(confidences) < .15:
        raise ValueError("Insufficient acoustic alignment confidence; review narration")
    # Import without requiring the orchestration environment to install torch.
    from caption_timing import caption_cues
    caption_cues(metrics, aligned_words=words)
    payload = json.dumps(words, indent=2).encode()
    (run_dir / "acoustic_words.json").write_bytes(payload)
    report = {"status": "aligned", "model": MODEL, "runtime": str(torch.__version__),
              "cache_key": alignment_key(wav, metrics),
              "audio_sha256": hashlib.sha256(wav.read_bytes()).hexdigest(),
              "words_sha256": hashlib.sha256(payload).hexdigest(),
              "word_count": len(words), "mean_confidence": sum(confidences) / len(confidences),
              # Forced alignment always maps every word, so skipped or garbled
              # TTS shows up as weak scores or implausibly short content words.
              "low_confidence_words": [{"text": w["text"], "start": round(w["start"], 2), "confidence": round(c, 2)}
                                       for w, c in zip(words, confidences)
                                       if c < .5 or (len(w["text"].strip(".,\"'")) >= 4 and w["end"] - w["start"] < .08)],
              "note": "Acoustic model estimates, not human-verified perfect synchronization."}
    (run_dir / "alignment_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    align(parser.parse_args().run_dir)
