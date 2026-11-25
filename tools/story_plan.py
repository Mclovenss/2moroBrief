"""Offline editorial planning before images, narration or rendering cost time.

Advice never certifies source truth or changes a brief. Production gates still run.
"""
import hashlib
import json
from pathlib import Path


def build_story_plan(brief, measured_shots=None):
    from pipeline import (NARRATION_WORDS_PER_SECOND, NUMBER_WORDS, StageError,
                          check_capture_urls, check_evidence_targets, check_shot_relevance,
                          check_source_recency, pacing_warnings, split_sentences,
                          validate_script_punctuation)

    if not isinstance(brief, dict):
        raise ValueError("brief must be an object")
    for key in ("shots", "captures", "sources", "cutouts"):
        if key in brief and (not isinstance(brief[key], list) or
                             any(not isinstance(item, dict) for item in brief[key])):
            raise ValueError(f"{key} must be a list of objects")
    script = brief.get("script", "")
    if not isinstance(script, str):
        raise ValueError("script must be text")
    sentences = split_sentences(script)
    shots = measured_shots if measured_shots is not None else brief.get("shots", [])
    captures = {c.get("id"): c for c in brief.get("captures", [])}
    sources = brief.get("sources", [])
    issues = []
    warnings = pacing_warnings(script, video_format=brief.get("format", "short"))
    from tools.narration import prepare_narration, narration_warnings
    voice_plan = None
    if script.strip():
        try:
            voice_plan = prepare_narration(script, brief.get("narration"))
            warnings.extend(narration_warnings(voice_plan))
        except ValueError as exc:
            issues.append(str(exc))
    forbidden = validate_script_punctuation(script)
    if forbidden:
        issues.append(f"Narration needs spoken words and safe punctuation: {forbidden}")
    if brief.get("shotTiming") != "sentences":
        warnings.append("Use shotTiming: sentences for new stories. Sentence mapping below is provisional in duration mode.")
    content_shots = [s for s in shots if s.get("type") != "outro"]
    if len(content_shots) != len(sentences):
        issues.append(f"Plan one shot per sentence: {len(sentences)} sentences, {len(content_shots)} shots.")
    if not sources:
        issues.append("Add primary sources with claim, URL, publisher, date and exact excerpt.")
    else:
        for i, source in enumerate(sources, 1):
            if any(not source.get(k) for k in ("claim", "url", "publisher", "date", "excerpt")):
                issues.append(f"Source {i} is incomplete: claim, URL, publisher, date and excerpt are required.")
        if all(s.get("date") for s in sources):
            try:
                check_source_recency(sources, lane=brief.get("lane", "ai"))
            except StageError as exc:
                issues.append(exc.message)
    for check in (lambda: check_capture_urls(brief.get("captures", [])),
                  lambda: check_evidence_targets(brief.get("captures", []), sources),
                  lambda: check_shot_relevance(brief)):
        try:
            check()
        except (StageError, KeyError) as exc:
            issues.append(str(exc) + (f"\n{exc.detail}" if isinstance(exc, StageError) and exc.detail else ""))
    beats, elapsed, used = [], 0.0, set()
    for i, sentence in enumerate(sentences):
        shot = shots[i] if i < len(shots) else {}
        kind = shot.get("type", "evidence")
        cap = captures.get(shot.get("capture_id"), {})
        duration = (float(shot["duration"]) if measured_shots is not None else
                    (voice_plan["chunks"][i]["estimated_seconds"] +
                     (voice_plan["pause_ms"] / 1000 if i < len(sentences) - 1 else 0)) if voice_plan else
                    len(sentence.split()) / NARRATION_WORDS_PER_SECOND)
        role = "Hook / stakes" if i == 0 else "Takeaway / next development" if i == len(sentences) - 1 else "Evidence / explanation"
        action = "Frame the complete proving passage; keep source text readable at phone size."
        if kind == "stat":
            action = "Show the exact sourced number, unit and what it measures; never animate through invented values."
        elif kind == "quote":
            action = "Keep the exact quote and speaker visible together; give the viewer a full reading hold."
            if not shot.get("quoteAttribution"):
                issues.append(f"Beat {i + 1}: name the quote's speaker or issuing organization.")
            if len(shot.get("quoteText", "").split()) > duration * 3:
                warnings.append(f"Beat {i + 1}: quote needs a longer reading hold or a shorter exact excerpt.")
        elif NUMBER_WORDS.search(sentence):
            warnings.append(f"Beat {i + 1}: consider a sourced stat card for the spoken number.")
        if kind in ("stat", "quote") and not shot.get("source_url"):
            issues.append(f"Beat {i + 1}: add source_url for the {kind} card.")
        if kind != "outro":
            for cid in (shot.get("capture_id"), shot.get("splitBottomCaptureId")):
                if cid:
                    if cid in used:
                        issues.append(f"Beat {i + 1}: capture {cid} is reused; plan distinct evidence.")
                    used.add(cid)
                    if cid not in captures:
                        issues.append(f"Beat {i + 1}: capture {cid} has no capture plan.")
        if not shot:
            issues.append(f"Beat {i + 1}: add a shot and its evidence target.")
        if duration > 7.5:
            warnings.append(f"Beat {i + 1}: {duration:.1f}s hold; shorten the sentence or split the idea with distinct evidence.")
        if len(shot.get("headline", "")) > 90 or shot.get("headline", "").count("\n") > 2:
            warnings.append(f"Beat {i + 1}: shorten the editorial heading to 90 characters and at most three lines.")
        if len(shot.get("statCaption", "")) > 150:
            warnings.append(f"Beat {i + 1}: shorten the stat caption to one clear thought under 150 characters.")
        beats.append({"beat": i + 1, "role": role, "start": round(elapsed, 2),
                      "duration": round(duration, 2), "words": len(sentence.split()),
                      "narration": sentence, "visual": kind, "direction": action,
                      "source_url": shot.get("source_url") or cap.get("url", ""),
                      "target": cap.get("target_text") or cap.get("selector", ""),
                      "cutouts": [c.get("subject", "") for c in brief.get("cutouts", []) if c.get("shot") == i]})
        elapsed += duration
    outro_shot = next((s for s in shots if s.get("type") == "outro"), None)
    if outro_shot is not None:
        outro_dur = float(outro_shot.get("duration", 3.5))
        beats.append({
            "beat": len(sentences) + 1,
            "role": "Call to action / Outro",
            "start": round(elapsed, 2),
            "duration": round(outro_dur, 2),
            "words": 7,
            "narration": "Like, subscribe, and stay ahead of tomorrow.",
            "visual": "outro",
            "direction": "Standardized glassmorphic outro over Earth globe with official channel voice Heart.",
            "source_url": "",
            "target": "Call to action buttons & ringing notification bell",
            "cutouts": []
        })
        elapsed += outro_dur
    kinds = [b["visual"] for b in beats if b["visual"] != "outro"]
    if any(len(set(kinds[i:i + 3])) == 1 for i in range(max(0, len(kinds) - 2))):
        warnings.append("Three consecutive beats use the same layout. Consider a meaningful stat, quote or comparison; never invent one for variety.")
    max_cut = 11 if brief.get("format") == "longform" else 7
    if len(brief.get("cutouts", [])) not in range(3, max_cut):
        issues.append("Plan 3 to 6 relevant cutouts with distinct subjects and exact narration phrases.")
    return {"status": "needs_editorial_review", "timing": "measured" if measured_shots is not None else "estimated",
            "input_sha256": hashlib.sha256(json.dumps(brief, sort_keys=True).encode()).hexdigest(),
            "word_count": len(script.split()), "duration": round(elapsed, 2), "beats": beats,
            "narration_plan": voice_plan,
            "issues": list(dict.fromkeys(issues)), "warnings": list(dict.fromkeys(warnings)),
            "note": "Planning advice only. No live verification, image validation, listening review or approval is implied.",
            "review_steps": [
                "Research: match each spoken claim to a primary-source passage and its real date.",
                "Script: stakes first, evidence and explanation next, then a concrete takeaway; remove filler.",
                "Storyboard: one idea per beat, unique source captures, figures as stats and exact words as quotes.",
                "Assets: test thumbnail generation first; inspect full bleed, safe title crop and first cutout alpha.",
                "Voice and sound: read narration_plan.json and narration_review.json; verify difficult terms against authoritative pronunciation audio, listen to every sentence, and inspect acoustic alignment and measured mix levels. Simplify copy instead of speeding the voice.",
                "Edit: inspect reading holds, captions, highlights and cutout entrances at phone size.",
                "Delivery: review the complete Draft and sourced upload metadata; Final and publishing need explicit authorization.",
            ]}


