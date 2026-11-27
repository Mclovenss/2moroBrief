import unittest

from scripts.cloud_autopilot import slot_already_published_today


class LocalAutopilotGuardTests(unittest.TestCase):
    def test_slot_already_published_today_detects_live_upload(self):
        history = {
            "version": 1,
            "published": [
                {
                    "date": "2026-11-26",
                    "slot": "morning_short",
                    "privacy": "public",
                    "video_id": "abc123",
                    "url": "https://youtube.com/watch?v=abc123",
                },
                {
                    "date": "2026-11-26",
                    "slot": "midday_longform",
                    "privacy": "dry_run",
                    "video_id": None,
                },
            ],
        }
        hit = slot_already_published_today(history, "morning_short", today_str="2026-11-26")
        self.assertIsNotNone(hit)
        self.assertEqual(hit["video_id"], "abc123")
        # Dry runs and other dates/slots do not block publishing
        self.assertIsNone(slot_already_published_today(history, "midday_longform", today_str="2026-11-26"))
        self.assertIsNone(slot_already_published_today(history, "afternoon_short", today_str="2026-11-26"))
        self.assertIsNone(slot_already_published_today(history, "morning_short", today_str="2026-11-27"))


if __name__ == "__main__":
    unittest.main()
