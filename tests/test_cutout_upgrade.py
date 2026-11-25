import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
from tools.cutout_assets import inspect_asset, prepare_art, stage_art
from tools.cutout_plan import write_cutout_plan
from tools.cutouts import assign_placements, resolve_timing
from tools.production_review import review_priorities


class CutoutUpgradeTests(unittest.TestCase):
    def subject(self):
        image = Image.new('RGBA', (1024, 1024))
        ImageDraw.Draw(image).ellipse((200, 150, 824, 874), fill='teal')
        return image

    def test_faint_stray_pixel_no_longer_shrinks_subject_and_original_is_untouched(self):
        image = self.subject(); image.putpixel((0, 0), (255, 255, 255, 1))
        before = image.tobytes()
        quality = inspect_asset(image)
        art, _, rect = prepare_art(image, quality, 448)
        self.assertEqual(quality['fit_bbox'], [200, 150, 825, 875])
        self.assertLess(art.width, 700)
        self.assertGreater(rect[3], 320)
        self.assertTrue(any('Nearly transparent' in w for w in quality['warnings']))
        self.assertEqual(image.tobytes(), before)

    def test_antialias_fringe_is_not_a_warning_but_real_source_clipping_is(self):
        image = self.subject(); image.putpixel((199, 150), (0, 0, 0, 1))
        self.assertEqual(inspect_asset(image)['warnings'], [])
        ImageDraw.Draw(image).rectangle((0, 150, 250, 874), fill='teal')
        self.assertTrue(any('source edge' in w for w in inspect_asset(image)['warnings']))

    def test_paper_fills_enclosed_holes_without_filling_exterior_or_changing_art(self):
        image = self.subject()
        ImageDraw.Draw(image).ellipse((350, 350, 674, 674), fill=(0, 0, 0, 0))
        art, paper, rect = prepare_art(image, inspect_asset(image), 448)
        self.assertEqual(art.getpixel((art.width // 2, art.height // 2))[3], 0)
        center_px = paper.getpixel((448, 392))
        self.assertEqual(center_px[3], 255)
        self.assertTrue(all(abs(c - ref) <= 6 for c, ref in zip(center_px[:3], (246, 241, 229))))
        self.assertEqual(paper.getpixel((0, 0))[3], 0)
        box = paper.getchannel('A').getbbox()
        self.assertGreater(box[0], 0); self.assertGreater(box[1], 0)
        self.assertLess(box[2], paper.width); self.assertLess(box[3], paper.height)
        self.assertGreater(rect[0], 24)

    def test_solo_width_changes_without_moving_two_card_lanes_into_each_other(self):
        brief = {'script': 'A simple design.', 'slug': 'fixture'}
        def plan(shot, start):
            return {'shot': shot, 'start': start, 'duration': 3, 'sha256': str(start), 'narrationPhrase': str(start)}
        plans = assign_placements(brief, [plan(0, 1), plan(1, 1), plan(1, 2)])
        self.assertEqual(plans[0]['placement']['width'], 448)
        left, right = sorted([p['placement'] for p in plans[1:]], key=lambda p: p['x'])
        self.assertLess(left['x'] + left['width'], right['x'])
        self.assertLessEqual(right['x'] + right['width'], 916)
        self.assertEqual(plans, assign_placements(brief, copy.deepcopy(plans)))

    def test_exit_does_not_start_until_last_phrase_word_ends_at_frame_precision(self):
        for onset in range(30, 40):
            end = onset + 89
            brief = {'shots': [{'frames': 240}], 'captions': [{'timing': 'aligned', 'words': [
                {'text': 'A subject', 'startFrame': onset, 'endFrame': end}]}]}
            plan = {'file': 'subject.png', 'shot': 0, 'narrationPhrase': 'A subject', 'duration': 2}
            result = resolve_timing(brief, [plan])[0]
            exit_frame = round(result['start'] * 30) + round(result['duration'] * 30) - 8
            self.assertGreaterEqual(exit_frame, end)
            self.assertGreater(result['steadyHoldSeconds'], 1.2)

    def test_uncoverable_phrase_still_fails_instead_of_shortening_proof_hold(self):
        brief = {'shots': [{'frames': 180}], 'captions': [{'timing': 'aligned', 'words': [
            {'text': 'A subject', 'startFrame': 90, 'endFrame': 175}]}]}
        plan = {'file': 'subject.png', 'shot': 0, 'narrationPhrase': 'A subject', 'duration': 3}
        with self.assertRaises(ValueError):
            resolve_timing(brief, [plan])

    def test_staged_layers_have_content_and_style_paths_and_preserve_native_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root / 'cutouts').mkdir()
            image = self.subject(); path = root / 'cutouts/subject.png'; image.save(path)
            original = path.read_bytes()
            plan = {'file': 'subject.png', 'sha256': hashlib.sha256(original).hexdigest(),
                    'quality': inspect_asset(image), 'placement': {'width': 448, 'height': 400}}
            stage_art(plan, root, root / 'public')
            self.assertTrue((root / 'public' / plan['paperSrc']).exists())
            first = plan['src']; plan['placement']['width'] = 368
            stage_art(plan, root, root / 'public')
            self.assertNotEqual(first, plan['src'])
            self.assertEqual(path.read_bytes(), original)

    def test_generation_handoff_and_quality_flags_reach_existing_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = write_cutout_plan({'cutouts': [{'subject': 'Tree', 'file': 'tree.png',
                         'narrationPhrase': 'A growing tree', 'purpose': 'Explain the growing tree', 'shot': 0}]}, root)
            prompt = report['assets'][0]['prompt']
            self.assertIn('A growing tree', prompt)
            self.assertIn('actual alpha', prompt)
            self.assertIn('real photograph', report['assets'][0]['reference_requirement'])
            (root / 'cutout_quality.json').write_text(json.dumps({'cutouts': [
                {'subject': 'Tree', 'shot': 1, 'at_seconds': 1.5, 'warnings': ['Inspect clipped branches.']}]}))
            priorities = review_priorities(root, [{'duration': 5}])
            flag = next(p for p in priorities if p['area'] == 'cutout')
            self.assertEqual(flag['at_seconds'], 1.5)
            self.assertIn('Tree', flag['action'])
