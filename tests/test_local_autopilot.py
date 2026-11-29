from datetime import date
import unittest

from scripts.cloud_autopilot import (
    assign_agents_by_domain,
    build_fallback_pinned_comment,
    canonicalize_url,
    extract_rejected_capture_ids,
    is_clean_editorial_excerpt,
    is_offtopic_or_deal,
    pick_lane_and_format,
    select_library_cutouts_per_sentence,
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

    def test_canonicalize_url_strips_bbc_rss_and_utm_params(self):
        self.assertEqual(
            canonicalize_url("https://www.bbc.co.uk/news/articles/cm5y1kk1zgk2o?at_medium=RSS&at_campaign=rss"),
            "https://www.bbc.co.uk/news/articles/cm5y1kk1zgk2o",
        )
        self.assertEqual(
            canonicalize_url("https://www.space.com/test?id=42&utm_source=rss&fbclid=xyz"),
            "https://www.space.com/test?id=42",
        )

    def test_is_offtopic_or_deal_blocks_shopping_gifts_and_politics(self):
        self.assertTrue(is_offtopic_or_deal(
            "https://www.space.com/stargazing/skywatching-kit/your-last-chance-nikon-d850-is-600-dollars-off-this-black-friday",
            "Nikon D850 is $600 off this Black Friday",
        ))
        self.assertTrue(is_offtopic_or_deal(
            "https://www.smithsonianmag.com/innovation/looking-for-a-gift-for-a-curious-kid-these-ten-stem-toys-180989948/",
            "Looking for a gift for a curious kid? These 10 STEM toys make engineering fun",
        ))
        self.assertFalse(is_offtopic_or_deal(
            "https://www.livescience.com/space/asteroids/nasa-flattened-half-of-asteroid-dimorphos",
            "NASA flattened half of asteroid Dimorphos and left a big surprise in space",
        ))

    def test_cutout_lane_gate_never_picks_tech_cutouts_for_space_mystery(self):
        beats = [
            {"claim": "Astronomers spotted an asteroid crater on Dimorphos."},
            {"claim": "A rare triple star system puzzles observers."},
            {"claim": "Space telescopes detect mysterious cosmic radio waves."},
            {"claim": "Deep space probes track interstellar anomalies."},
        ]
        sentences = [b["claim"] for b in beats]
        # Even when all supernatural/space cutouts were recently used, tech-only icons must NOT win
        all_space_recent = {
            "tunguska_meteor.png", "tunguska_trees.png", "radio_telescope_dish.png",
            "oumuamua_asteroid.png", "jwst_hex_mirror.png", "gimbal_sphere_uap.png",
            "ancient_monolith_stone.png", "golden_record.png", "classified_dossier.png",
        }
        chosen = select_library_cutouts_per_sentence("supernatural", beats, sentences, [1, 2, 3], all_space_recent)
        chosen_files = {c["file"] for c in chosen}
        self.assertNotIn("linux_shield.png", chosen_files)
        self.assertNotIn("server_blade.png", chosen_files)
        self.assertEqual(len(chosen_files), 3)

    def test_midday_slot_is_longform_on_sunday_and_short_mon_to_sat(self):
        # 2026-11-29 is Sunday; 2026-11-30 is Monday
        fmt_sun, _ = pick_lane_and_format("midday_longform", None, None, ref_date=date(2026, 11, 29))
        fmt_mon, _ = pick_lane_and_format("midday_longform", None, None, ref_date=date(2026, 11, 30))
        fmt_override, _ = pick_lane_and_format("midday_longform", "longform", None, ref_date=date(2026, 11, 30))
        self.assertEqual(fmt_sun, "longform")
        self.assertEqual(fmt_mon, "short")
        self.assertEqual(fmt_override, "longform")

    def test_extract_rejected_capture_ids_and_fallback_comment(self):
        err = (
            "=== FAILED at stage 'captures': Swarm rejected required captures: "
            "src_01_sciencedaily (REJECTED: Evidence moved during screenshot capture); "
            "src_04_bbc (REJECTED: Page.evaluate: Execution context was destroyed) ==="
        )
        self.assertEqual(extract_rejected_capture_ids(err), ["src_01_sciencedaily", "src_04_bbc"])
        q = build_fallback_pinned_comment("Project Azorian CIA Submarine Mission", "conspiracy")
        self.assertIn("Project Azorian", q)
        self.assertIn("?", q)

    def test_broadcast_thumbnail_composer_renders_both_formats_and_catalog_valid(self):
        import json
        from pathlib import Path
        import tempfile
        from PIL import Image
        from tools.cutout_assets import validate_asset_file
        from tools.thumbnail_composer import compose_broadcast_thumbnail

        root = Path(__file__).resolve().parent.parent
        catalog = json.loads((root / "library" / "cutouts" / "catalog.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(catalog), 39)
        for item in catalog:
            p = root / "library" / "cutouts" / item["file"]
            self.assertTrue(p.is_file(), f"Missing cutout file: {p}")
            validate_asset_file(p)

        with tempfile.TemporaryDirectory() as tmp:
            s_out = Path(tmp) / "short.jpg"
            l_out = Path(tmp) / "long.jpg"
            sample_cutout = root / "library" / "cutouts" / "antikythera_gears.png"
            compose_broadcast_thumbnail(s_out, ["ANCIENT GREEK", "COMPUTER MYSTERY"], sample_cutout, "short", "supernatural")
            compose_broadcast_thumbnail(l_out, ["PROJECT AZORIAN", "DEEP SEA FILES"], sample_cutout, "longform", "conspiracy")
            self.assertEqual(Image.open(s_out).size, (1080, 1920))
            self.assertEqual(Image.open(l_out).size, (1920, 1080))


if __name__ == "__main__":
    unittest.main()
