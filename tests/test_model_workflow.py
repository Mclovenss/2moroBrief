import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw
import pipeline
from tools.cutout_assets import check_single_asset, validate_asset_file

ROOT = Path(__file__).resolve().parent.parent


class ModelWorkflowTests(unittest.TestCase):
    def asset(self, path):
        image = Image.new('RGBA', (1024, 1024))
        ImageDraw.Draw(image).ellipse((100, 100, 924, 924), fill='teal')
        image.save(path)

    def test_first_asset_check_needs_no_complete_brief_and_preserves_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'first.png'; self.asset(path)
            original = path.read_bytes()
            report = check_single_asset(path)
            self.assertTrue(report['ok'])
            self.assertEqual(report['status'], 'needs_visual_review')
            self.assertEqual(report['sha256'], hashlib.sha256(original).hexdigest())
            self.assertEqual(path.read_bytes(), original)
            self.assertTrue(Path(report['preview']).is_file())
            self.assertEqual(json.loads(Path(report['report']).read_text())['sha256'], report['sha256'])
            self.assertEqual(len(list(Path(tmp).glob('*.png'))), 1)

    def test_bad_output_formats_and_alpha_share_the_production_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'first.png'
            fixtures = [(Image.new('RGBA', (1024, 1024), 'white'), 'PNG'),
                        (Image.new('RGB', (1024, 1024), 'white'), 'JPEG'),
                        (Image.new('RGBA', (512, 512)), 'PNG'),
                        (Image.new('RGBA', (1024, 1024)), 'PNG')]
            for image, fmt in fixtures:
                image.save(path, format=fmt)
                with self.assertRaises(ValueError):
                    validate_asset_file(path)
                report = check_single_asset(path)
                self.assertFalse(report['ok'])
                self.assertIn('error', report)
                self.assertNotIn('preview', report)

    def test_preview_write_failure_cannot_report_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'first.png'; self.asset(path)
            with patch('tools.cutout_assets.prepare_art', side_effect=OSError('Cannot write preview')):
                report = check_single_asset(path)
            self.assertFalse(report['ok'])
            self.assertEqual(report['status'], 'check_failed')

    def test_cli_returns_json_and_nonzero_exit_for_invalid_asset(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.png'
            Image.new('RGB', (1024, 1024), 'white').save(path)
            result = subprocess.run([sys.executable, str(ROOT / 'pipeline.py'), 'cutout-check', '--file', str(path)],
                                    cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertFalse(json.loads(result.stdout)['ok'])

    def test_model_resume_lists_available_guides_without_certifying_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('cutout_plan.md', 'cutout_quality.json', 'review.html'):
                (root / name).touch()
            status = pipeline.preparation_status(root)
            self.assertEqual(status['review_files'], ['cutout_plan.md', 'cutout_quality.json', 'review.html'])
            self.assertFalse(status['pipeline_has_started'])
            self.assertIn('not quality validation', status['note'])

    def test_brief_rejects_case_variant_capture_names_before_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            brief = {'script': 'A synthetic test.', 'lane': 'explainer',
                     'sources': [{'url': 'https://example.org/source', 'claim': 'Test',
                                  'date': '2020-01-01', 'publisher': 'Fixture', 'excerpt': 'Test'}],
                     'captures': [{'id': 'Proof', 'url': 'https://example.org/a'},
                                  {'id': 'proof', 'url': 'https://example.org/b'}],
                     'shots': [{'capture_id': 'Proof', 'bbox': [0, 0, 400, 300], 'duration': 4}]}
            path = root / 'brief.json'; path.write_text(json.dumps(brief))
            with self.assertRaisesRegex(pipeline.StageError, 'case-insensitive'):
                pipeline.load_brief(path)
