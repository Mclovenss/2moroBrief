"""Portable, offline shot-by-shot review. Never an approval or a factual verdict."""
import html
import json
from pathlib import Path
from urllib.parse import quote, urlparse


def read_json(path, fallback):
    return json.loads(path.read_text(encoding='utf-8-sig')) if path.is_file() else fallback


def local_preview(run_dir, preview):
    # A copied Draft/Final must use its own assets, even if the original run exists.
    name = str(preview['png_path']).replace('\\', '/').rsplit('/', 1)[-1]
    packaged = Path(run_dir) / 'previews' / name
    return packaged if packaged.is_file() else Path(preview['png_path'])


def review_beats(run_dir, shots, fps=30, transition_frames=12):
    from pipeline import split_sentences
    brief = read_json(Path(run_dir) / 'brief.json', {})
    timing = read_json(Path(run_dir) / 'shot_timing.json', [])
    sentences = split_sentences(brief.get('script', ''))
    captures = {c['id']: c for c in brief.get('captures', [])}
    beats, frame, elapsed = [], 0, 0.0
    for i, shot in enumerate(shots):
        cap = captures.get(shot.get('capture_id'), {})
        source_url = shot.get('source_url') or cap.get('url', '')
        sources = [s for s in brief.get('sources', []) if s.get('url') == source_url]
        exact = bool(shot.get('frames'))
        start = frame / fps if exact else elapsed
        duration = shot['frames'] / fps if exact else shot['duration']
        narration = (timing[i].get('text', '') if i < len(timing) else
                     sentences[i] if brief.get('shotTiming') == 'sentences' and i < len(sentences) else '')
        kind = shot.get('type', 'full_bleed')
        target = shot.get('quoteText', '') if kind == 'quote' else (
            f"{shot.get('statValue', '')}{shot.get('statSuffix', '')} — {shot.get('statCaption', '')}"
            if kind == 'stat' else cap.get('target_text') or cap.get('selector', ''))
        beats.append({'shot': i + 1, 'start': round(start, 3), 'end': round(start + duration, 3),
                      'timing': 'rendered_frames' if exact else 'planned_seconds', 'type': kind,
                      'narration': narration, 'target': target, 'source_url': source_url, 'sources': sources,
                      'secondary_target': captures.get(shot.get('splitBottomCaptureId'), {})})
        frame += shot.get('frames', round(shot['duration'] * fps)) - transition_frames
        elapsed += shot['duration']
    return beats


def write_review_page(run_dir, report, previews):
    run_dir = Path(run_dir)
    esc = lambda value: html.escape(str(value), quote=True)

    def link(url, label):
        parsed = urlparse(url)
        return (f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>'
                if parsed.scheme in {'http', 'https'} and parsed.hostname else esc(label))

    cards = []
    cutouts = read_json(run_dir / 'cutout_quality.json', {}).get('cutouts', [])
    for beat in report['beats']:
        frames = []
        for p in previews:
            if p.get('shot_index') != beat['shot']:
                continue
            file = local_preview(run_dir, p)
            # Only package-local resources in the portable report.
            try:
                relative = file.resolve().relative_to(run_dir.resolve()).as_posix()
            except ValueError:
                continue
            frames.append(f'<figure><a href="{quote(relative)}"><img loading="lazy" src="{quote(relative)}" alt="Shot {beat["shot"]} {esc(p.get("tag", ""))}"></a>'
                          f'<figcaption>{esc(p.get("tag", "frame"))} · {p["frame"] / 30:.2f}s</figcaption></figure>')
        sources = ''.join(f'<li>{link(s.get("url", ""), s.get("publisher", "Source"))} · declared {esc(s.get("date", ""))}'
                          f'<p>Claim: {esc(s.get("claim", ""))}</p><blockquote>{esc(s.get("excerpt", ""))}</blockquote></li>'
                          for s in beat['sources'])
        flags = ''.join(f'<li>{esc(p["action"])}</li>' for p in report['priorities'] if p.get('shot') == beat['shot'])
        secondary = beat['secondary_target']
        cutout_notes = ''.join(f'<li><strong>{esc(c["subject"])}</strong> · spoken phrase: “{esc(c["phrase"])}”'
                              f'<p>{esc(c["purpose"])}</p><p>Phone subject: {esc(c["phone_subject_size"])}px · steady hold: {c["steady_hold_seconds"]:.2f}s</p>'
                              f'<p class="note">{esc(c["provenance"])}</p></li>' for c in cutouts if c['shot'] == beat['shot'])
        cards.append(f'''<section id="shot-{beat['shot']}">
<h2>Shot {beat['shot']} · {beat['start']:.2f}–{beat['end']:.2f}s · {esc(beat['type'])}</h2>
<button data-seek="{beat['start']}">Play from here</button>
<div class="comparison"><div><h3>Spoken sentence</h3><p>{esc(beat['narration'] or 'Sentence mapping unavailable. Review the full narration.')}</p></div>
<div><h3>On-screen evidence</h3><p>{esc(beat['target'] or 'No target recorded.')}</p>{link(beat['source_url'], 'Open source')}</div></div>
{('<p>Second panel: ' + esc(secondary.get('target_text') or secondary.get('selector', '')) + ' ' + link(secondary.get('url', ''), 'Open second source') + '</p>') if secondary else ''}
<ul class="flags">{flags}</ul><div class="frames">{''.join(frames)}</div>
{('<details><summary>Cutout subjects, phrase timing and provenance</summary><ul>' + cutout_notes + '</ul></details>') if cutout_notes else ''}
<details><summary>Source claims, excerpts and dates</summary><ul>{sources or '<li>No linked source record. Review the brief.</li>'}</ul></details>
</section>''')
    priorities = ''.join(f'<li><button data-seek="{float(p["at_seconds"])}">{float(p["at_seconds"]):.2f}s</button> {esc(p["action"])}</li>'
                         if p.get('at_seconds') is not None else f'<li>{esc(p["action"])}</li>' for p in report['priorities'])
    page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>2moroBrief production review</title><style>
