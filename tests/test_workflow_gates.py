import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pipeline
from scripts import youtube_upload
from tools.acoustic_alignment import reviewed_override
from tools.editorial_gate import (read, save, prepare_review, validate_review,
                                  validate_upload_package, file_hash)
from workflow_fixtures import reviewed_package, complete_review


class WorkflowGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.run = reviewed_package(self.root / 'story')

    def test_pending_or_missing_claim_review_cannot_pass(self):
        (self.run / 'editorial_review.json').unlink()
        record = prepare_review(self.run)
        with self.assertRaises(ValueError):
            validate_review(self.run)
        complete_review(self.run)
        record = read(self.run / 'editorial_review.json')
        record['claims'][0]['status'] = 'pending'
        save(self.run / 'editorial_review.json', record)
        with self.assertRaisesRegex(ValueError, 'Sentence 1'):
            validate_review(self.run)

    def test_changes_invalidate_review_and_archive_operator_notes(self):
        for name in ('final.mp4', 'thumbnail.jpg'):
            with self.subTest(name=name):
                path = self.run / name
                original = path.read_bytes()
                path.write_bytes(original + b'changed')
                with self.assertRaisesRegex(ValueError, 'stale'):
                    validate_review(self.run)
                path.write_bytes(original)
        (self.run / 'upload.json').write_text('{}')
        new = prepare_review(self.run)
        self.assertEqual(new['reviewer'], '')
        self.assertEqual(len(list((self.run / 'review_history').glob('*.json'))), 1)

    def test_review_cannot_attest_to_stale_mix_or_acoustic_captions(self):
        for name in ('mixed_audio.wav', 'acoustic_words.json', 'captions.json'):
            with self.subTest(name=name):
                path = self.run / name
                original = path.read_bytes()
                path.write_bytes(b'[]' if name.endswith('.json') else b'changed mix')
                with self.assertRaises(ValueError):
                    prepare_review(self.run)
                path.write_bytes(original)

    def test_reverified_changed_script_still_requires_matching_narration(self):
        from tools.editorial_gate import digest_json
        brief = read(self.run / 'brief.json')
        brief['script'] = 'A different claim.'
        save(self.run / 'brief.json', brief)
        save(self.run / 'source_verification.json', {'ok': True, 'brief_sha256': digest_json(brief)})
        with self.assertRaisesRegex(ValueError, 'transcript'):
            prepare_review(self.run)

    def test_failed_source_or_wrong_brief_blocks_review(self):
        report = read(self.run / 'source_verification.json')
        report['ok'] = False
        save(self.run / 'source_verification.json', report)
        with self.assertRaisesRegex(ValueError, 'Source verification failed'):
            validate_review(self.run)
        report['ok'] = True
        report['brief_sha256'] = 'old'
        save(self.run / 'source_verification.json', report)
        with self.assertRaisesRegex(ValueError, 'stale'):
            validate_review(self.run)

    def test_dates_findings_and_listening_must_be_recorded(self):
        for section, key in (('sources', 'publication_evidence'), ('findings', 'notes')):
            record = read(self.run / 'editorial_review.json')
            before = record[section][0][key]
            record[section][0][key] = ''
            save(self.run / 'editorial_review.json', record)
            with self.assertRaises(ValueError):
                validate_review(self.run)
            record[section][0][key] = before
            save(self.run / 'editorial_review.json', record)
        record['checks']['complete_audio']['status'] = 'pending'
        save(self.run / 'editorial_review.json', record)
        with self.assertRaisesRegex(ValueError, 'complete_audio'):
            validate_review(self.run)

    def test_reapproval_preserves_receipt_and_changed_final_is_rejected(self):
        final_root = self.root / 'Final'
        # Any filesystem moves performed by the implementation stay in this test root.
        self.assertTrue(final_root.resolve().is_relative_to(self.root))
        with patch.object(pipeline, 'FINAL_DIR', final_root), patch('pipeline.verify_final') as verify:
            dest = pipeline.promote_to_final(self.run)
            verify.assert_called_once()
            save(dest / 'youtube_upload.json', {'video_id': 'keep-me'})
            self.assertEqual(pipeline.promote_to_final(self.run), dest)
            self.assertEqual(read(dest / 'youtube_upload.json')['video_id'], 'keep-me')
            (self.run / 'final.mp4').write_bytes(b'new video')
            complete_review(self.run)
            with self.assertRaisesRegex(pipeline.StageError, 'immutable'):
                pipeline.promote_to_final(self.run)
            self.assertEqual(read(dest / 'youtube_upload.json')['video_id'], 'keep-me')

    def test_failed_run_cannot_promote_even_if_old_video_exists(self):
        save(self.run / 'error.json', {'stage': 'render'})
        with patch.object(pipeline, 'FINAL_DIR', self.root / 'Final'), patch('pipeline.verify_final') as verify:
            with self.assertRaisesRegex(pipeline.StageError, 'error.json'):
                pipeline.promote_to_final(self.run)
            verify.assert_not_called()

    def test_draft_refresh_keeps_review_notes(self):
        root = self.root / 'Draft'
        self.assertTrue(root.resolve().is_relative_to(self.root))
        with patch.object(pipeline, 'DRAFT_DIR', root):
            dest = pipeline.stage_to_draft(self.run, self.run / 'final.mp4')
            (dest / 'operator-notes.md').write_text('Keep this feedback')
            pipeline.stage_to_draft(self.run, self.run / 'final.mp4')
            archived = list((root / '.history').glob('*/operator-notes.md'))
            self.assertEqual(len(archived), 1)
            self.assertEqual(archived[0].read_text(), 'Keep this feedback')

    def test_newest_incomplete_package_blocks_instead_of_uploading_old_video(self):
        root = self.root / 'Final'; root.mkdir()
        old = root / '2026-09-23_old'; old.mkdir()
        for name in ('final.mp4', 'brief.json', 'thumbnail.jpg'):
            (old / name).write_bytes(b'synthetic')
        (root / '2026-09-24_new').mkdir()
        with self.assertRaisesRegex(ValueError, 'final.mp4'):
            youtube_upload.select_package(root)

    def test_upload_requires_current_review_and_final_record_before_network(self):
        root = self.root / 'Final'
        package = reviewed_package(root / '2026-09-24_test')
        save(package / 'upload.json', {'title': 'Synthetic story', 'description': 'Test only',
                                     'tags': ['test'], 'hashtags': ['#Test']})
        complete_review(package)
        args = argparse.Namespace(run_dir=package, publish=False, dry_run=True)
        with patch('scripts.youtube_upload.service') as service:
            self.assertEqual(youtube_upload.run(args, root)['status'], 'ready')
            (package / 'approval.json').unlink()
            with self.assertRaisesRegex(ValueError, 'Final approval'):
                youtube_upload.run(args, root)
            service.assert_not_called()

    def test_manual_alignment_rejects_old_audio_and_legacy_unbound_lists(self):
        metrics = {'chunks': [{'text': 'Word.', 'audio_seconds': 3}], 'output': {'duration_seconds': 3}}
        words = [{'text': 'Word.', 'start': .1, 'end': 1}]
        for value in (words, {'audio_sha256': 'old', 'words': words}):
            save(self.run / 'aligned_words.json', value)
            with self.assertRaisesRegex(ValueError, 'audio_sha256'):
                reviewed_override(self.run, metrics)
        save(self.run / 'aligned_words.json', {'audio_sha256': file_hash(self.run / 'narration.wav'), 'words': words})
        self.assertEqual(reviewed_override(self.run, metrics), words)

    def test_early_voice_check_does_not_require_images_and_aligns_actual_audio(self):
        brief = {'script': 'A supported claim.'}
        metrics = {'chunks': [{'text': brief['script'], 'audio_seconds': 3}], 'output': {'duration_seconds': 3}}
        words = [{'text': w, 'start': i, 'end': i + .5} for i, w in enumerate(brief['script'].split())]
        with patch('pipeline.check_sources_early', return_value=brief), patch('pipeline.ensure_narration', return_value=metrics), patch('tools.acoustic_alignment.ensure_alignment', return_value=words):
            result = pipeline.check_voice_early(self.run / 'brief.json')
        self.assertEqual(result['status'], 'needs_listening_review')
        self.assertFalse((self.run / 'cutouts').exists())

    def test_cutouts_use_the_same_quoted_sentence_boundaries_as_narration(self):
        from tools.cutouts import validate_cutouts
        script = 'Workers deserve fair wages. She said, "Read slowly." Science deserves careful study.'
        (self.run / 'cutouts').mkdir()
        plans = []
        for i, phrase in enumerate(('Workers deserve', 'Read slowly', 'Science deserves')):
            name = f'asset{i}.png'
            (self.run / 'cutouts' / name).write_bytes(f'synthetic{i}'.encode())
            plans.append({'file': name, 'subject': 'Test', 'purpose': 'Test', 'provenance': 'Test',
                          'narrationPhrase': phrase, 'shot': i, 'duration': 3})
        brief = {'script': script, 'shotTiming': 'sentences', 'cutouts': plans,
                 'shots': [{'type': 'evidence', 'duration': 5} for _ in plans]}
        with patch('tools.cutouts.validate_asset_file', return_value={'alpha_bbox': [0, 0, 1024, 1024], 'warnings': []}):
            self.assertEqual(len(validate_cutouts(brief, self.run)), 3)

    def test_early_voice_audio_is_reused_and_tampering_invalidates_it(self):
        ref, gen = self.root / 'ref.wav', self.root / 'generator.py'
        ref.write_bytes(b'reference'); gen.write_bytes(b'generator')
        def generate(folder, script, settings):
            (folder / 'narration.wav').write_bytes(b'generated voice')
            metrics = {'engine': 'kokoro', 'voice': 'af_heart', 'output': {'sha256': file_hash(folder / 'narration.wav')}}
            save(folder / 'narration_metrics.json', metrics)
            save(folder / 'narration_review.json', {})
            return metrics
        brief = {'script': 'Clear words.'}
        with patch('pipeline.narration_identity', return_value={'engine': 'kokoro', 'voice': 'af_heart'}), patch.object(pipeline, 'KOKORO_GEN', gen), patch('pipeline.run_narration', side_effect=generate) as synth:
            pipeline.ensure_narration(self.run, brief)
            pipeline.ensure_narration(self.run, brief)
            self.assertEqual(synth.call_count, 1)
            (self.run / 'narration.wav').write_bytes(b'tampered')
            pipeline.ensure_narration(self.run, brief)
            self.assertEqual(synth.call_count, 2)
            pipeline.ensure_narration(self.run, {**brief, 'narration': {'pace': 'deliberate'}})
            self.assertEqual(synth.call_count, 3)
            stale = read(self.run / 'narration_metrics.json')
            stale['voice'] = 'Kore'
            save(self.run / 'narration_metrics.json', stale)
            pipeline.ensure_narration(self.run, {**brief, 'narration': {'pace': 'deliberate'}})
            self.assertEqual(synth.call_count, 4)

    def test_external_photo_reference_cannot_be_called_self_contained(self):
        brief = read(self.run / 'brief.json')
        brief['cutouts'] = [{'reference': str(self.root / 'outside.jpg')}]
        save(self.run / 'brief.json', brief)
        with self.assertRaisesRegex(ValueError, 'package-local'):
            prepare_review(self.run)


if __name__ == '__main__':
    unittest.main()
