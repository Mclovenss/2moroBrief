import copy
import json
import tempfile
import unittest
from pathlib import Path

from tools.story_plan import build_story_plan, write_story_plan
from tools.production_review import build_review


class StoryPlanTests(unittest.TestCase):
    def test_partial_brief_is_actionable_without_assets_or_network(self):
        report = build_story_plan({'script': 'Working people deserve clear evidence.'})
        self.assertEqual(report['status'], 'needs_editorial_review')
        self.assertTrue(any('primary sources' in x for x in report['issues']))
        self.assertTrue(any('add a shot' in x for x in report['issues']))
        self.assertEqual(report['beats'][0]['role'], 'Hook / stakes')

    def test_measured_timeline_replaces_estimates_without_mutating_input(self):
        brief = {'script': 'One clear sentence. Another clear sentence.', 'shots': [{}, {}]}
        original = copy.deepcopy(brief)
        report = build_story_plan(brief, [{'duration': 4.3}, {'duration': 8.4}])
        self.assertEqual(report['timing'], 'measured')
        self.assertEqual(report['duration'], 12.7)
        self.assertEqual(report['beats'][1]['start'], 4.3)
        self.assertTrue(any('8.4s hold' in x for x in report['warnings']))
        self.assertEqual(brief, original)

    def test_duplicate_evidence_and_unattributed_quote_are_flagged(self):
        report = build_story_plan({'script': 'First sentence. Second sentence.',
                                   'captures': [{'id': 'a', 'url': 'https://example.org/a', 'target_text': 'First sentence'}],
                                   'shots': [{'capture_id': 'a'}, {'capture_id': 'a', 'type': 'quote', 'quoteText': 'Words'}]})
        for fragment in ('reused', 'speaker', 'source_url'):
            self.assertTrue(any(fragment in x for x in report['issues']))

    def test_plan_files_are_handoff_artifacts_not_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = write_story_plan({'script': 'A short hook.'}, tmp)
            self.assertIn('Planning advice only', Path(tmp, 'story_plan.md').read_text(encoding='utf-8'))
            self.assertEqual(json.loads(Path(tmp, 'story_plan.json').read_text())['input_sha256'], report['input_sha256'])
            self.assertFalse(Path(tmp, 'brief.json').exists())

    def test_bad_partial_shape_has_clear_error(self):
        for brief in ([], {'shots': 'bad'}, {'sources': [None]}, {'script': 4}):
            with self.assertRaises(ValueError):
                build_story_plan(brief)

    def test_review_contains_timed_listening_and_mix_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, 'alignment_report.json').write_text(json.dumps({'low_confidence_words': [{'text': 'name', 'start': 4.2}]}))
            Path(tmp, 'audio_master_report.json').write_text(json.dumps({'measured_output': {'input_i': '-10', 'input_tp': '-0.2'}}))
            result = build_review(tmp, [{'duration': 4}, {'duration': 9}], [])
            self.assertEqual(result['status'], 'needs_editorial_review')
            flags = result['priorities']
            self.assertEqual(next(x for x in flags if x['area'] == 'pacing')['at_seconds'], 4)
            self.assertEqual(next(x for x in flags if x['area'] == 'speech')['at_seconds'], 4.2)
            self.assertEqual(len([x for x in flags if x['area'] == 'audio']), 2)
            self.assertTrue(Path(tmp, 'review_checklist.md').exists())


if __name__ == '__main__':
    unittest.main()
