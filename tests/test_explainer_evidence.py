"""Evidence gate (every lane): captures target the proving passage or a chart, sources carry an excerpt.
Plus the non-fatal shot-plan warnings and the per-shot retention math."""
import unittest

import pipeline


class EvidenceTargetTests(unittest.TestCase):
    caps = [{"id": "a", "url": "https://example.org", "target_text": "to each according to his needs"}]
    srcs = [{"claim": "c", "publisher": "p", "url": "https://example.org", "date": "1875-01-01", "excerpt": "to each according to his needs"}]

    def test_requires_target_text_or_chart_selector_and_excerpt_in_every_lane(self):
        for lane in ("explainer", "politics", "ai", "future"):
            pipeline.check_evidence_targets(self.caps, self.srcs, lane=lane)
            pipeline.check_evidence_targets([{"id": "a", "url": "https://example.org", "selector": ".highcharts-container"}], self.srcs, lane=lane)
            with self.assertRaisesRegex(pipeline.StageError, "target_text"):
                pipeline.check_evidence_targets([{"id": "a", "url": "https://example.org", "selector": "h1"}], self.srcs, lane=lane)
            with self.assertRaisesRegex(pipeline.StageError, "target_text"):
                pipeline.check_evidence_targets([{"id": "a", "url": "https://example.org", "selector": "p.title"}], self.srcs, lane=lane)
            with self.assertRaisesRegex(pipeline.StageError, "excerpt"):
                pipeline.check_evidence_targets(self.caps, [{**self.srcs[0], "excerpt": " "}], lane=lane)


class ShotPlanWarningTests(unittest.TestCase):
    def brief(self, **over):
        b = {"shotTiming": "sentences",
             "script": "Judges ruled the program legal.\n\nIt reaches nine hundred thousand homes.",
             "captures": [{"id": "x", "target_text": "Judge rules EPA illegally terminated solar program"},
                          {"id": "y", "target_text": "Judge rules the EPA illegally terminated the solar program"}],
             "shots": [{"type": "evidence", "camera": {"move": "static"}}, {"type": "evidence", "camera": {"move": "static"}}]}
        b.update(over)
        return b

    def test_flags_number_sentence_duplicate_targets_and_all_static(self):
        w = "\n".join(pipeline.warn_shot_plan(self.brief()))
        self.assertIn("sentence 2 speaks a number", w)
        self.assertIn("nearly the same text", w)
        self.assertIn("camera 'static'", w)

    def test_quiet_when_plan_is_sound(self):
        b = self.brief(captures=[{"id": "x", "target_text": "Judge rules program termination illegal"},
                                 {"id": "y", "target_text": "The program funds rooftop solar for low income households"}],
                       shots=[{"type": "evidence"}, {"type": "stat"}])
        self.assertEqual(pipeline.warn_shot_plan(b), [])


class RetentionMathTests(unittest.TestCase):
    def test_per_shot_means_and_drop(self):
        from tools.retention_report import per_shot
        curve = [(i / 10, 1.0 - i / 10) for i in range(10)]  # linear decay over the video
        rows = per_shot(curve, [{"text": "a", "dur": 5}, {"text": "b", "dur": 5}])
        self.assertEqual([r["shot"] for r in rows], [1, 2])
        self.assertAlmostEqual(rows[0]["mean_watch_ratio"], 0.8)
        self.assertAlmostEqual(rows[1]["mean_watch_ratio"], 0.3)
        self.assertAlmostEqual(rows[0]["drop"], 0.4)


if __name__ == "__main__":
    unittest.main()
