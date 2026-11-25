"""Regression coverage for measured screenshot integration and cache provenance."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image
import pipeline
from tools.swarm_screenshot_harvester import compute_sha256


class PipelineCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name)
        (self.run / 'captures').mkdir()
        self.path = self.run / 'captures' / 'source.png'
        Image.new('RGB', (1080, 1920), 'white').save(self.path)
        self.specs = [{'id': 'source', 'url': 'https://openai.com/news', 'target_text': 'Announcement'}]
        self.asset = dict(id='source', url=self.specs[0]['url'], found=True,
                          bbox=[20, 40, 500, 100], png_path=str(self.path),
                          highlights=[[20, 40, 200, 30]], text_coverage={'complete': True},
                          png_w=1080, png_h=1920, image_sha256=compute_sha256(self.path))
        self.write_assets()
        pipeline._write_cache_key(self.run, 'captures', pipeline._capture_key(self.specs))

    def write_assets(self, assets=None):
        (self.run / 'assets.json').write_text(json.dumps(assets or [self.asset]), encoding='utf-8')

    def test_valid_cache(self):
        self.assertTrue(pipeline.validate_capture_cache(self.run, self.specs))

    def test_text_cache_without_complete_visibility_witness_rejected(self):
        self.asset.pop('text_coverage')
        self.write_assets()
        self.assertFalse(pipeline.validate_capture_cache(self.run, self.specs))

    def test_url_and_locator_changes_invalidate(self):
        for field, value in [('url', 'https://openai.com/new'), ('target_text', 'Different')]:
            changed = [dict(self.specs[0], **{field: value})]
            self.assertFalse(pipeline.validate_capture_cache(self.run, changed))
        self.asset['url'] = 'https://openai.com/old'
        self.write_assets()
        self.assertFalse(pipeline.validate_capture_cache(self.run, self.specs))

    def test_no_cache_key_does_not_trust_old_ids(self):
        (self.run / '.cache_key_captures').unlink()
        self.assertFalse(pipeline.validate_capture_cache(self.run, self.specs))

    def test_missing_or_invalid_measurements_invalidate(self):
        for box in [None, [0, 0, 39, 30], [1070, 0, 100, 100], [0, 0, float('nan'), 40]]:
            with self.subTest(box=box):
                self.asset['bbox'] = box
                self.write_assets()
                self.assertFalse(pipeline.validate_capture_cache(self.run, self.specs))
        self.asset['bbox'] = [0, 0, 100, 100]
        self.asset['found'] = False
        self.write_assets()
        self.assertFalse(pipeline.validate_capture_cache(self.run, self.specs))

    def test_tampered_file_invalidates(self):
        self.path.write_bytes(b'not a screenshot')
        self.assertFalse(pipeline.validate_capture_cache(self.run, self.specs))

    def test_duplicate_asset_ids_invalidate(self):
        self.write_assets([self.asset, self.asset])
        self.assertFalse(pipeline.validate_capture_cache(self.run, self.specs))

    def test_perceptual_duplicate_invalidate(self):
        second_path = self.run / 'captures' / 'second.png'
        Image.new('RGB', (1080, 1920), (254, 254, 254)).save(second_path)
        specs = self.specs + [{'id': 'second', 'url': 'https://anthropic.com/news'}]
        second = dict(self.asset, id='second', url=specs[1]['url'], png_path=str(second_path), image_sha256=compute_sha256(second_path))
        self.write_assets([self.asset, second])
        pipeline._write_cache_key(self.run, 'captures', pipeline._capture_key(specs))
        self.assertFalse(pipeline.validate_capture_cache(self.run, specs))

    @patch('tools.swarm_screenshot_harvester.AgentSwarmCoordinator')
    def test_run_captures_maps_measured_results(self, coordinator):
        coordinator.return_value.run.return_value = [SimpleNamespace(**self.asset)]
        self.assertEqual(pipeline.run_captures(self.run, self.specs), {'source': self.path})
        target = coordinator.return_value.run.call_args.args[0][0]
        self.assertEqual(target.target_text, 'Announcement')

    @patch('tools.swarm_screenshot_harvester.AgentSwarmCoordinator')
    def test_run_captures_rejects_missing_and_unmeasured(self, coordinator):
        for measured in [[], None, [None], [SimpleNamespace(**dict(self.asset, found=False))], [SimpleNamespace(**dict(self.asset, bbox=None))]]:
            with self.subTest(measured=measured):
                coordinator.return_value.run.return_value = measured
                with self.assertRaises(pipeline.StageError):
                    pipeline.run_captures(self.run, self.specs)


if __name__ == '__main__':
    unittest.main()
