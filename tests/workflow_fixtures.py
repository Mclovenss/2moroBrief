"""Explicit synthetic package fixtures; never approved production content."""
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image
from tools.editorial_gate import save, digest_json, file_hash, prepare_review, production_digest


def reviewed_package(folder, brief=None):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    brief = brief or {'script': 'A supported claim.', 'lane': 'explainer',
                      'sources': [{'url': 'https://example.org/test', 'date': '2020-01-01',
                                   'claim': 'Synthetic supported claim', 'publisher': 'Test fixture', 'excerpt': 'Synthetic excerpt'}]}
    for name, data in {'final.mp4': b'synthetic video', 'narration.wav': b'synthetic audio',
                       'mixed_audio.wav': b'synthetic mix'}.items():
        (folder / name).write_bytes(data)
    Image.new('RGB', (720, 1280), 'blue').save(folder / 'thumbnail.jpg')
    save(folder / 'brief.json', brief)
    save(folder / 'source_verification.json', {'ok': True, 'brief_sha256': digest_json(brief)})
    save(folder / 'narration_metrics.json', {'chunks': [{'text': brief['script'], 'audio_seconds': 3}],
                                          'output': {'sha256': file_hash(folder / 'narration.wav'), 'duration_seconds': 3}})
    from tools.caption_timing import caption_cues
    from tools.editorial_gate import read
    tokens = brief['script'].split()
    words = [{'text': word, 'start': i * 3 / len(tokens), 'end': (i + .8) * 3 / len(tokens)}
             for i, word in enumerate(tokens)]
    save(folder / 'acoustic_words.json', words)
    save(folder / 'alignment_report.json', {'audio_sha256': file_hash(folder / 'narration.wav'),
                                          'words_sha256': file_hash(folder / 'acoustic_words.json')})
    save(folder / 'captions.json', caption_cues(read(folder / 'narration_metrics.json'), aligned_words=words))
    save(folder / 'audio_master_report.json', {'output_sha256': file_hash(folder / 'mixed_audio.wav')})
    save(folder / 'quality_review.json', {'priorities': [{'area': 'speech', 'at_seconds': 1, 'action': 'Listen.'}]})
    save(folder / 'result.json', {'status': 'done', 'duration': 3})
    complete_review(folder)
    return folder


def complete_review(folder):
    record = prepare_review(folder)
    record.update(reviewer='Synthetic test reviewer', reviewed_at=datetime.now(timezone.utc).isoformat())
    for row in record['checks'].values():
        row.update(status='passed', notes='Synthetic fixture assertion only')
    for row in record['claims']:
        row.update(status='supported', source_urls=[record['sources'][0]['url']], notes='Synthetic qualification review')
    for row in record['sources']:
        row.update(status='verified', publication_evidence='Synthetic explicit date evidence', source_role='Primary synthetic fixture')
    for row in record['findings']:
        row.update(status='accepted_after_review', notes='Synthetic listening assertion')
    save(Path(folder) / 'editorial_review.json', record)
    save(Path(folder) / 'approval.json', {'version': 1, 'production_sha256': production_digest(folder)})
