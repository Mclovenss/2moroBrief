"""Compact, deterministic review artifacts shared by all model operators."""
import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw
from tools.review_page import local_preview, review_beats, write_review_page


def validate_camera(shot):
    plan = shot.get('camera', {})
    if not isinstance(plan, dict):
        raise ValueError('camera must be an object')
    if plan.get('move', 'push-in') not in {'push-in', 'pull-out', 'pan-left', 'pan-right', 'drift-up', 'static'}:
        raise ValueError('Unknown camera.move')
    for key in ('start', 'end', 'amount'):
        if key in plan and (not isinstance(plan[key], (int, float)) or not math.isfinite(plan[key]) or plan[key] < 0):
            raise ValueError(f'camera.{key} must be finite and nonnegative')
    if plan.get('amount', .06) > .08:
        raise ValueError('camera.amount cannot exceed 0.08')
    if plan.get('start', 0) >= shot['duration'] or plan.get('end', shot['duration']) > shot['duration']:
        raise ValueError('Camera cue must be within shot duration')
    if 'end' in plan and plan['end'] <= plan.get('start', 0):
        raise ValueError('camera.end must follow camera.start')


def image_hash(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def review_priorities(run_dir, shots):
    """Measured flags with timestamps, never an automatic editorial pass."""
    priorities = []
    beats = review_beats(run_dir, shots)
    for i, (shot, beat) in enumerate(zip(shots, beats)):
        start = beat['start']
        if shot['duration'] > 7.5:
            priorities.append({'area': 'pacing', 'shot': i + 1, 'at_seconds': round(start, 2),
                               'action': f"Review {shot['duration']:.1f}s hold; shorten copy or split the idea with distinct evidence."})
        if shot.get('type') == 'quote' and len(shot.get('quoteText', '').split()) > shot['duration'] * 3:
            priorities.append({'area': 'reading', 'shot': i + 1, 'at_seconds': round(start, 2),
                               'action': 'Quote exceeds three words per second; check the full reading hold.'})
        if shot.get('type', 'full_bleed') in {'evidence', 'full_bleed', 'split'}:
            words = len(beat['target'].split())
            reading_time = max(.1, shot['duration'] - min(1.2, shot['duration'] * .32))
            if words > reading_time * 3:
                priorities.append({'area': 'reading', 'shot': i + 1, 'at_seconds': start,
                                   'action': f'{words} target words with about {reading_time:.1f}s after the marker finishes. Review readability; choose a shorter proving passage if needed.'})
    narration = Path(run_dir) / 'narration_review.json'
    if narration.is_file():
        for flag in json.loads(narration.read_text(encoding='utf-8')).get('warnings', []):
            at = flag['at_seconds']
            matching = [b for b in beats if b['start'] <= at < b['end']]
            priorities.append({'area': 'speech', 'at_seconds': at,
                               **({'shot': matching[-1]['shot']} if matching else {}),
                               'action': flag['action']})
    alignment = Path(run_dir) / 'alignment_report.json'
    if alignment.is_file():
        for word in json.loads(alignment.read_text(encoding='utf-8')).get('low_confidence_words', []):
            at = word.get('start')
            matching = [b for b in beats if at is not None and b['start'] <= at < b['end']]
            priorities.append({'area': 'speech', 'at_seconds': at,
                               **({'shot': matching[-1]['shot']} if matching else {}),
                               'action': f"Listen for {word.get('text')!r} and inspect its caption highlight."})
    audio = Path(run_dir) / 'audio_master_report.json'
    cutout_quality = Path(run_dir) / 'cutout_quality.json'
    if cutout_quality.is_file():
        for row in json.loads(cutout_quality.read_text(encoding='utf-8')).get('cutouts', []):
            for warning in row.get('warnings', []):
                priorities.append({'area': 'cutout', 'shot': row['shot'],
                                   'at_seconds': row['at_seconds'],
                                   'action': f"{row['subject']}: {warning}"})
    readability = Path(run_dir) / 'capture_readability.json'
    if readability.is_file():
        rows = json.loads(readability.read_text(encoding='utf-8')).get('shots', [])
        for row in rows:
            beat = next((b for b in beats if b['shot'] == row['shot']), None)
            for warning in row.get('warnings', []):
                if 'line box' in warning.lower():
                    priorities.append({'area': 'readability', 'shot': row['shot'],
                                       'at_seconds': beat['start'] if beat else None, 'action': warning})
    if audio.is_file():
        measured = json.loads(audio.read_text(encoding='utf-8')).get('measured_output') or {}
        for field, low, high, unit in (('input_i', -18, -14, 'LUFS'), ('input_tp', -99, -1, 'dBTP')):
            try:
                value = float(measured[field])
            except (KeyError, TypeError, ValueError):
                priorities.append({'area': 'audio', 'action': f'Measured {field} unavailable; inspect the audio report and listen.'})
                continue
            if not math.isfinite(value) or not low <= value <= high:
                priorities.append({'area': 'audio', 'action': f'Measured {value} {unit}; review the mix against -16 LUFS / -1.5 dBTP editorial targets.'})
    return sorted(priorities, key=lambda p: p.get('at_seconds') if p.get('at_seconds') is not None else -1)


def _save_sheet(tiles, path, tile_width=270):
    landscape_tiles = bool(tiles) and tiles[0][0].width > tiles[0][0].height
    if landscape_tiles and tile_width == 270:
        tile_width = 400
    tile_height = round(tile_width * (9 / 16 if landscape_tiles else 16 / 9))
    row_height = tile_height + 30
    sheet = Image.new('RGB', (tile_width * 3, row_height * max(1, math.ceil(len(tiles) / 3))), '#0b1220')
    draw = ImageDraw.Draw(sheet)
    for i, (original, label) in enumerate(tiles):
        image = original.copy()
        image.thumbnail((tile_width, tile_height), Image.Resampling.LANCZOS)
        x, y = (i % 3) * tile_width, (i // 3) * row_height
        sheet.paste(image, (x + (tile_width - image.width) // 2, y + 30))
        draw.text((x + 8, y + 8), label, fill='white')
    sheet.save(path, quality=90)


def build_review(run_dir, shots, previews):
    run_dir = Path(run_dir)
    tiles = []
    shot_tiles = {}
    for preview in previews:
        index = preview.get('shot_index', len(tiles) // 3 + 1)
        with Image.open(local_preview(run_dir, preview)) as source:
            tile = (source.convert('RGB'), f"Shot {index} / {preview.get('tag', 'frame')} / {preview['frame'] / 30:.2f}s")
        shot_tiles.setdefault(index, []).append(tile)
    # Compact overview, plus separate phone-size pages containing ALL review frames.
    review_dir = run_dir / 'review'
    review_dir.mkdir(exist_ok=True)
    pages = []
    for index, samples in shot_tiles.items():
        candidates = [p for p in previews if p.get('shot_index') == index]
        representative = next((j for j, p in enumerate(candidates) if p.get('tag') == 'cutout'),
                              next((j for j, p in enumerate(candidates) if p.get('tag') == 'mid'), 0))
        tiles.append(samples[representative])
        for offset in range(0, len(samples), 6):
            name = f'review/shot-{index:02d}-{offset // 6 + 1}.jpg'
            _save_sheet(samples[offset:offset + 6], run_dir / name, tile_width=360)
            pages.append(name)
    thumbnail = run_dir / 'thumbnail.jpg'
    if thumbnail.is_file():
        # Title and Shorts safe frame review (PRODUCTION.md):
        # 1. Background art covers whole page edge-to-edge.
        # 2. Title block sits between 18% and 38% height, clear of top 15% (red line).
        # 3. Key characters and title text sit inside the Shorts safe frame (centered 2:3 crop and clear of bottom 20% overlay).
        with Image.open(thumbnail) as source:
            thumb = source.convert('RGB')
        w, h = thumb.size
        guided = thumb.copy()
        guide = ImageDraw.Draw(guided)
        if w > h:
            for frac in (.08, .92):
                guide.line((0, h * frac, w, h * frac), fill='yellow', width=max(2, h // 320))
                guide.line((w * frac, 0, w * frac, h), fill='yellow', width=max(2, h // 320))
            guide.rectangle([w * .78, h * .80, w * .96, h * .95], outline='red', width=max(2, h // 320))
            tiles += [(guided, 'Thumbnail: 16:9 safe margins & badge zone')]
        else:
            for frac, color in ((.15, 'red'), (.18, 'yellow'), (.38, 'yellow'), (.80, 'red')):
                guide.line((0, h * frac, w, h * frac), fill=color, width=max(2, h // 400))
            for x in (w * .08, w * .92):
                guide.line((x, 0, x, h), fill='yellow', width=max(2, h // 400))
            crop_h = min(h, round(w * 1.5))
            top = (h - crop_h) // 2
            guide.rectangle([0, top, w, top + crop_h], outline='#00e5ff', width=max(2, h // 350))
            tiles += [(guided, 'Thumbnail: title band & Shorts frame'), (thumb.crop((0, top, w, top + crop_h)), 'Thumbnail: centered 2:3')]
    _save_sheet(tiles, run_dir / 'preview_contact_sheet.jpg')
    report = {'status': 'needs_editorial_review', 'preview_count': len(previews),
              'priorities': review_priorities(run_dir, shots),
              'contact_sheet': 'preview_contact_sheet.jpg',
              'review_page': 'review.html', 'shot_sheets': pages,
              'beats': review_beats(run_dir, shots),
              'cutout_previews': [p['png_path'] for p in previews if p.get('tag', '').startswith('cutout')],
              'cutout_quality': 'cutout_quality.json' if (run_dir / 'cutout_quality.json').is_file() else None,
              'cutout_contact_sheet': 'cutout_contact_sheet.jpg' if (run_dir / 'cutout_contact_sheet.jpg').is_file() else None,
              'long_shots': [i + 1 for i, shot in enumerate(shots) if shot['duration'] > 8],
              'camera_cues': [shot.get('camera', {'move': 'automatic'}) for shot in shots],
              'alignment_flags': (json.loads((run_dir / 'alignment_report.json').read_text(encoding='utf-8'))
                                  .get('low_confidence_words', []) if (run_dir / 'alignment_report.json').is_file() else []),
              'next_action': 'Open review.html: compare every sentence with its evidence, inspect shot sheets and thumbnail guides, then watch and listen to the complete video. Approve only on user command.'}
    write_review_page(run_dir, report, previews)
    (run_dir / 'quality_review.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    lines = ['# Draft review', '', 'Automated flags guide inspection; they do not approve this video.', '',
             '[Open the shot-by-shot review](review.html). Start with the compact overview, then inspect each shot at phone size.', '']
    for item in report['priorities']:
        timecode = f"{item['at_seconds']:.1f}s" if item.get('at_seconds') is not None else 'Whole mix'
        lines.append(f"- [ ] {timecode} / {item['area']}: {item['action']}")
    lines += ['', '- [ ] Every source highlight proves the sentence heard over it.',
              '- [ ] Headline, source, cutouts and captions stay readable at phone size.',
              '- [ ] Thumbnail title and subjects pass the guided crop review.',
              '- [ ] Watch and listen to the entire Draft, including the opening and final audio tail.',
              '- [ ] Review sourced upload metadata. Final approval and publication remain separate user actions.']
    (run_dir / 'review_checklist.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return report
