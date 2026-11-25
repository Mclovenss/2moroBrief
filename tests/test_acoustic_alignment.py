import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.acoustic_alignment import alignment_key, ensure_alignment, normalize_word
from tools.caption_timing import caption_cues


class AcousticAlignmentTests(unittest.TestCase):
    def test_cache_is_bound_to_audio_and_transcript(self):
        with tempfile.TemporaryDirectory() as directory:
            wav = Path(directory) / 'narration.wav'
            wav.write_bytes(b'first audio')
            key = alignment_key(wav, {'chunks': ['One']})
            wav.write_bytes(b'changed audio')
            self.assertNotEqual(key, alignment_key(wav, {'chunks': ['One']}))
            self.assertNotEqual(alignment_key(wav, {'chunks': ['One']}),
                                alignment_key(wav, {'chunks': ['Two']}))

    def test_cached_audio_alignment_preserves_real_pause(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'narration.wav').write_bytes(b'audio')
            metrics = {'chunks': [{'text': 'One two.', 'audio_seconds': 3}],
                       'output': {'duration_seconds': 3}}
            words = [{'text': 'One', 'start': .2, 'end': .6},
                     {'text': 'two.', 'start': 2.1, 'end': 2.5}]
            payload = json.dumps(words).encode()
            (root / 'acoustic_words.json').write_bytes(payload)
            (root / 'alignment_report.json').write_text(json.dumps({
                'cache_key': alignment_key(root / 'narration.wav', metrics),
                'words_sha256': hashlib.sha256(payload).hexdigest()}))
            with patch('tools.acoustic_alignment.subprocess.run') as worker:
                aligned = ensure_alignment(root, metrics, 'python')
                worker.assert_not_called()
            cues = caption_cues(metrics, aligned_words=aligned)
            self.assertEqual(cues[1]['startFrame'], 63)
            self.assertFalse(any(c['startFrame'] <= 40 < c['endFrame'] for c in cues))

    def test_worker_failure_never_falls_back_to_estimates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'narration.wav').write_bytes(b'audio')
            with patch('tools.acoustic_alignment.subprocess.run') as worker:
                worker.return_value.returncode = 1
                worker.return_value.stderr = 'model unavailable'
                with self.assertRaisesRegex(ValueError, 'no estimated highlights'):
                    ensure_alignment(root, {}, 'python')

    def test_normalization_retains_original_word_boundaries(self):
        self.assertEqual(normalize_word('OpenAI,'), 'OPENAI')
        self.assertEqual(normalize_word('Alpöge'), 'ALPOGE')
        self.assertEqual(normalize_word("don't"), "DON'T")
        with self.assertRaises(ValueError):
            normalize_word('123')


if __name__ == '__main__':
    unittest.main()
