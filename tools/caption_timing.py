"""Deterministic short caption pages, with honest estimated/aligned provenance."""
import math


def caption_cues(metrics, fps=30, aligned_words=None):
    if not isinstance(fps, (int, float)) or not math.isfinite(fps) or fps <= 0:
        raise ValueError("fps must be positive and finite")
    words = []
    timing = "aligned" if aligned_words is not None else "estimated"
    if aligned_words is not None:
        previous = 0.0
        for word in aligned_words:
            start, end = float(word["start"]), float(word["end"])
            if not (math.isfinite(start) and math.isfinite(end) and start >= previous and end > start):
                raise ValueError("Aligned words require ordered, non-overlapping start/end seconds")
            if not str(word["text"]).strip():
                raise ValueError("Aligned word text cannot be empty")
            words.append({"text": word["text"].strip(), "startFrame": round(start * fps), "endFrame": max(round(start * fps) + 1, round(end * fps))})
            previous = end
        expected = " ".join(c["text"] for c in metrics.get("chunks", [])).split()
        actual = " ".join(w["text"] for w in aligned_words).split()
        if actual != expected:
            raise ValueError("Aligned transcript must match narration chunk text exactly")
        duration = metrics.get("output", {}).get("duration_seconds")
        if duration is not None and previous > float(duration) + 1 / fps:
            raise ValueError("Aligned words exceed narration duration")
    else:
        offset = 0.0
        chunks = metrics.get("chunks", [])
        for index, chunk in enumerate(chunks):
            tokens = chunk["text"].split()
            duration = float(chunk["audio_seconds"])
            if not math.isfinite(duration) or duration <= 0:
                raise ValueError("Chunk duration must be positive and finite")
            weights = [max(2, len(t)) for t in tokens]
            total = sum(weights) or 1
            elapsed = 0.0
            for token, weight in zip(tokens, weights):
                start = round((offset + elapsed) * fps)
                elapsed += duration * weight / total
                words.append({"text": token, "startFrame": start, "endFrame": max(start + 1, round((offset + elapsed) * fps))})
            offset += duration + (metrics.get("pause_ms", 450) / 1000 if index < len(chunks) - 1 else 0)
    # Multiple sub-frame words cannot each occupy a distinct video frame.
    # Keep the final word at that boundary rather than show overlapping cues.
    quantized = []
    for word in words:
        if quantized and word["startFrame"] < quantized[-1]["endFrame"]:
            if word["startFrame"] == quantized[-1]["startFrame"]:
                quantized[-1]["text"] += " " + word["text"]
                quantized[-1]["endFrame"] = max(quantized[-1]["endFrame"], word["endFrame"])
                continue
            quantized[-1]["endFrame"] = word["startFrame"]
        quantized.append(word)
    # Bridge sub-quarter-second gaps so short function words don't flash for
    # one or two frames. Start frames (the acoustic onsets) are unchanged.
    for word, following in zip(quantized, quantized[1:]):
        if 0 < following["startFrame"] - word["endFrame"] <= fps * .25:
            word["endFrame"] = following["startFrame"]
    words = quantized
    pages, group = [], []
    def flush():
        if group:
            pages.append({"text": " ".join(w["text"] for w in group), "startFrame": group[0]["startFrame"], "endFrame": group[-1]["endFrame"], "words": list(group), "timing": timing})
            group.clear()
    for word in words:
        if group and (len(group) >= 4 or sum(len(w["text"]) + 1 for w in group) + len(word["text"]) > 28 or word["startFrame"] - group[-1]["endFrame"] > fps * .25):
            flush()
        group.append(word)
        if word["text"].endswith((".", "?", "!", ";")):
            flush()
    flush()
    return pages
