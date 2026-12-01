from datetime import date
import unittest

from scripts.cloud_autopilot import (
    _safe_grounding_fallback,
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
    is_passage_on_topic,
    pick_lane_and_format,
    reorder_verified_for_beats,
    sanitize_spoken_sentence,
    score_paragraph_relevance,
    select_library_cutouts_per_sentence,
    slot_already_published_today,
    validate_story_coherence,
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

    def test_storytelling_filters_bios_promos_dangling_endings_and_reorders_beats(self):
        # 1. Exact real-world leaks from Nov 29 Shorts must now be blocked at probe time
        haley_bio = (
            "Haley Zaremba is an energy journalist and researcher with more than a decade "
            "of professional experience covering global energy systems and climate policy."
        )
        earthsky_ad = (
            "The 2027 lunar calendar from EarthSky is now available! See the moon's phase "
            "for every day of the year. Makes a great gift! Order yours today."
        )
        clean_fusion = (
            "A record-breaking tokamak experiment sustained superheated fusion plasma for "
            "more than six minutes, pushing commercial star power closer to reality."
        )
        self.assertFalse(is_clean_editorial_excerpt(haley_bio))
        self.assertFalse(is_clean_editorial_excerpt(earthsky_ad))
        self.assertTrue(is_clean_editorial_excerpt(clean_fusion))

        # 2. Topic-relevance scoring prefers concrete on-topic journalism over generic tail paragraphs
        generic_tail = (
            "Many observers around the world continue watching these developments closely "
            "as public discussions unfold over the coming months."
        )
        sc_good = score_paragraph_relevance(
            clean_fusion,
            topic_hint="nuclear fusion tokamak plasma breakthrough",
            article_title="Tokamak sustains fusion plasma record",
            position_ratio=0.15,
        )
        sc_tail = score_paragraph_relevance(
            generic_tail,
            topic_hint="nuclear fusion tokamak plasma breakthrough",
            article_title="Tokamak sustains fusion plasma record",
            position_ratio=0.90,
        )
        self.assertGreater(sc_good, sc_tail + 5.0)

        # 3. Narrative arc reordering keeps verified sources and beats in strict lockstep
        verified = [
            {"capture_id": "src_01_a", "target_text": "Source A"},
            {"capture_id": "src_02_b", "target_text": "Source B"},
            {"capture_id": "src_03_c", "target_text": "Source C"},
            {"capture_id": "src_04_d", "target_text": "Source D"},
        ]
        reordered_beats = [
            {"capture_id": "src_03_c", "spoken_sentence": "Hook from C."},
            {"capture_id": "src_01_a", "spoken_sentence": "Evidence from A."},
            {"capture_id": "src_04_d", "spoken_sentence": "Twist from D."},
            {"capture_id": "src_02_b", "spoken_sentence": "Payoff from B."},
        ]
        v_out, b_out = reorder_verified_for_beats(verified, reordered_beats)
        self.assertEqual([v["capture_id"] for v in v_out], ["src_03_c", "src_01_a", "src_04_d", "src_02_b"])
        self.assertEqual([b["capture_id"] for b in b_out], ["src_03_c", "src_01_a", "src_04_d", "src_02_b"])

        # 4. Coherence validator catches dangling endings, negative Beat 1 hooks, robotic transitions
        bad_excerpts = [
            "US lawmakers say hearings are not bringing little green men to Congress.",
            "Pentagon infrared videos captured fast-moving objects over military ranges.",
            "Investigators reviewed hundreds of military sighting reports with limited data.",
            "A tokamak reactor produced a record amount of fusion energy right before shutdown.",
        ]
        bad_sents = [
            "US lawmakers are not bringing little green men.",
            "Meanwhile Pentagon infrared videos showed objects over military ranges.",
            "Now an investigator reviewed hundreds of sighting reports with limited data.",
            "Recently a tokamak reactor produced a record amount of energy right before.",
        ]
        issues = validate_story_coherence(bad_sents, bad_excerpts, video_format="short")
        joined = " | ".join(issues)
        self.assertIn("flat negative", joined)
        self.assertIn("robotic disjoint opener", joined)
        self.assertIn("dangling cut-off word 'before'", joined)

        # 5. Clean 4-beat documentary arc passes with zero issues
        good_excerpts = [
            "Declassified Navy sensor logs recorded an unexplained object accelerating above the Pacific Ocean.",
            "Pentagon analysts confirmed multiple military infrared cameras tracked the craft across restricted airspace.",
            "Despite hundreds of official sighting reports, investigators still lack enough sensor telemetry to explain every case.",
            "Lawmakers now demand full transparency from defense agencies as new declassified archives enter public review.",
        ]
        good_sents = [
            "Navy sensors tracked an unexplained object over the Pacific Ocean.",
            "Inside those Pentagon files, military infrared cameras locked onto the craft across restricted airspace.",
            "Yet despite hundreds of official reports, investigators still lack telemetry to explain every case.",
            "Now lawmakers are pushing defense agencies for full transparency as more declassified archives open.",
        ]
        self.assertEqual(validate_story_coherence(good_sents, good_excerpts, video_format="short"), [])

        # 6. Sanitizer enforces single-sentence continuity & safe fallback trims dangling words
        self.assertEqual(
            sanitize_spoken_sentence("U.S. officials released 12 files. More arrived later."),
            "US officials released twelve files, More arrived later.",
        )
        fb = _safe_grounding_fallback(
            "Recently a tokamak reactor produced a record amount of plasma energy right before the sudden shutdown occurred.",
            max_words=13,
        )
        self.assertFalse(fb.rstrip(".").split()[-1].lower() in {"before", "after", "while", "because", "and", "the"})

    def test_topic_cutout_fetcher_title_scoring_and_quality_gates(self):
        from pathlib import Path
        import tempfile
        from PIL import Image, ImageDraw
        from tools.topic_cutout_fetcher import _check_cutout_quality, _score_candidate_title

        # Bare person portrait name must be rejected when searching for an aircraft/prop
        self.assertLess(_score_candidate_title("Richard G. Ewers", "F/A-18 Hornet fighter jet", "Pentagon UAP"), 0)
        self.assertGreater(
            _score_candidate_title("US Navy F-A-18F Super Hornet launches off USS Nimitz", "F/A-18 Hornet fighter jet", "Pentagon UAP"),
            4.0,
        )

        with tempfile.TemporaryDirectory() as tmp:
            # 1. Full-bleed solid rectangle (failed rembg) must be rejected
            rect_png = Path(tmp) / "rect.png"
            im_rect = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
            ImageDraw.Draw(im_rect).rectangle([100, 100, 924, 924], fill=(120, 140, 180, 255))
            im_rect.save(rect_png)
            self.assertFalse(_check_cutout_quality(rect_png))

            # 2. Clean isolated non-rectangular silhouette centered with transparent margin must pass
            obj_png = Path(tmp) / "obj.png"
            im_obj = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
            d = ImageDraw.Draw(im_obj)
            d.ellipse([220, 220, 804, 804], fill=(140, 180, 220, 255))
            d.polygon([(512, 120), (620, 320), (404, 320)], fill=(200, 220, 240, 255))
            im_obj.save(obj_png)
            self.assertTrue(_check_cutout_quality(obj_png))

    def test_single_story_on_topic_gate_and_paywall_blocks_prevent_topic_drift(self):
        # 1. Exact paywall, APOD template, and raw-URL scraper leaks from Nov 30 / Dec 1 videos must be blocked
        self.assertFalse(is_clean_editorial_excerpt(
            "Join Live Science Pro for unlimited, ad-free article reading; exclusive Pro content; scientist interviews; video; and enhanced members-only features."
        ))
        self.assertFalse(is_clean_editorial_excerpt(
            "Discover the cosmos! Each day a different image or photograph of our fascinating universe is featured, along with a brief explanation written by a professional astronomer."
        ))
        self.assertFalse(is_clean_editorial_excerpt(
            "Primary Source: https://news.google.com/rss/articles/CBMiYkFVX3lxTE5RZG5rV1RvYWVvM1lzN1ZTVkd1RVhXSW5GbGc1WERLUzdyRUk3WUcz"
        ))

        # 2. Hard on-topic gate must reject dead starlings, Norway whales, Apple Watch, Star Trek & Himalayas sunset
        tunguska = "Tunguska 1908 Siberia Asteroid Airburst Explosion"
        self.assertFalse(is_passage_on_topic(
            "How a box of dead starlings unraveled evolution",
            "https://www.livescience.com/animals/birds/dead-starlings",
            "Technically, it is not illegal in the United States for someone without a permit to end the life of a starling.",
            tunguska,
        ))
        self.assertFalse(is_passage_on_topic(
            "Discover the wonders of Norway",
            "https://www.smithsonianmag.com/travel/discover-the-wonders-of-norway-180989881/",
            "Opening in 2027, The Whale will explore the science, behavior, evolution and cultural history of whales.",
            tunguska,
        ))
        self.assertTrue(is_passage_on_topic(
            "The 1908 Tunguska Blast in Siberia",
            "https://science.nasa.gov/tunguska-event",
            "In June 1908, a massive asteroid airburst above Tunguska in Siberia flattened an estimated 80 million trees.",
            tunguska,
        ))

        paperclip = "Operation Paperclip Declassified Cold War Nazi Scientists"
        self.assertFalse(is_passage_on_topic(
            "Apple launches its first (RED) products in three years",
            "https://arstechnica.com/gadgets/2026/11/apple-launches-its-first-red-products/",
            "After a three-year pause, Apple has released (RED) versions of several of its products, including the Apple Watch Series 12.",
            paperclip,
        ))
        self.assertTrue(is_passage_on_topic(
            "Why US Government Brought Nazi Scientists After World War II",
            "https://www.smithsonianmag.com/smart-news/why-us-government-brought-nazi-scientists/",
            "Under Operation Paperclip, US intelligence recruited hundreds of German rocket scientists during the Cold War.",
            paperclip,
        ))


if __name__ == "__main__":
    unittest.main()
