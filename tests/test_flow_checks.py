import json
import tempfile
import unittest
from pathlib import Path

from pipeline import (StageError, check_capture_urls, check_shot_relevance, pacing_warnings, preparation_status,
                      update_progress)


class FlowCheckTests(unittest.TestCase):
    def test_pacing_flags_long_hook_long_sentence_and_long_script(self):
        hook = " ".join(["word"] * 13) + "."
        body = " ".join(["word"] * 19) + "."
        warnings = pacing_warnings(" ".join([hook, body] + [" ".join(["word"] * 15) + "."] * 4))
        self.assertTrue(any("opening hook has 13" in w for w in warnings))
        self.assertTrue(any("sentence 2 has 19" in w for w in warnings))
        self.assertTrue(any("target 60 to 75 words" in w for w in warnings))

    def test_on_target_script_is_quiet(self):
        script = " ".join([" ".join(["word"] * 10) + "."] + [" ".join(["word"] * 14) + "."] * 4)
        self.assertEqual(pacing_warnings(script), [])

    def test_two_captures_on_one_url_fail_before_the_run(self):
        caps = [{"id": "a", "url": "https://x.gov/page#one"}, {"id": "b", "url": "https://x.gov/page#two"}]
        with self.assertRaises(StageError):
            check_capture_urls(caps)
        check_capture_urls([{"id": "a", "url": "https://x.gov/1"}, {"id": "b", "url": "https://x.gov/2"}])

    def test_highlight_must_prove_the_spoken_sentence(self):
        brief = {"shotTiming": "sentences",
                 "script": "The labor board ordered Snowflake to reinstate the engineer. Mining burns fossil fuels.",
                 "captures": [{"id": "nlrb", "target_text": "The Board ordered Snowflake to reinstate the fired engineer"},
                              {"id": "wind", "target_text": "Another offshore wind project wrapped up construction"},
                              {"id": "chart", "selector": ".highcharts-container"}],
                 "shots": [{"capture_id": "nlrb", "type": "evidence"}, {"capture_id": "wind", "type": "evidence"}]}
        with self.assertRaises(StageError) as ctx:
            check_shot_relevance(brief)
        self.assertIn("shot 2 (wind)", ctx.exception.detail)
        self.assertNotIn("shot 1", ctx.exception.detail)
        brief["shots"][1] = {"capture_id": "chart", "type": "evidence"}  # selector charts are exempt
        check_shot_relevance(brief)

    def test_numbers_match_across_digits_and_words(self):
        brief = {"shotTiming": "sentences", "script": "OpenAI disclosed six incidents.",
                 "captures": [{"id": "a", "target_text": "OpenAI has disclosed 6 cases"}],
                 "shots": [{"capture_id": "a", "type": "evidence"}]}
        check_shot_relevance(brief)

    def test_progress_counts_attempts_keeps_model_fields_and_reads_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / "production_progress.json").write_text(
                json.dumps({"stage": "asset_preparation", "attempts": 1, "note": "keep"}), encoding="utf-8-sig")
            update_progress(run, "pipeline_running", new_attempt=True, last_error=None)
            update_progress(run, "failed_captures", last_error="boom")
            data = json.loads((run / "production_progress.json").read_text(encoding="utf-8"))
            self.assertEqual((data["attempts"], data["stage"], data["note"]), (2, "failed_captures", "keep"))
            self.assertEqual(preparation_status(run)["progress"]["last_error"], "boom")


if __name__ == "__main__":
    unittest.main()
