import copy
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from tools.cutouts import validate_cutouts, stage_cutouts, assign_placements
from unittest.mock import patch


class CutoutTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'cutouts').mkdir()
        self.asset = self.root / 'cutouts/dna.png'
        self.make_asset('cyan')
        self.brief = {'script': 'Human DNA. Helping researchers.', 'shots': [{'type': 'evidence', 'duration': 8, 'frames':252}, {'type':'evidence','duration':8,'frames':240}], 'captions':[{'timing':'aligned','words':[{'text':'Human','startFrame':30,'endFrame':40},{'text':'DNA.','startFrame':40,'endFrame':60},{'text':'Helping','startFrame':300,'endFrame':315},{'text':'researchers.','startFrame':315,'endFrame':345}]}], 'cutouts': [
            {'file': 'dna.png', 'subject': 'DNA', 'purpose': 'Introduce the topic',
             'provenance': 'Synthetic test fixture', 'shot': 0, 'narrationPhrase': 'Human DNA', 'duration': 3}]}
        self.brief['cutouts'].append({**self.brief['cutouts'][0], 'file':'research.png','shot':1,'narrationPhrase':'Helping researchers'})
        im=Image.new('RGBA',(1024,1024)); ImageDraw.Draw(im).rectangle((90,90,400,400),fill='orange'); im.save(self.root/'cutouts/research.png')
        self.brief['script'] += ' A tree.'
        self.brief['shots'].append({'type': 'evidence', 'duration': 8, 'frames': 240})
        self.brief['captions'][0]['words'].append({'text': 'A tree.', 'startFrame': 510, 'endFrame': 540})
        self.brief['cutouts'].append({**self.brief['cutouts'][0], 'file': 'tree.png', 'subject': 'Tree',
                                     'shot': 2, 'narrationPhrase': 'A tree'})
        im=Image.new('RGBA',(1024,1024)); ImageDraw.Draw(im).rectangle((100,100,600,600),fill='green'); im.save(self.root/'cutouts/tree.png')

    def make_asset(self, color):
        im = Image.new('RGBA', (1024, 1024))
        ImageDraw.Draw(im).ellipse((80, 80, 432, 432), fill=color)
        im.save(self.asset)

    def test_required_even_when_disabled(self):
        for value in (None, [], False, self.brief['cutouts'][:1], self.brief['cutouts'][:2], self.brief['cutouts'] * 3):
            self.brief['cutouts'] = value
            with self.assertRaises(ValueError):
                validate_cutouts(self.brief, self.root)

    def test_opaque_and_empty_assets_fail(self):
        for color in ((0, 0, 0, 255), (0, 0, 0, 0)):
            Image.new('RGBA', (1024, 1024), color).save(self.asset)
            with self.assertRaises(ValueError):
                validate_cutouts(self.brief, self.root)

    def test_count_boundaries_three_through_six(self):
        self.assertEqual(len(validate_cutouts(self.brief, self.root)), 3)
        for i in range(3, 7):
            phrase = f'Object {i}'
            self.brief['script'] += ' ' + phrase + '.'
            filename = f'object_{i}.png'
            im = Image.new('RGBA', (1024, 1024))
            ImageDraw.Draw(im).rectangle((100, 100, 600, 600), fill=(i * 30, 20, 30, 255))
            im.save(self.root / 'cutouts' / filename)
            self.brief['cutouts'].append({**self.brief['cutouts'][0], 'file': filename, 'narrationPhrase': phrase})
            if i < 6:
                self.assertEqual(len(validate_cutouts(self.brief, self.root)), i + 1)
            else:
                with self.assertRaisesRegex(ValueError, '3-6'):
                    validate_cutouts(self.brief, self.root)

    def test_low_resolution_cutout_fails_even_with_real_alpha(self):
        with Image.open(self.asset) as source:
            small = source.resize((512, 512))
        small.save(self.asset)
        with self.assertRaisesRegex(ValueError, '1024px'):
            validate_cutouts(self.brief, self.root)

    def test_positions_are_repeatable_and_protect_evidence_and_ui(self):
        slots = set()
        for n in range(30):
            brief = {**self.brief, 'slug': f'video-{n}'}
            plans = [{'shot': i, 'sha256': str(i), 'narrationPhrase': str(i)} for i in range(4)]
            first = assign_placements(brief, copy.deepcopy(plans))
            self.assertEqual(first, assign_placements(brief, copy.deepcopy(plans)))
            previous = None
            for p in first:
                box = p['placement']
                self.assertNotEqual(box['slot'], previous)
                self.assertGreaterEqual(box['x'], 40)
                self.assertLessEqual(box['x'] + box['width'], 916)
                self.assertGreaterEqual(box['y'], 64)
                self.assertLessEqual(box['y'] + box['height'], 472)
                slots.add(box['slot'])
                previous = box['slot']
        self.assertEqual(slots, {'left', 'center', 'right'})

    def test_paths_timing_provenance_and_layout(self):
        for key, value in [('file', '../dna.png'), ('duration', float('nan')),
                           ('duration', 8), ('shot', True), ('provenance', ''), ('narrationPhrase', 'unspoken phrase')]:
            brief = copy.deepcopy(self.brief)
            brief['cutouts'][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_cutouts(brief, self.root)
        self.brief['shots'][0]['type'] = 'full_bleed'
        with self.assertRaises(ValueError):
            validate_cutouts(self.brief, self.root)

    def test_measured_timing_is_revalidated(self):
        validate_cutouts(self.brief, self.root)
        self.brief['shots'][0]['duration'] = 2
        with self.assertRaises(ValueError):
            stage_cutouts(self.brief, self.root, self.root / 'public')

    def test_changed_pixels_change_renderer_props_and_staged_path(self):
        first = stage_cutouts(self.brief, self.root, self.root / 'public')[0]
        self.assertTrue((self.root / 'public' / first['src']).is_file())
        self.make_asset('magenta')
        second = stage_cutouts(self.brief, self.root, self.root / 'public')[0]
        self.assertNotEqual(first['src'], second['src'])
        self.assertEqual(self.brief['shots'][0]['cutouts'][0]['sha256'], second['sha256'])
        self.assertEqual(json.loads((self.root / 'cutout_manifest.json').read_text())['status'], 'validated')

    def test_preview_samples_active_cutout_after_transition_overlap(self):
        import pipeline
        project = self.root / 'renderer'
        (project / 'src').mkdir(parents=True)
        shots = [{'frames': 252, 'duration': 8},
                 {'frames': 240, 'duration': 8, 'cutout': {'start': .8, 'duration': 3}}]
        def still(frame, path, brief):
            Image.new('RGB', (108, 192), 'navy').save(path)
        with patch.object(pipeline, 'REMOTION_PROJECT', project), patch.object(pipeline, 'run_remotion_still', still):
            previews = pipeline.preview_shot_frames(self.root, shots)
        active = [p for p in previews if p['tag'] == 'cutout']
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]['shot_index'], 2)
        self.assertEqual(active[0]['frame'], 240 + round(2.3 * 30))
        review = json.loads((self.root / 'quality_review.json').read_text())
        self.assertEqual(review['cutout_previews'], [active[0]['png_path']])

    def test_narration_anchor_controls_onset_and_reports_precision(self):
        plans=stage_cutouts(self.brief,self.root,self.root/'public')
        self.assertAlmostEqual(plans[1]['start'],1.88)
        self.assertEqual(plans[1]['narrationStartFrame'],300)
        self.assertEqual(plans[1]['timing'],'aligned')
        self.brief['captions'][0]['timing']='estimated'
        self.assertEqual(stage_cutouts(self.brief,self.root,self.root/'public')[0]['timing'],'estimated')

    def test_phrase_in_wrong_shot_fails(self):
        self.brief['cutouts'][0]['narrationPhrase']='Helping researchers'
        with self.assertRaisesRegex(ValueError,'outside'):
            stage_cutouts(self.brief,self.root,self.root/'public')

    def test_multiple_cutouts_same_scene_stage_without_overwriting(self):
        self.brief['cutouts'][1]['shot'] = 0
        self.brief['captions'][0]['words'][2].update(startFrame=60, endFrame=70)
        self.brief['captions'][0]['words'][3].update(startFrame=70, endFrame=90)
        plans = stage_cutouts(self.brief, self.root, self.root / 'public')
        self.assertEqual(len(self.brief['shots'][0]['cutouts']), 2)
        self.assertEqual({p['placement']['slot'] for p in plans if p['shot'] == 0}, {'left', 'right'})
        self.assertNotIn('cutout', self.brief['shots'][0])
        self.assertEqual(len(stage_cutouts(self.brief, self.root, self.root / 'public')), 3)
        self.assertEqual(len(self.brief['shots'][0]['cutouts']), 2)

    def test_three_simultaneous_cutouts_rejected_but_sequential_allowed(self):
        plans = [{'shot': 0, 'sha256': str(i), 'narrationPhrase': str(i),
                  'start': 1, 'duration': 2} for i in range(3)]
        with self.assertRaisesRegex(ValueError, 'At most two'):
            assign_placements(self.brief, copy.deepcopy(plans))
        plans[2]['start'] = 3
        placed = assign_placements(self.brief, plans)
        self.assertEqual(len(placed), 3)

    def test_multi_cutout_preview_includes_each_asset_and_overlap(self):
        import pipeline
        project = self.root / 'renderer'
        (project / 'src').mkdir(parents=True)
        shots = [{'frames': 240, 'duration': 8, 'cutouts': [
            {'start': 1, 'duration': 3}, {'start': 2, 'duration': 3}]}]
        def still(frame, path, brief):
            Image.new('RGB', (108, 192), 'navy').save(path)
        with patch.object(pipeline, 'REMOTION_PROJECT', project), patch.object(pipeline, 'run_remotion_still', still):
            previews = pipeline.preview_shot_frames(self.root, shots)
        active = {p['tag']: p['frame'] for p in previews if p['tag'].startswith('cutout')}
        self.assertEqual(active, {'cutout_1': 75, 'cutout_2': 105, 'cutout_pair_1_2': 90})
        review = json.loads((self.root / 'quality_review.json').read_text())
        self.assertEqual(len(review['cutout_previews']), 3)


class CutoutTimingMessageTests(unittest.TestCase):
    def test_late_phrase_error_names_cutout_and_fitting_words(self):
        from tools.cutouts import resolve_timing
        words = [{'text': t, 'startFrame': f, 'endFrame': f + 10}
                 for t, f in [('Early', 30), ('words', 60), ('then', 150), ('late', 200), ('robot.', 220)]]
        brief = {'shots': [{'frames': 240}], 'captions': [{'timing': 'aligned', 'words': words}]}
        plan = {'file': 'robot.png', 'shot': 0, 'narrationPhrase': 'robot', 'duration': 3}
        with self.assertRaises(ValueError) as ctx:
            resolve_timing(brief, [plan])
        message = str(ctx.exception)
        self.assertIn('robot.png', message)
        self.assertIn('must start by 5.72s', message)
        self.assertIn("'Early words then'", message)
