"""Mandatory editorial cutouts; deterministic validation and local asset staging."""
import hashlib
import json
import math
import re
from pathlib import Path

from tools.cutout_assets import STYLE, validate_asset_file, stage_art, write_cutout_review


def tokens(text):
    return re.findall(r"[\w]+", text.casefold())


def phrase_matches(words, phrase):
    return [i for i in range(len(words) - len(phrase) + 1) if words[i:i + len(phrase)] == phrase]


def assign_placements(brief, plans):
    """Only foreground-free slots; portrait keeps effect above y=480, widescreen uses the right broadcast rail."""
    longform = brief.get('format') == 'longform'
    previous = None
    placed = []
    for plan in sorted(plans, key=lambda p: (p['shot'], p.get('start', 0))):
        multiple = sum(p['shot'] == plan['shot'] for p in plans) > 1
        if longform:
            width = 368 if multiple else 420
            slots = [('left', 68), ('right', 1920 - 68 - width)] if multiple else [('right', 1424), ('right-alt', 1408)]
            top_y = 148
        else:
            width = 368 if multiple else 448
            slots = [('left', 56), ('center', (56 + 916 - width) // 2), ('right', 916 - width)]
            top_y = 72
        choices = [slot for slot in slots if slot[0] != previous]
        if multiple:
            # Two full-size lanes; center would overlap both. Check render frames,
            # including entrance/exit, so adjacent timed appearances can reuse a lane.
            start = round(plan['start'] * 30)
            finish = start + round(plan['duration'] * 30)
            active = [p for p in placed if p['shot'] == plan['shot']
                      and round(p['start'] * 30) < finish
                      and start < round(p['start'] * 30) + round(p['duration'] * 30)]
            choices = [slot for slot in slots if slot[0] != 'center'
                       and all(p['placement']['slot'] != slot[0] for p in active)]
            if not choices:
                raise ValueError('At most two cutouts may overlap in a scene; shorten holds or use later narration phrases')
            alternatives = [slot for slot in choices if slot[0] != previous]
            choices = alternatives or choices
        seed = json.dumps([brief.get('slug', ''), brief['script'], plan['sha256'],
                           plan['narrationPhrase'], plan['shot']], ensure_ascii=True)
        index = int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16) % len(choices)
        name, x = choices[index]
        plan['placement'] = {'slot': name, 'x': x, 'y': top_y, 'width': width, 'height': 400}
        previous = name
        placed.append(plan)
    return plans


def resolve_timing(brief, plans, fps=30, transition_frames=12):
    """Anchor cutouts to the same word timeline as the narrator's captions."""
    words = []
    modes = set()
    for cue in brief.get('captions', []):
        modes.add(cue.get('timing', 'estimated'))
        for word in cue['words']:
            for token in tokens(word['text']):
                words.append({**word, 'token': token})
    timeline = [w['token'] for w in words]
    for plan in plans:
        phrase = tokens(plan['narrationPhrase'])
        matches = phrase_matches(timeline, phrase)
        if len(matches) != 1:
            raise ValueError('Cutout narrationPhrase must match exactly one timed narration phrase')
        first = matches[0]
        onset, end = words[first]['startFrame'], words[first + len(phrase) - 1]['endFrame']
        shot = brief['shots'][plan['shot']]
        offset = sum(s['frames'] - transition_frames for s in brief['shots'][:plan['shot']])
        boundary = shot['frames'] - transition_frames if plan['shot'] < len(brief['shots']) - 1 else shot['frames']
        label = f"Cutout {plan['file']} (shot {plan['shot']}, phrase {plan['narrationPhrase']!r})"
        if onset < offset or end > offset + boundary:
            raise ValueError(f'{label} is spoken at {onset / fps:.2f}s, outside its assigned shot '
                             f'({offset / fps:.2f}s to {(offset + boundary) / fps:.2f}s)')
        start = max(.4, (onset - offset) / fps - .12)
        available = (boundary / fps) - .4 - start
        # Keep the full-opacity hold through the last word, including the fade
        # budget. A total appearance ending on that word starts fading too soon.
        required_frames = end - offset - round(start * fps) + 8
        duration = min(max(round(plan['duration'] * fps), required_frames),
                       boundary - round(.4 * fps) - round(start * fps), 6 * fps) / fps
        if duration < 2 or round(start * fps) + round(duration * fps) - 8 < end - offset:
            # Latest shot-local onset leaving a 2s hold plus 0.4s end clearance.
            latest = boundary / fps - .4 - 2 + .12
            fits = ' '.join(w['text'] for w in words
                            if offset <= w['startFrame'] <= offset + latest * fps)
            why = (f'only {available:.2f}s remain before the shot end clearance (2s needed)' if available < 2
                   else 'the phrase and exit cannot fit within the shot clearance and six-second limit; '
                        'choose an earlier or shorter phrase, or lengthen the shot')
            raise ValueError(f'{label} starts {(onset - offset) / fps:.2f}s into a {boundary / fps:.2f}s shot; '
                             f'{why}. A phrase must start by {latest:.2f}s. Words that fit: {fits!r}')
        plan.update(start=start, duration=duration, narrationStartFrame=onset,
                    narrationEndFrame=end, timing='aligned' if modes == {'aligned'} else 'estimated',
                    steadyHoldSeconds=round(duration - .4 - 8 / fps, 3))
        delay = (offset + round(start * fps) - onset) / fps
        if delay > .1 and 'quality' in plan:
            plan['quality']['warnings'].append(
                f'Shot clearance delays the entrance {delay:.2f}s after the phrase begins. '
                'Choose a later naming phrase if the subject should appear on its first word.')
    return plans


def validate_cutouts(brief, run_dir):
    plans = brief.get('cutouts')
    max_cutouts = 10 if brief.get('format') == 'longform' else 6
    if not isinstance(plans, list) or not 3 <= len(plans) <= max_cutouts:
        raise ValueError(f'Every production requires 3-{max_cutouts} cutouts in brief.cutouts')
    root = (Path(run_dir) / 'cutouts').resolve()
    result, used_hashes = [], set()
    for plan in plans:
        if not isinstance(plan, dict):
            raise ValueError('Each cutout must be an object')
        filename = plan.get('file', '')
        if not isinstance(filename, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*\.png', filename):
            raise ValueError('cutout.file must be a safe PNG basename inside run/cutouts')
        path = (root / filename).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f'Missing local cutout asset: {filename}')
        for key in ('subject', 'purpose', 'provenance', 'narrationPhrase'):
            if not isinstance(plan.get(key), str) or not plan[key].strip():
                raise ValueError(f'cutout.{key} is required')
        phrase = tokens(plan['narrationPhrase'])
        if not phrase or len(phrase_matches(tokens(brief['script']), phrase)) != 1:
            raise ValueError('narrationPhrase must occur exactly once in the script')
        if len(plan['subject']) > 40:
            raise ValueError('cutout.subject must be at most 40 characters for mobile layout')
        index = plan.get('shot')
        if type(index) is not int or not 0 <= index < len(brief['shots']):
            raise ValueError('cutout.shot must be a valid zero-based shot index')
        shot = brief['shots'][index]
        if shot.get('type') not in ('stat', 'evidence'):
            raise ValueError('Place cutouts on stat or evidence shots with reserved layout space')
        duration = plan.get('duration')
        if type(duration) not in (int, float) or not math.isfinite(duration) or not 2 <= duration <= 6:
            raise ValueError('cutout duration must be 2–6 finite seconds')
        if shot['duration'] < 2.8:
            raise ValueError('Cutout shot needs space for 2 seconds plus transition margins')
        if brief.get('shotTiming') == 'sentences':
            # Pre-narration check: in sentence mode shot N is sentence N, and a phrase
            # must start about 2.7s (roughly 7 words) before its sentence ends.
            from pipeline import split_sentences
            sentences = split_sentences(brief['script'])
            owner = [i for i, s in enumerate(sentences) if phrase_matches(tokens(s), phrase)]
            if owner and owner[0] != index:
                raise ValueError(f"Cutout {filename}: {plan['narrationPhrase']!r} is in sentence {owner[0]}, "
                                 f'but shot {index} is sentence {index} (shotTiming sentences)')
            if owner:
                words = tokens(sentences[index])
                remaining = len(words) - phrase_matches(words, phrase)[0]
                if remaining < 8:
                    print(f"  [WARN] Cutout {filename}: {plan['narrationPhrase']!r} starts {remaining} words "
                          f'before its sentence ends; timing usually fails under 8. Choose an earlier phrase.')
        quality = validate_asset_file(path)
        bounds = quality['alpha_bbox']
        for warning in quality['warnings']:
            print(f'  [WARN] Cutout {filename}: {warning}')
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in used_hashes:
            raise ValueError('Use distinct cutout assets, not repeated copies')
        used_hashes.add(digest)
        result.append({**plan, 'sha256': digest, 'alpha_bbox': bounds, 'quality': quality,
                       'src': f'cutouts/{digest}-fit.png'})
    return result


def stage_cutouts(brief, run_dir, public_dir):
    plans = validate_cutouts(brief, run_dir)  # Recheck measured narration timing.
    plans = resolve_timing(brief, plans)
    plans = assign_placements(brief, plans)
    for shot in brief['shots']:
        shot.pop('cutout', None)
        shot.pop('cutouts', None)
    staged = []
    for plan in plans:
        staged.append(stage_art(plan, run_dir, public_dir))
        brief['shots'][plan['shot']].setdefault('cutouts', []).append(plan)
    write_cutout_review(run_dir, plans, staged)
    (Path(run_dir) / 'cutout_manifest.json').write_text(
        json.dumps({'status': 'validated', 'style': STYLE, 'cutouts': plans,
                    'review': 'Inspect active cutout previews for relevance, edges and readability'}, indent=2),
        encoding='utf-8')
    return plans
