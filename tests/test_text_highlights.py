"""Exact-text highlight boxes: merged per line, clipped to the viewport, None when unfound."""
import unittest
from unittest.mock import MagicMock

from PIL import Image

from tools.swarm_screenshot_harvester import highlight_theme, measure_text_highlights, TEXT_RECTS_JS, CANVAS_W


class TextHighlightTests(unittest.TestCase):
    def test_merges_same_line_rects_and_clips(self):
        loc = MagicMock()
        loc.evaluate.return_value = [[10, 100, 50, 20], [60, 100.5, 40, 20], [10, 124, 1200, 20], [5, 150, 1, 20]]
        self.assertEqual(measure_text_highlights(None, loc, "x"),
                         [[10, 100, 90, 20], [10, 124, CANVAS_W - 10, 20]])

    def test_clip_drops_rects_in_hidden_overflow(self):
        loc = MagicMock()
        loc.evaluate.return_value = [[40, 100, 300, 20], [40, 124, 200, 20]]  # second rect is below the element box
        self.assertEqual(measure_text_highlights(None, loc, "x", clip=[30, 95, 400, 30]), [[40, 100, 300, 20]])

    def test_theme_from_page_pixels_under_the_lines(self):
        img = Image.new("RGB", (200, 100), (255, 255, 255))
        img.paste((20, 24, 30), (0, 50, 200, 100))  # dark lower half
        self.assertEqual(highlight_theme(img, [[10, 10, 100, 20]]), "light")
        self.assertEqual(highlight_theme(img, [[10, 60, 100, 20]]), "dark")
        self.assertIsNone(highlight_theme(img, None))

    def test_unfound_or_mock_result_is_none(self):
        loc = MagicMock()
        loc.evaluate.return_value = None
        self.assertIsNone(measure_text_highlights(None, loc, "x"))
        loc.evaluate.return_value = MagicMock()  # non-list, e.g. an unpatched fake page
        self.assertIsNone(measure_text_highlights(None, loc, "x"))

    def test_browser_range_rects_cover_only_the_sentence(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:  # pragma: no cover
            self.skipTest("playwright not installed")
        html = ("<p style='width:400px;font:20px/30px serif'>Intro line of filler text here. "
                "The <em>proving</em> sentence sits in the middle of this paragraph. Trailing filler text.</p>")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1080, "height": 1920})
            page.set_content(html)
            loc = page.locator("p").first
            rects = measure_text_highlights(page, loc, "The proving sentence sits in the middle")
            self.assertIsNone(measure_text_highlights(page, loc, "not on this page"))
            browser.close()
        self.assertTrue(rects and 1 <= len(rects) <= 3)
        box = [min(r[0] for r in rects), min(r[1] for r in rects)]
        self.assertGreater(box[1], 0)
        self.assertLess(sum(r[3] for r in rects), 4 * 30 + 1)  # at most a few lines, never the whole paragraph


if __name__ == "__main__":
    unittest.main()
