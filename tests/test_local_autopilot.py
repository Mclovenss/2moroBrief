from datetime import date
import unittest

from scripts.cloud_autopilot import (
    apply_dynamic_slide_types,
    assign_agents_by_domain,
    build_fallback_pinned_comment,
    canonicalize_url,
    detect_verified_quote,
    detect_verified_stat,
    extract_rejected_capture_ids,
    inject_longform_chapters,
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
            with Image.open(s_out) as im_s, Image.open(l_out) as im_l:
                self.assertEqual(im_s.size, (1080, 1920))
                self.assertEqual(im_l.size, (1920, 1080))

    def test_dynamic_verified_stat_and_quote_slides_and_chapters(self):
        import json
        from pathlib import Path
        import tempfile

        stat = detect_verified_stat(
            "Hackers used autonomous AI agents to breach the zero-day flaw in just 11 minutes.",
            "Autonomous agents breached the flaw in eleven minutes.",
        )
        self.assertIsNotNone(stat)
        self.assertEqual(stat["statValue"], 11)
        self.assertEqual(stat["statSuffix"], "minutes")

        quote = detect_verified_quote(
            'Lead researcher stated "this autonomous exploit framework cuts intrusion time from days to minutes" in the report.',
            "Ars Technica",
        )
        self.assertIsNotNone(quote)
        self.assertIn("cuts intrusion time", quote["quoteText"])

        raw_shots = [
            {"type": "evidence", "capture_id": "src_01", "sourceLabel": "ARS", "duration": 6.5},
            {"type": "evidence", "capture_id": "src_02", "sourceLabel": "IBT", "duration": 6.5},
            {"type": "evidence", "capture_id": "src_03", "sourceLabel": "TNW", "duration": 6.5},
            {"type": "evidence", "capture_id": "src_04", "sourceLabel": "HNS", "duration": 6.5},
        ]
        raw_sources = [
            {"url": "https://a.com/1", "publisher": "Ars", "claim": "Opening claim.", "excerpt": "AI frameworks are evolving rapidly across networks."},
            {"url": "https://b.com/2", "publisher": "IBT", "claim": "Agents breached the flaw in eleven minutes.", "excerpt": "Threat actors exploited the zero-day flaw in 11 minutes across servers."},
            {"url": "https://c.com/3", "publisher": "TNW", "claim": "Security teams warned of automated tools.", "excerpt": 'Analysts warned "this autonomous exploit framework changes everything for defenders" today.'},
            {"url": "https://d.com/4", "publisher": "HNS", "claim": "Defenders must patch faster.", "excerpt": "Organizations need continuous automated patching."},
        ]
        shots_s, sources_s = apply_dynamic_slide_types(raw_shots, raw_sources, "short")
        self.assertEqual(shots_s[0]["type"], "evidence")
        self.assertEqual(shots_s[1]["type"], "stat")
        self.assertEqual(shots_s[1]["statValue"], 11)
        self.assertIn("11 minutes", sources_s[1]["claim"])
        # Shorts cap at 1 non-evidence pattern interrupt
        self.assertEqual(sum(1 for s in shots_s if s["type"] != "evidence"), 1)

        shots_l, _ = apply_dynamic_slide_types(raw_shots, raw_sources, "longform")
        self.assertEqual(shots_l[1]["type"], "stat")
        # Beat 2 is adjacent to Beat 1 so skipped; non-adjacent rule respected
        self.assertEqual(shots_l[2]["type"], "evidence")

        with tempfile.TemporaryDirectory() as tmp:
            rd = Path(tmp)
            (rd / "chapters.json").write_text(json.dumps([
                {"seconds": 0, "timestamp": "00:00", "title": "01 · Opening Breach"},
                {"seconds": 45, "timestamp": "00:45", "title": "02 · Autonomous Exploit"},
                {"seconds": 85, "timestamp": "01:25", "title": "03 · Global Defense"},
            ]), encoding="utf-8")
            up = inject_longform_chapters(rd, {"title": "Test", "description": "Summary text."})
            self.assertIn("Chapters:\n00:00 Opening Breach\n00:45 Autonomous Exploit\n01:25 Global Defense", up["description"])

    def test_wave4_split_slide_rescue_hygiene_and_sfx(self):
        import os
        from pathlib import Path
        import tempfile
        import time
        from scripts.maintenance_hygiene import prune_old_intermediates
        from scripts.rescue_underperformers import find_rescue_candidates
        from tools.sfx_assets import generate_all

        # 1. Verify SplitSlide activates on Long-Form beat >= 4
        raw_shots = [
            {"type": "evidence", "capture_id": f"src_{i:02d}", "sourceLabel": f"SRC {i}", "duration": 10.0, "bbox": [100, 100, 800, 200]}
            for i in range(6)
        ]
        raw_sources = [
            {"url": f"https://example{i}.com/a", "publisher": f"PUB {i}", "claim": "Plain claim.", "excerpt": "Plain excerpt without numbers or quotes."}
            for i in range(6)
        ]
        shots_l, _ = apply_dynamic_slide_types(raw_shots, raw_sources, "longform")
        self.assertEqual(shots_l[4]["type"], "split")
        self.assertEqual(shots_l[4]["splitBottomCaptureId"], "src_00")

        # 2. Verify 48h underperformer rescue candidate filtering
        hist = {
            "published": [
                {"date": "2026-11-25", "video_id": "low1", "privacy": "public", "title": "Stalled Short"},
                {"date": "2026-11-25", "video_id": "high1", "privacy": "public", "title": "Winner Short"},
                {"date": "2026-11-29", "video_id": "too_new", "privacy": "public", "title": "Today Short"},
                {"date": "2026-11-24", "video_id": "already", "privacy": "public", "title": "Done", "rescued_at": "2026-11-27T00:00:00+00:00"},
            ]
        }
        stats = {
            "low1": {"views": 8, "title": "Stalled Short"},
            "high1": {"views": 178, "title": "Winner Short"},
            "too_new": {"views": 3, "title": "Today Short"},
            "already": {"views": 5, "title": "Done"},
        }
        cands = find_rescue_candidates(hist, stats, today=date(2026, 11, 29), view_threshold=40)
        self.assertEqual([c["video_id"] for c in cands], ["low1"])

        # 3. Verify 14-day intermediate pruning and 5 SFX WAV generation
        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            old_dir = troot / "2026-11-01_old"
            new_dir = troot / "2026-11-28_new"
            old_dir.mkdir()
            new_dir.mkdir()
            (old_dir / "a.txt").write_text("old")
            (new_dir / "b.txt").write_text("new")
            old_ts = time.time() - 20 * 86400
            os.utime(old_dir, (old_ts, old_ts))
            res = prune_old_intermediates(keep_days=14, dry_run=False, target_dirs=[troot])
            self.assertEqual(res["removed_count"], 1)
            self.assertFalse(old_dir.exists())
            self.assertTrue(new_dir.exists())

            sfx_out = generate_all(troot / "sfx")
            names = {p.name for p in sfx_out}
            self.assertEqual(names, {"paper_whoosh.wav", "cutout_slap.wav", "stat_chime.wav", "hook_thud.wav", "tension_riser.wav"})


if __name__ == "__main__":
    unittest.main()
