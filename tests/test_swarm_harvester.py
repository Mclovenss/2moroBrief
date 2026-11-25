"""
Unit tests for 2moroBrief Swarm Screenshot Harvester.
Tests domain exclusivity, URL deduplication, perceptual hashing, and agent limits.
"""

import sys
import unittest
import tempfile
from unittest.mock import MagicMock, patch
from pathlib import Path

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PIL import Image

from tools.swarm_screenshot_harvester import (
    HarvestTarget,
    SharedSwarmRegistry,
    SwarmHarvesterAgent,
    compute_dhash,
    hamming_distance,
    create_default_swarm,
    validate_viewport_bbox,
)


class TestSwarmHarvester(unittest.TestCase):

    def setUp(self):
        self.registry = SharedSwarmRegistry(max_per_agent=5, perceptual_threshold=5)

    def test_failed_attempt_reserves_url_domain_and_quota(self):
        target = HarvestTarget("first", "https://openai.com/news#one")
        self.assertEqual(self.registry.reserve_target("A", target), ("", ""))
        status, _ = self.registry.reserve_target("A", HarvestTarget("second", "https://openai.com/news#two"))
        self.assertEqual(status, "rejected_duplicate")
        status, _ = self.registry.reserve_target("B", HarvestTarget("third", "https://openai.com/other"))
        self.assertEqual(status, "rejected_domain")
        self.assertEqual(self.registry.attempt_counts["A"], 1)

    def test_invalid_quota_and_target_paths_rejected(self):
        for cap in (0, 6):
            with self.assertRaises(ValueError):
                SharedSwarmRegistry(max_per_agent=cap)
        status, _ = self.registry.reserve_target("A", HarvestTarget("../escape", "https://openai.com"))
        self.assertEqual(status, "rejected_invalid")

    def test_domain_match_uses_hostname_boundary(self):
        agent = SwarmHarvesterAgent("A", "news", ["openai.com"])
        targets = [HarvestTarget("good", "https://blog.openai.com/news"),
                   HarvestTarget("bad", "https://openai.com.attacker.example/news")]
        self.assertEqual(agent.filter_targets(targets, self.registry), targets[:1])

    def test_redirect_reservation_prevents_domain_and_url_collisions(self):
        self.registry.reserve_target("A", HarvestTarget("one", "https://openai.com/news"))
        self.assertFalse(self.registry.reserve_redirect("B", "https://openai.com/other"))
        self.assertFalse(self.registry.reserve_redirect("A", "https://openai.com/news"))
        self.assertTrue(self.registry.reserve_redirect("A", "https://openai.com/new"))

    def test_bbox_never_invents_minimum_size(self):
        for box in ({"x": 0, "y": 0, "width": 39, "height": 30},
                    {"x": 1070, "y": 0, "width": 100, "height": 30},
                    {"x": float("nan"), "y": 0, "width": 100, "height": 30}):
            with self.assertRaises(ValueError):
                validate_viewport_bbox(box, 1080, 1920)
        self.assertEqual(validate_viewport_bbox({"x": -10, "y": 20, "width": 100, "height": 30}, 1080, 1920), [0, 20, 90, 30])

    def test_failed_navigation_is_not_retried_and_is_audited(self):
        page = MagicMock()
        page.goto.side_effect = RuntimeError("navigation failed")
        agent = SwarmHarvesterAgent("A", "news", ["openai.com"])
        with tempfile.TemporaryDirectory() as directory:
            results = agent.execute_harvest(page, [HarvestTarget("one", "https://openai.com/news"), HarvestTarget("two", "https://openai.com/news")], self.registry, Path(directory))
        self.assertEqual(page.goto.call_count, 1)
        self.assertEqual([r.status for r in results], ["rejected_invalid", "rejected_duplicate"])
        self.assertEqual(len(self.registry.audit_log), 2)

    def test_missing_locator_does_not_capture_fake_bbox(self):
        page = MagicMock()
        page.goto.return_value.status = 200
        page.locator.return_value.first.count.return_value = 0
        page.locator.return_value.count.return_value = 0
        agent = SwarmHarvesterAgent("A", "news", ["openai.com"])
        with tempfile.TemporaryDirectory() as directory, patch("tools.swarm_screenshot_harvester.prepare_page_for_broadcast"):
            results = agent.execute_harvest(page, [HarvestTarget("one", "https://openai.com/news")], self.registry, Path(directory))
        page.screenshot.assert_not_called()
        self.assertEqual(results[0].status, "rejected_invalid")

    def test_successful_capture_quota_and_role_locator(self):
        page = MagicMock()
        page.goto.return_value.status = 200
        page.title.return_value = "Official announcement"
        page.evaluate.return_value = 0
        locator = page.get_by_role.return_value.first
        page.get_by_role.return_value.count.return_value = 1
        page.get_by_role.return_value.nth.return_value = locator
        locator.is_visible.return_value = True
        locator.count.return_value = 1
        locator.bounding_box.return_value = {"x": 20, "y": 40, "width": 500, "height": 100}
        from tools.capture_quality import TEXT_VISIBILITY_JS
        from tools.swarm_screenshot_harvester import TEXT_RECTS_JS
        locator.evaluate.side_effect = lambda script, *args: (
            {'complete': True, 'checked_characters': 12} if script == TEXT_VISIBILITY_JS else
            [[20, 40, 200, 30]] if script == TEXT_RECTS_JS else True)
        page.screenshot.side_effect = lambda **kwargs: Image.new("RGB", (1080, 1920)).save(kwargs["path"])
        agent = SwarmHarvesterAgent("A", "news", ["openai.com"], max_screenshots=2)
        targets = [HarvestTarget(f"item_{i}", f"https://openai.com/{i}", target_text="Announcement", role="heading") for i in range(3)]
        with tempfile.TemporaryDirectory() as directory, patch("tools.swarm_screenshot_harvester.prepare_page_for_broadcast"), patch.object(self.registry, "check_duplicate_image", return_value=(False, "")):
            results = agent.execute_harvest(page, targets, self.registry, Path(directory))
        self.assertEqual(page.screenshot.call_count, 2)
        self.assertTrue(all(result.status == "approved" for result in results))
        page.get_by_text.assert_not_called()
        self.assertEqual(results[0].capture.bbox, [20, 40, 500, 100])

    def test_domain_exclusivity(self):
        """No two agents may harvest from the same domain."""
        domain = "cyberscoop.com"
        can_claim_1, _ = self.registry.can_agent_claim_domain("NewsHarvester", domain)
        self.assertTrue(can_claim_1)
        self.registry.claim_domain("NewsHarvester", domain)

        # Same agent can claim again
        can_claim_same, _ = self.registry.can_agent_claim_domain("NewsHarvester", domain)
        self.assertTrue(can_claim_same)

        # Different agent must be rejected
        can_claim_2, err = self.registry.can_agent_claim_domain("PlatformHarvester", domain)
        self.assertFalse(can_claim_2)
        self.assertIn("already claimed by agent 'NewsHarvester'", err)

    def test_agent_max_screenshots_limit(self):
        """Enforce strict cap of max 5 screenshots per agent."""
        agent_name = "NewsHarvester"
        for i in range(5):
            self.assertTrue(self.registry.can_agent_capture_more(agent_name))
            self.registry.agent_counts[agent_name] = i + 1

        # 6th screenshot must be blocked
        self.assertFalse(self.registry.can_agent_capture_more(agent_name))

    def test_perceptual_hash_deduplication(self):
        """Identical or visually near-identical images must be rejected."""
        # Create test image
        img1 = Image.new("RGB", (200, 200), color=(255, 0, 0))
        dhash1 = compute_dhash(img1)
        self.assertEqual(hamming_distance(dhash1, dhash1), 0)

        # Register img1
        self.registry.stored_hashes.append((dhash1, "fake_sha_1", "capture_1"))

        # Exact duplicate
        is_dup, reason = self.registry.check_duplicate_image(img1, "fake_sha_1")
        self.assertTrue(is_dup)
        self.assertIn("SHA-256 match", reason)

        # Perceptual duplicate (slightly tinted red: (254, 0, 0))
        img2 = Image.new("RGB", (200, 200), color=(254, 0, 0))
        is_dup_p, reason_p = self.registry.check_duplicate_image(img2, "fake_sha_2")
        self.assertTrue(is_dup_p)
        self.assertIn("Perceptual visual duplicate", reason_p)

        # Distinct image (checkerboard / blue)
        img3 = Image.new("RGB", (200, 200), color=(0, 0, 255))
        # Add diagonal stripes so gradient is completely different
        for x in range(0, 200, 20):
            for y in range(0, 200, 20):
                img3.putpixel((x, y), (255, 255, 255))
        is_dup_3, _ = self.registry.check_duplicate_image(img3, "fake_sha_3")
        self.assertFalse(is_dup_3)

    def test_default_swarm_configuration(self):
        """Default swarm includes 7 specialized harvester agents."""
        swarm = create_default_swarm(max_per_agent=5)
        self.assertEqual(len(swarm), 7)
        names = [a.name for a in swarm]
        self.assertIn("NewsHarvester", names)
        self.assertIn("PlatformHarvester", names)
        self.assertIn("DisclosuresHarvester", names)
        self.assertIn("TelemetryHarvester", names)
        self.assertIn("CivicHarvester", names)
        self.assertIn("ScienceHarvester", names)
        self.assertIn("ReferenceHarvester", names)


if __name__ == "__main__":
    unittest.main()