def write_story_plan(brief, output_dir, measured_shots=None):
    report = build_story_plan(brief, measured_shots)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    from tools.cutout_plan import write_cutout_plan
    write_cutout_plan(brief, output_dir)
    if report["narration_plan"] is not None:
        (output_dir / "narration_plan.json").write_text(json.dumps(report["narration_plan"], indent=2), encoding="utf-8")
    (output_dir / "story_plan.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = ["# 2moroBrief story plan", "", report["note"], "",
             f"{report['word_count']} words | {report['duration']:.1f}s ({report['timing']})", ""]
    for title, items in (("Fix before production", report["issues"]), ("Editorial checks", report["warnings"])):
        lines += [f"## {title}", ""] + [f"- {item}" for item in items] + [""]
    for beat in report["beats"]:
        lines += [f"## {beat['beat']:02d} · {beat['role']} · {beat['start']:.1f}s / {beat['duration']:.1f}s", "",
                  beat["narration"], "", f"Visual: **{beat['visual']}**. {beat['direction']}", "",
                  f"Source: {beat['source_url'] or ('Official channel outro asset (reference/outro_narration.wav)' if beat['visual'] == 'outro' else 'MISSING')}", "", f"Target: {beat['target'] or 'Review sourced card content'}", "",
                  f"Cutouts: {', '.join(beat['cutouts']) or 'None on this beat'}", ""]
    lines += ["## Cutout asset handoff", "", "[Subject-specific prompts and reference requirements](cutout_plan.md).", "",
              "## Production handoff", ""] + [f"- {step}" for step in report["review_steps"]]
    (output_dir / "story_plan.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report
