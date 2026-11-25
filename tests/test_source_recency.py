"""News is current-calendar-week only; explainers keep their dated evergreen exception."""
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pipeline


def src(days_old, today):
    return {"claim": "c", "publisher": "p", "url": "https://example.org", "date": (today - timedelta(days=days_old)).isoformat()}


class RecencyTests(unittest.TestCase):
    today = date(2026, 9, 16)

    def test_week_old_and_future_sources_rejected(self):
        with self.assertRaisesRegex(pipeline.StageError, "8 days old"):
            pipeline.check_source_recency([src(0, self.today), src(8, self.today)], today=self.today)
        with self.assertRaisesRegex(pipeline.StageError, "future"):
            pipeline.check_source_recency([src(-1, self.today)], today=self.today)
        with self.assertRaisesRegex(pipeline.StageError, "ISO"):
            pipeline.check_source_recency([{"date": "Sept 15", "publisher": "p"}], today=self.today)

    def test_sources_inside_window_pass(self):
        pipeline.check_source_recency([src(0, self.today), src(1, self.today), src(2, self.today)], today=self.today)

    def test_previous_week_rejected_even_when_less_than_seven_days_old(self):
        for today, age in ((self.today, 3), (date(2026, 9, 21), 1), (date(2027, 1, 4), 1)):
            with self.subTest(today=today), self.assertRaisesRegex(pipeline.StageError, 'calendar week'):
                pipeline.check_source_recency([src(age, today)], today=today)
        # Calendar year changes inside a single ISO week are still eligible.
        pipeline.check_source_recency([src(1, date(2027, 1, 1))], today=date(2027, 1, 1))

    def test_standalone_validator_uses_today_not_saved_brief_date(self):
        from tools.verify_sources import verify_brief_claims
        class FixedDate(date):
            @classmethod
            def today(cls):
                return cls(2026, 9, 16)
        with tempfile.TemporaryDirectory() as tmp, patch('datetime.date', FixedDate):
            file = Path(tmp) / 'brief.json'
            for age, lane, expected in ((0, 'ai', True), (3, 'ai', False), (-1, 'ai', False),
                                        (90, 'ai', False), (90, 'explainer', True), (-1, 'explainer', False)):
                brief = {'script': 'A verified claim.', 'date': '2020-01-01', 'lane': lane,
                         'sources': [src(age, self.today)], 'shots': []}
                file.write_text(json.dumps(brief))
                self.assertEqual(verify_brief_claims(file)['ok'], expected, (age, lane))

    def test_explainer_lane_is_evergreen_but_still_needs_real_dates(self):
        pipeline.check_source_recency([src(3650, self.today), src(90, self.today)], today=self.today, lane="explainer")
        with self.assertRaisesRegex(pipeline.StageError, "future"):
            pipeline.check_source_recency([src(-1, self.today)], today=self.today, lane="explainer")
        with self.assertRaisesRegex(pipeline.StageError, "ISO"):
            pipeline.check_source_recency([{"date": "1848", "publisher": "p"}], today=self.today, lane="explainer")


if __name__ == "__main__":
    unittest.main()
