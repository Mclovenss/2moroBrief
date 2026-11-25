from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import pipeline
from tools import kokoro_tts
from tools.narration import validate_settings

class KokoroNarrationSafetyTests(unittest.TestCase):
    def test_default_heart_and_explicit_legacy_settings(self):
        defaults = validate_settings('One clear sentence.')
        self.assertEqual((defaults['engine'], defaults['voice'], defaults['model']), ('kokoro', 'af_heart', 'kokoro-v1_0'))
        for value in ({'engine':'gemini'}, {'engine':'chatterbox'}, {'voice':'Kore'}, {'voice':'af_bella'}, {'model':'gemini-3.8-flash-tts'}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_settings('One clear sentence.', value)

    def test_missing_runtime_never_invokes_another_provider(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(pipeline, 'KOKORO_PY', Path(tmp)/'missing.exe'), patch('pipeline.subprocess.run') as runner:
            with self.assertRaisesRegex(pipeline.StageError, 'Missing local Kokoro Python runtime'):
                pipeline.run_narration(Path(tmp), 'One clear sentence.')
            runner.assert_not_called()

    def test_failed_kokoro_stops_after_one_attempt(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(pipeline, 'KOKORO_PY', Path(sys.executable)), patch('pipeline.subprocess.run') as runner:
            runner.return_value = type('Result', (), {'returncode':1, 'stderr':'Missing local asset'})()
            with self.assertRaisesRegex(pipeline.StageError, 'no cloud fallback'):
                pipeline.run_narration(Path(tmp), 'One clear sentence.')
            self.assertEqual(runner.call_count, 1)

    def test_missing_asset_and_corruption_are_detected_before_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(FileNotFoundError, 'Missing local Kokoro asset'):
                kokoro_tts.assets_identity(tmp)
            (Path(tmp)/'config.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                kokoro_tts.assets_identity(tmp)

    def test_missing_dependency_reports_setup_without_fallback(self):
        import importlib.metadata
        with patch('tools.kokoro_tts.assets_identity', return_value={}), patch('tools.kokoro_tts.importlib.metadata.version', side_effect=importlib.metadata.PackageNotFoundError):
            with self.assertRaisesRegex(RuntimeError, 'Missing Kokoro dependency.*no cloud fallback'):
                kokoro_tts.doctor('unused')

if __name__ == '__main__':
    unittest.main()
