import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from tools.production_review import build_review
from tools.review_page import review_beats
from tools.source_grounding import audit_live


class ReviewTests(unittest.TestCase):
    def test_portable_pages_include_every_frame_and_escape_source_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'previews').mkdir()
            previews = []
            for i in range(8):
                name = f'frame{i}.png'
                Image.new('RGB', (108, 192), 'teal').save(root / 'previews' / name)
                previews.append({'shot_index': 1, 'frame': i * 10, 'tag': 'mid' if i == 2 else 'cutout_onset',
                                 'png_path': f'Z:\\removed-run\\previews\\{name}'})
            (root / 'brief.json').write_text(json.dumps({'shotTiming': 'sentences', 'script': 'A clear sentence.',
                'captures': [{'id': 'a', 'url': 'javascript:alert(1)', 'target_text': '<script>alert(2)</script>'}]}))
            report = build_review(root, [{'type': 'evidence', 'duration': 6, 'frames': 180, 'capture_id': 'a'}], previews)
            self.assertEqual(len(report['shot_sheets']), 2)
            for file in report['shot_sheets']:
                with Image.open(root / file) as img:
                    self.assertLessEqual(img.height, 1340)
                    self.assertEqual(img.width, 1080)
            page = (root / 'review.html').read_text(encoding='utf-8')
            self.assertEqual(page.count('<figure>'), 8)
            self.assertNotIn('Z:', page)
            self.assertNotIn('href="javascript:', page)
            self.assertNotIn('<script>alert(2)', page)
            self.assertIn('&lt;script&gt;', page)
            self.assertIn('A clear sentence.', page)
            self.assertEqual(report['status'], 'needs_editorial_review')

    def test_review_timestamps_use_rendered_frame_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            shots = [{'duration': 4.01, 'frames': 132}, {'duration': 5.01, 'frames': 150}]
            beats = review_beats(tmp, shots)
            self.assertEqual(beats[1]['start'], 4.0)
            self.assertEqual(beats[1]['end'], 9.0)

    def test_stat_in_another_part_of_page_does_not_prove_declared_excerpt(self):
        url = 'https://example.org/measurements'
        text = 'The trial enrolled 40 participants. Operating costs were unchanged during the full reporting period.'
        source = {'url': url, 'date': '2020-01-01', 'claim': '40 percent lower operating costs',
                  'excerpt': 'Operating costs were unchanged during the full reporting period.'}
        report = audit_live({'sources': [source], 'shots': [{'type': 'stat', 'statValue': 40, 'source_url': url}]},
                            fetch=lambda _: (text, url, 'hash'))
        self.assertFalse(report['ok'])


if __name__ == '__main__':
    unittest.main()
