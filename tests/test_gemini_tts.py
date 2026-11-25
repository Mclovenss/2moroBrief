"""Archived Google narration commands must fail before creating clients or audio."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from tools import gemini_tts

class RetiredGoogleTTSTests(unittest.TestCase):
    def test_all_entrypoints_stop_without_importing_google(self):
        with patch.dict('sys.modules', {'google.genai': None}), tempfile.TemporaryDirectory() as tmp:
            for call in (gemini_tts.get_gemini_client, gemini_tts.synthesize_speech,
                         gemini_tts.generate_gemini_narration, gemini_tts.run_audition):
                with self.subTest(call=call), self.assertRaisesRegex(RuntimeError, 'Google TTS narration is retired'):
                    call(output_dir=Path(tmp), api_key='unused-test-value')
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_old_cli_fails_with_local_setup_message(self):
        result = subprocess.run([sys.executable, gemini_tts.__file__, '--audition'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('Kokoro', result.stderr)
        self.assertIn('no cloud fallback', result.stderr)

if __name__ == '__main__':
    unittest.main()
