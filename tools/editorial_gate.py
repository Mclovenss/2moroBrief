"""Artifact-bound operator review. Never synthesizes a review or user approval."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path

REQUIRED = ('brief.json', 'final.mp4', 'thumbnail.jpg', 'narration.wav',
            'narration_metrics.json', 'captions.json', 'source_verification.json',
            'mixed_audio.wav', 'audio_master_report.json', 'quality_review.json', 'result.json')
FILES = REQUIRED + ('script.txt', 'script_spoken.txt', 'mixed_audio.wav',
                    'acoustic_words.json', 'aligned_words.json', 'alignment_report.json',
                    'shot_timing.json', 'chapters.json', 'assets.json', 'cutout_manifest.json',
                    'cutout_quality.json', 'capture_readability.json', 'narration_review.json')
CHECKS = ('facts_and_dates', 'complete_audio', 'complete_video', 'phone_readability',
          'thumbnail_and_likeness', 'visual_provenance', 'upload_metadata')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path, data):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    tmp.replace(path)


def digest_json(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def file_hash(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def input_files(folder, metadata=True):
    folder = Path(folder).resolve()
    paths = [folder / name for name in FILES]
    if metadata:
        paths.append(folder / 'upload.json')
    for directory in ('captures', 'cutouts', 'references'):
        if (folder / directory).is_dir():
            paths += sorted(p for p in (folder / directory).rglob('*') if p.is_file())
    hashes = {}
    for path in paths:
        if path.is_file():
            if not path.resolve().is_relative_to(folder):
                raise ValueError(f'Production asset escapes its package: {path.name}')
            hashes[path.relative_to(folder).as_posix()] = file_hash(path)
    return hashes


def production_digest(folder):
    return digest_json(input_files(folder, metadata=False))


def validate_technical(folder):
    folder = Path(folder)
    missing = [name for name in REQUIRED if not (folder / name).is_file() or not (folder / name).stat().st_size]
    if missing:
        raise ValueError('Incomplete production package: ' + ', '.join(missing))
    if (folder / 'error.json').exists():
        raise ValueError('Run still has error.json; resolve the failure through production first')
    result = read(folder / 'result.json')
    duration = result.get('duration')
    if result.get('status') != 'done' or not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration <= 0:
        raise ValueError('A successful encoded-video result is required')
    brief = read(folder / 'brief.json')
    for cutout in brief.get('cutouts', []):
        if cutout.get('reference'):
            reference = Path(cutout['reference'])
            if reference.is_absolute() or not (folder / reference).resolve().is_relative_to((folder / 'references').resolve()) or not (folder / reference).is_file():
                raise ValueError('Cutout photo references must be existing package-local references/ files, recorded with relative paths')
    audit = read(folder / 'source_verification.json')
    if audit.get('ok') is not True:
        raise ValueError('Source verification failed')
    valid_brief_hashes = {digest_json(brief)}
    try:
        from pipeline import load_brief
        valid_brief_hashes.add(digest_json(load_brief(folder / 'brief.json')))
    except Exception:
        pass
    if audit.get('brief_sha256') not in valid_brief_hashes:
        raise ValueError('Source verification is missing or stale for this brief. Run source-check for current production. Older packages require archival verification; never backdate a source or fabricate a binding')
    expected_audio = read(folder / 'narration_metrics.json').get('output', {}).get('sha256')
    if expected_audio != file_hash(folder / 'narration.wav'):
        raise ValueError('Narration metrics do not match the actual audio')
    master = read(folder / 'audio_master_report.json')
    if master.get('output_sha256') != file_hash(folder / 'mixed_audio.wav'):
        raise ValueError('Audio mastering report does not match the actual mix')
    metrics = read(folder / 'narration_metrics.json')
    if ' '.join(c['text'] for c in metrics.get('chunks', [])).split() != brief['script'].split():
        raise ValueError('Narration transcript does not match the current brief')
    if (folder / 'aligned_words.json').is_file():
        from tools.acoustic_alignment import reviewed_override
        words = reviewed_override(folder, metrics)
    else:
        report_path, words_path = folder / 'alignment_report.json', folder / 'acoustic_words.json'
        if not report_path.is_file() or not words_path.is_file():
            raise ValueError('Missing acoustic alignment reports')
        alignment = read(report_path)
        if alignment.get('audio_sha256') != expected_audio or alignment.get('words_sha256') != file_hash(words_path):
            raise ValueError('Acoustic alignment does not match the audio and word timings')
        words = read(words_path)
    from tools.caption_timing import caption_cues
    if read(folder / 'captions.json') != caption_cues(metrics, aligned_words=words):
        raise ValueError('Captions do not match the reviewed acoustic word timings')
    return brief


def expected_rows(folder, brief):
    from pipeline import split_sentences
    captures = {c['id']: c for c in brief.get('captures', [])}
    sources = {s['url'] for s in brief.get('sources', [])}
    rows = []
    for i, text in enumerate(split_sentences(brief['script'])):
        shot = brief.get('shots', [])[i] if brief.get('shotTiming') == 'sentences' and i < len(brief.get('shots', [])) else {}
        url = shot.get('source_url') or captures.get(shot.get('capture_id'), {}).get('url')
        rows.append({'sentence': i + 1, 'text': text, 'source_urls': [url] if url in sources else [],
                     'status': 'pending', 'notes': ''})
    dates = [{'url': s['url'], 'date': s['date'], 'publication_evidence': '', 'source_role': '',
              'status': 'pending'} for s in brief.get('sources', [])]
    priorities = read(Path(folder) / 'quality_review.json').get('priorities', [])
    issues = [{'id': digest_json(p), 'finding': p, 'status': 'pending', 'notes': ''} for p in priorities]
    return rows, dates, issues


def prepare_review(folder):
    folder = Path(folder)
    brief = validate_technical(folder)
    files = input_files(folder)
    key = digest_json(files)
    path = folder / 'editorial_review.json'
    if path.is_file():
        old = read(path)
        if old.get('input_sha256') == key:
            return old
        history = folder / 'review_history'
        history.mkdir(exist_ok=True)
        # Preserve operator notes when a rerun changes the reviewed artifacts.
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
        save(history / f'editorial-review-{stamp}.json', old)
    claims, sources, findings = expected_rows(folder, brief)
    record = {'version': 1, 'input_sha256': key, 'files': files,
              'reviewer': '', 'reviewed_at': '',
              'checks': {name: {'status': 'pending', 'notes': ''} for name in CHECKS},
              'claims': claims, 'sources': sources, 'findings': findings,
              'note': 'Operator review, not user Final approval. Fill only after actual checks. Do not invent listening, source dates, likeness or provider provenance. Run review-check when complete.'}
    save(path, record)
    return record


def validate_review(folder, require_upload=False):
    folder = Path(folder)
    brief = validate_technical(folder)
    path = folder / 'editorial_review.json'
    if not path.is_file():
        raise ValueError('Missing editorial_review.json. Run review-template, perform the checks and record findings before Final')
    record = read(path)
    if record.get('version') != 1 or record.get('input_sha256') != digest_json(input_files(folder)):
        raise ValueError('Editorial review is stale for these artifacts; refresh the template and review changed work')
    if not str(record.get('reviewer', '')).strip():
        raise ValueError('Editorial reviewer is required')
    try:
        reviewed = datetime.fromisoformat(record.get('reviewed_at', '').replace('Z', '+00:00'))
        if reviewed.tzinfo is None or reviewed > datetime.now(timezone.utc):
            raise ValueError()
    except (ValueError, TypeError):
        raise ValueError('reviewed_at must be a real, non-future ISO timestamp with timezone') from None
    if require_upload and not (folder / 'upload.json').is_file():
        raise ValueError('Missing reviewed upload.json')
    for name in CHECKS:
        check = record.get('checks', {}).get(name, {})
        allowed = {'passed'}
        if name == 'upload_metadata' and not (folder / 'upload.json').is_file() and not require_upload:
            allowed.add('not_applicable')
        if check.get('status') not in allowed or not str(check.get('notes', '')).strip():
            raise ValueError(f'Editorial check unresolved: {name}')
    claims, sources, findings = expected_rows(folder, brief)
    actual = record.get('claims', [])
    if len(actual) != len(claims):
        raise ValueError('Review must cover every spoken sentence')
    declared = {s['url'] for s in brief.get('sources', [])}
    for expected, row in zip(claims, actual):
        if row.get('sentence') != expected['sentence'] or row.get('text') != expected['text']:
            raise ValueError('Claim review does not match the canonical script')
        urls = row.get('source_urls')
        if (row.get('status') != 'supported' or not str(row.get('notes', '')).strip()
                or not isinstance(urls, list) or not urls or any(u not in declared for u in urls)):
            raise ValueError(f"Sentence {expected['sentence']} needs supported primary-source mapping and qualification notes")
    actual_sources = record.get('sources', [])
    if len(actual_sources) != len(sources):
        raise ValueError('Review must cover every source date')
    for expected, row in zip(sources, actual_sources):
        if any(row.get(k) != expected[k] for k in ('url', 'date')):
            raise ValueError('Reviewed source/date differs from the brief')
        if row.get('status') != 'verified' or not all(str(row.get(k, '')).strip() for k in ('publication_evidence', 'source_role')):
            raise ValueError('Every source needs verified publication-date evidence and its primary/reference role')
    actual_findings = record.get('findings', [])
    if len(actual_findings) != len(findings) or [r.get('id') for r in actual_findings] != [r['id'] for r in findings]:
        raise ValueError('Review must resolve the current timed findings')
    for row in actual_findings:
        if row.get('status') not in {'resolved', 'accepted_after_review'} or not str(row.get('notes', '')).strip():
            raise ValueError('Unresolved quality finding: ' + row.get('id', 'unknown'))
    return {'status': 'editorial_review_complete', 'input_sha256': record['input_sha256'],
            'production_sha256': production_digest(folder), 'reviewer': record['reviewer'],
            'note': 'Recorded operator assertions and artifact integrity checked; no automatic factual or listening verdict and no user approval granted.'}


def validate_upload_package(folder):
    report = validate_review(folder, require_upload=True)
    path = Path(folder) / 'approval.json'
    if not path.is_file() or read(path).get('production_sha256') != report['production_sha256']:
        raise ValueError('Missing or stale Final approval record. Existing Final approval must be recorded with approve after actual review')
    return report
