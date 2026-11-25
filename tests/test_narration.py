import array
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

import pipeline
from tools.acoustic_alignment import alignment_tokens
from tools.caption_timing import caption_cues
from tools.narration import (MIN_TEMPO, finish_narration, prepare_narration,
                             speech_span, tempo_for, validate_settings)


SOURCE = 'https://www.cancer.gov/publications/dictionaries/cancer-terms/def/immunotherapy'
SETTINGS = {'pronunciations': [{'term': 'immunotherapy', 'spoken': 'ih myoo noh THAIR uh pee', 'source': SOURCE}]}


class NarrationTests(unittest.TestCase):
    def test_pasted_paragraph_and_quotes_split_into_real_sentences(self):
        script = 'First thought. She said, "Read slowly." Last thought.'
        plan = prepare_narration(script)
        self.assertEqual([c['text'] for c in plan['chunks']],
                         ['First thought.', 'She said, "Read slowly."', 'Last thought.'])
        self.assertEqual(len(prepare_narration(script.replace('. ', '.\n\n'))['chunks']), 3)

    def test_phonetic_syllables_preserve_canonical_caption_token(self):
        chunk = prepare_narration('Consider "Immunotherapy," carefully.', SETTINGS)['chunks'][0]
        self.assertEqual(chunk['text'], 'Consider "Immunotherapy," carefully.')
        self.assertEqual(chunk['spoken_text'], 'Consider "ih myoo noh THAIR uh pee," carefully.')
        originals, tokens = alignment_tokens(chunk)
        self.assertEqual(originals[1], '"Immunotherapy,"')
        self.assertEqual(tokens[1], 'IH|MYOO|NOH|THAIR|UH|PEE')
        self.assertEqual(len(originals), len(tokens))
        metrics = {'chunks': [chunk], 'output': {'duration_seconds': 3}}
        cues = caption_cues(metrics, aligned_words=[{'text': w, 'start': i, 'end': i + .8}
                                                    for i, w in enumerate(originals)])
        self.assertIn('Immunotherapy', ' '.join(c['text'] for c in cues))
        self.assertNotIn('THAIR', str(cues))

    def test_legacy_metrics_still_align_and_bad_mapping_fails(self):
        self.assertEqual(alignment_tokens({'text': 'A clear voice.'}),
                         (['A', 'clear', 'voice.'], ['A', 'CLEAR', 'VOICE']))
        for extra in ({'spoken_words': []}, {'spoken_words': ['A', '', 'voice']},
                      {'spoken_words': ['A', 'clear', 'voice'], 'spoken_text': 'Different'}):
            with self.assertRaises(ValueError):
                alignment_tokens({'text': 'A clear voice.', **extra})

    def test_bad_or_stale_pronunciations_fail_before_synthesis(self):
        invalid = [[], {'pace': 'fast'}, {'speed': 1.5}, {'pronunciations': {}},
                   {'pronunciations': [{'term': 'unused', 'spoken': 'un used', 'source': SOURCE}]},
                   {'pronunciations': [{'term': 'immunotherapy', 'spoken': 'ih-myoo', 'source': SOURCE}]},
                   {'pronunciations': [{'term': 'immunotherapy', 'spoken': 'ih myoo', 'source': ''}]},
                   {'pronunciations': SETTINGS['pronunciations'] * 2}]
        for settings in invalid:
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                validate_settings('Immunotherapy.', settings)

    def test_complexity_gets_more_time_without_more_words(self):
        easy = prepare_narration('We need time to hear this clearly.')['chunks'][0]
        dense = prepare_narration('Immunotherapy requires careful pronunciation during scientific explanations.')['chunks'][0]
        self.assertEqual(easy['words'], dense['words'])
        self.assertGreater(dense['estimated_seconds'], easy['estimated_seconds'])
        self.assertEqual(dense['base_tempo'], easy['base_tempo'])
        for span in (.2, 4, 40):
            self.assertGreaterEqual(tempo_for(dense, span), MIN_TEMPO)
            self.assertLessEqual(tempo_for(dense, span), 1)

    def test_natural_pace_keeps_provider_timing(self):
        plan = prepare_narration('Grid upgrades could lower costs. Families deserve proof.', {'pace': 'natural'})
        self.assertEqual(plan['pause_ms'], 180)
        for chunk in plan['chunks']:
            self.assertEqual(tempo_for(chunk, 3.0), 1.0)

    def test_short_names_and_mixed_case_terms_are_review_candidates(self):
        plan = prepare_narration('Say Terbium and Parisi. Read arXiv and AI carefully.')
        self.assertTrue({'Terbium', 'Parisi'} <= set(plan['chunks'][0]['difficult_terms']))
        self.assertTrue({'arXiv', 'AI'} <= set(plan['chunks'][1]['difficult_terms']))

    def test_silence_cannot_hide_rushed_speech(self):
        pcm = array.array('h', [0] * 1000 + [1000] * 1000 + [0] * 1000).tobytes()
        self.assertAlmostEqual(speech_span(pcm, 1000), 1)
        with self.assertRaises(ValueError):
            speech_span(b'\x00\x00' * 3000, 1000)

    def test_real_ffmpeg_preserves_audio_and_exact_timeline(self):
        if not pipeline.FFMPEG.is_file():
            self.skipTest('Local production ffmpeg unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan = prepare_narration('A clear voice. Another clear thought.', {'pace': 'clear'})
            rate = 24000
            pcm = array.array('h', [int(6000 * math.sin(2 * math.pi * 220 * i / rate))
                                    for i in range(rate * 2)]).tobytes()
            with wave.open(str(root / 'narration_raw.wav'), 'wb') as wav:
                wav.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
                wav.writeframes(pcm * 2)
            raw = {'pause_ms': 0, 'chunks': [{'text': c['spoken_text'], 'audio_seconds': 2}
                                            for c in plan['chunks']]}
            result = finish_narration(root, raw, plan, pipeline.FFMPEG)
            durations = pipeline.sentence_durations(result)
            self.assertAlmostEqual(sum(s['dur'] for s in durations), result['output']['duration_seconds'], places=6)
            self.assertAlmostEqual(result['output']['duration_seconds'], 4.3)
            self.assertTrue((root / 'narration_raw.wav').is_file())
            self.assertEqual(result['chunks'][0]['text'], 'A clear voice.')
            self.assertEqual(json.loads((root / 'narration_review.json').read_text())['status'], 'needs_listening_review')
            # Zero-filled pause is exactly where the new metrics say it belongs.
            with wave.open(str(root / 'narration.wav'), 'rb') as wav:
                wav.setpos(round(result['chunks'][0]['audio_seconds'] * rate))
                self.assertEqual(wav.readframes(round(rate * .3)), b'\x00\x00' * round(rate * .3))

    def test_shared_generator_receives_one_paragraph_per_sentence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def generate(cmd, **kwargs):
                plan = json.loads(Path(cmd[cmd.index('--plan') + 1]).read_text())
                self.assertEqual([c['spoken_text'] for c in plan['chunks']], ['First thought.', 'Second thought.'])
                self.assertEqual(cmd[cmd.index('--voice') + 1], 'af_heart')
                Path(cmd[cmd.index('--output') + 1]).write_bytes(b'audio')
                Path(cmd[cmd.index('--metrics') + 1]).write_text(json.dumps({'engine': 'kokoro', 'voice': 'af_heart'}))
                return type('Result', (), {'returncode': 0})()
            with patch.object(pipeline, 'KOKORO_PY', Path(__import__('sys').executable)), patch.dict('os.environ', {'NARRATION_ENGINE': 'gemini'}), patch('pipeline.subprocess.run', side_effect=generate), patch('tools.narration.finish_narration', return_value={'ok': True}):
                self.assertEqual(pipeline.run_narration(root, 'First thought. Second thought.'), {'ok': True})
            self.assertEqual((root / 'script.txt').read_text(), 'First thought. Second thought.')

    def test_voice_flags_reach_portable_review_and_status(self):
        from tools.production_review import build_review
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'narration_review.json').write_text(json.dumps({
                'warnings': [{'sentence': 1, 'at_seconds': .4, 'action': 'Listen to this technical term.'}]}))
            report = build_review(root, [{'duration': 5}], [])
            self.assertTrue(any(p['area'] == 'speech' and p['at_seconds'] == .4 for p in report['priorities']))
            self.assertIn('narration_review.json', (root / 'review.html').read_text(encoding='utf-8'))
            self.assertIn('narration_review.json', pipeline.preparation_status(root)['review_files'])


if __name__ == '__main__':
    unittest.main()
