import unittest
from unittest.mock import MagicMock
from tools.production_review import validate_camera
from tools.swarm_screenshot_harvester import stable_target_bbox

class QualityTests(unittest.TestCase):
    def test_visible_noninteractive_heading_and_real_overlay(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={'width': 1080, 'height': 1920})
                page.set_content('''<style>
                    h1 { position:absolute; left:100px; top:100px; width:600px;
                         height:80px; margin:0; pointer-events:none; }
                    #cover { position:absolute; left:100px; top:100px;
                             width:600px; height:80px; background:white; z-index:2; }
                    </style><h1>Visible noninteractive source heading</h1>''')
                heading = page.locator('h1')
                self.assertEqual(stable_target_bbox(page, heading), [100,100,600,80])
                self.assertEqual(heading.evaluate("el=>el.style.getPropertyValue('pointer-events')"), '')
                self.assertEqual(heading.evaluate('el=>getComputedStyle(el).pointerEvents'), 'none')
                page.evaluate("document.body.insertAdjacentHTML('beforeend','<div id=cover></div>')")
                with self.assertRaisesRegex(ValueError, 'overlay'):
                    stable_target_bbox(page, heading)
                self.assertEqual(heading.evaluate('el=>getComputedStyle(el).pointerEvents'), 'none')
            finally:
                browser.close()

    def test_camera_cues_reject_invalid_inputs(self):
        for plan in ({'amount': .5}, {'start': float('nan')}, {'end': 9}, {'start': 2, 'end': 1}, {'move': 'spin'}):
            with self.assertRaises(ValueError):
                validate_camera({'duration': 5, 'camera': plan})
        validate_camera({'duration': 5, 'camera': {'move': 'static'}})
        validate_camera({'duration': 5, 'camera': {'start': 1, 'end': 3, 'amount': .06}})

    def test_capture_rejects_occlusion_and_unstable_layout(self):
        page, locator = MagicMock(), MagicMock()
        locator.bounding_box.return_value = {'x': 100, 'y': 100, 'width': 600, 'height': 60}
        locator.evaluate.return_value = False
        with self.assertRaisesRegex(ValueError, 'overlay'):
            stable_target_bbox(page, locator)
        locator.evaluate.return_value = True
        self.assertEqual(stable_target_bbox(page, locator), [100,100,600,60])
        locator.bounding_box.side_effect = [{'x': i*10, 'y': 100, 'width': 600, 'height': 60} for i in range(8)]
        with self.assertRaisesRegex(ValueError, 'stabilize'):
            stable_target_bbox(page, locator)

    def test_capture_rejects_partially_clipped_target(self):
        locator = MagicMock()
        locator.bounding_box.return_value = {'x': 100, 'y': -10, 'width': 600, 'height': 60}
        with self.assertRaisesRegex(ValueError, 'fit viewport'):
            stable_target_bbox(MagicMock(), locator)
