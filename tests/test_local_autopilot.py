import unittest

from scripts.cloud_autopilot import (
    assign_agents_by_domain,
    is_clean_editorial_excerpt,
    slot_already_published_today,
)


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

    def test_is_clean_editorial_excerpt_rejects_boilerplate_and_keeps_journalism(self):
        self.assertFalse(is_clean_editorial_excerpt(
            "When you purchase through links on our site, we may earn an affiliate commission. Here's how it works."
        ))
        self.assertFalse(is_clean_editorial_excerpt(
            "Email Powered by Salesforce Marketing Cloud (Privacy Notice / Terms & Conditions) Subscribe now."
        ))
        self.assertFalse(is_clean_editorial_excerpt(
            "Materials provided by Universe Today. Original written by Mark Thompson. Note: Content may be edited."
        ))
        self.assertTrue(is_clean_editorial_excerpt(
            "Dragonfly, the first-of-its-kind rotorcraft to explore another world, will launch to Saturn's moon Titan."
        ))

    def test_assign_agents_by_domain_keeps_same_domain_on_one_harvester(self):
        items = [
            {"domain": "theguardian.com", "url": "https://www.theguardian.com/a"},
            {"domain": "npr.org", "url": "https://www.npr.org/1"},
            {"domain": "npr.org", "url": "https://www.npr.org/2"},
            {"domain": "theguardian.com", "url": "https://www.theguardian.com/b"},
            {"domain": "arstechnica.com", "url": "https://arstechnica.com/1"},
        ]
        assigned = assign_agents_by_domain(items)
        self.assertEqual(assigned[0], assigned[3])
        self.assertEqual(assigned[1], assigned[2])
        self.assertNotEqual(assigned[0], assigned[1])
        self.assertNotEqual(assigned[1], assigned[4])


if __name__ == "__main__":
    unittest.main()