body{margin:0;background:#0b1220;color:#e5edf5;font:16px/1.6 system-ui,sans-serif}main{max-width:1180px;margin:auto;padding:24px}
h1,h2,h3{line-height:1.2}h1{font-size:32px}h2{font-size:23px}h3{font-size:15px;color:#72e0cf;text-transform:uppercase}
a{color:#72e0cf}section{margin:24px 0;padding:24px;border:1px solid #314259;border-radius:14px;background:#121e30}
.comparison{display:grid;grid-template-columns:1fr 1fr;gap:24px}.comparison p{font-size:20px}.frames{display:flex;overflow:auto;gap:16px;padding:12px 0}
figure{margin:0;flex:0 0 270px}figure img{width:270px;height:480px;object-fit:contain;background:#080e18}figcaption{font-size:13px;color:#afc0d4}
video{width:270px;max-height:480px;background:black}button{cursor:pointer;padding:8px 12px;border:1px solid #54748c;border-radius:6px;background:#183f4a;color:white}
blockquote{border-left:3px solid #72e0cf;margin:12px 0;padding:8px 16px}.flags{color:#f4cb7e}.note{color:#afc0d4}.player{display:flex;gap:24px;align-items:start;flex-wrap:wrap}
@media(max-width:650px){main{padding:12px}section{padding:16px}.comparison{grid-template-columns:1fr}.frames figure{flex-basis:270px}}
</style><main><h1>2moroBrief · production review</h1>
<p class="note">Needs editorial review. Source matching, automated flags and stills do not establish factual accuracy or audio quality. Final approval and publication remain separate.</p>
<div class="player"><video id="video" controls preload="metadata" src="final.mp4"></video><div><h2>Watch and listen</h2>
<p>Use a time button to seek the video. Scroll each shot’s frames at phone size, or open a frame at full resolution.</p>
<p><a href="preview_contact_sheet.jpg">Shot overview</a> · <a href="review_checklist.md">Checklist</a> · <a href="source_verification.json">Source audit</a> · <a href="editorial_review.json">Recorded editorial review</a></p>
<audio controls preload="none" src="narration.wav"></audio><p class="note">Narration alone for pronunciation checks. The video contains the mastered mix.</p></div></div>
<h2>Review priorities</h2><ul>''' + (priorities or '<li>No automatic flags. Complete editorial review is still required.</li>') + '</ul>' + ''.join(cards) + '''
</main><script>document.querySelectorAll('[data-seek]').forEach(b=>b.addEventListener('click',()=>{const v=document.getElementById('video');
v.currentTime=Number(b.dataset.seek);v.scrollIntoView({behavior:'smooth',block:'center'});v.play().catch(()=>{});}));</script></html>'''
    if (run_dir / 'narration_review.json').is_file():
        page = page.replace('<h2>Review priorities</h2>', '<p><a href="narration_review.json">Sentence pace and pronunciation report</a> · <a href="script_spoken.txt">Actual TTS input</a></p><h2>Review priorities</h2>')
    if cutouts:
        page = page.replace('<h2>Review priorities</h2>', '<p><a href="cutout_contact_sheet.jpg">Cutout edges and phone-size sheet</a> · <a href="cutout_quality.json">Cutout measurements</a></p><h2>Review priorities</h2>')
    (run_dir / 'review.html').write_text(page, encoding='utf-8')
