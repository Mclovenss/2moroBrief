import json
import tempfile
import unittest
from pathlib import Path

from pipeline import preparation_status


class PreparationStatusTests(unittest.TestCase):
    def test_pre_pipeline_assets_are_visible_without_implying_render_started(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / 'cutouts').mkdir()
            for name in ('a.png', 'b.png', 'c.png'):
                (run / 'cutouts' / name).touch()
            result = preparation_status(run)
            self.assertFalse(result['pipeline_has_started'])
            self.assertEqual(result['missing_input_files'], ['brief.json', 'thumbnail.jpg'])
            self.assertEqual(len(result['cutout_files']), 3)

    def test_progress_and_handoff_survive_model_switch(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / 'production_progress.json').write_text(json.dumps({
                'stage': 'thumbnail', 'attempts': 2, 'last_error': '503 capacity',
                'next_action': 'Resume image handoff', 'unrelated': 'omit'}))
            (run / 'image_handoff.md').touch()
            result = preparation_status(run)
            self.assertTrue(result['image_handoff_available'])
            self.assertEqual(result['progress']['last_error'], '503 capacity')
            self.assertNotIn('unrelated', result['progress'])

    def test_invalid_checkpoint_does_not_hide_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / 'production_progress.json').write_text('{')
            result = preparation_status(run)
            self.assertIn('error', result['progress'])
            self.assertIn('brief.json', result['missing_input_files'])

    def test_missing_run_is_not_created_by_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / 'missing'
            self.assertFalse(preparation_status(run)['run_exists'])
            self.assertFalse(run.exists())


if __name__ == '__main__':
    unittest.main()
