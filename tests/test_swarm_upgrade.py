import json
import random
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw
from tools.capture_quality import CaptureFailure, locate_target, measure_target, prepare_target
from tools.pretest_targets import pretest_one
from tools.swarm_screenshot_harvester import (AgentSwarmCoordinator, HarvestTarget, capture_target,
                                             compute_sha256, create_default_swarm)
from tools.swarm_runtime import run_harvest, route_targets, run_lock, install_navigation_guard
from tools.capture_readability import assess_readability
from visual_producer import MeasuredCapture


class CaptureVisibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.playwright.stop()

    def setUp(self):
        self.page = self.browser.new_page(viewport={'width': 1080, 'height': 1920})
        self.sentence = 'The complete proving sentence must be visible from beginning to end.'

    def tearDown(self):
        self.page.close()

    def measure(self, html):
        self.page.set_content(html)
        return measure_target(self.page, self.page.locator('#proof'), {'target_text': self.sentence})

    def test_complete_multiline_text_keeps_every_word_and_real_line_boxes(self):
        result = self.measure(f'<p id="proof" style="font:24px/34px serif;width:320px">{self.sentence}</p>')
        self.assertTrue(result['text_coverage']['complete'])
        self.assertEqual(result['text_coverage']['checked_characters'], len(self.sentence.replace(' ', '')))
        self.assertGreater(len(result['highlights']), 1)

    def test_clipped_tail_ellipsis_and_hidden_words_are_rejected(self):
        fixtures = [
            f'<p id="proof" style="width:240px;height:35px;overflow:hidden;font:24px/34px serif">{self.sentence}</p>',
            f'<p id="proof" style="width:240px;height:40px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font:24px serif">{self.sentence}</p>',
            '<p id="proof" style="width:500px;font:24px/34px serif">The complete proving sentence must be visible <span style="visibility:hidden">from beginning to end.</span></p>',
            f'<div style="height:40px;overflow:hidden"><p id="proof" style="width:240px;font:24px/34px serif">{self.sentence}</p></div>',
        ]
        for html in fixtures:
            with self.subTest(html=html), self.assertRaises(ValueError):
                self.measure(html)

    def test_ambiguous_visible_matches_rejected_hidden_duplicate_ignored(self):
        self.page.set_content('<p>One exact target</p><p>One exact target</p>')
        with self.assertRaisesRegex(CaptureFailure, '2 visible'):
            locate_target(self.page, {'target_text': 'One exact target'})
        self.page.set_content('<p style="display:none">One exact target</p><p>One exact target</p>')
        loc, _ = locate_target(self.page, {'target_text': 'One exact target'})
        self.assertTrue(loc.is_visible())

    def test_opaque_descendant_cannot_hide_the_proving_sentence(self):
        html = (f'<p id="proof" style="position:relative;font:30px/42px serif;width:700px">{self.sentence}'
                '<span style="position:absolute;inset:0;background:white;z-index:5"></span></p>')
        with self.assertRaisesRegex(CaptureFailure, 'overlay'):
            self.measure(html)

    def test_real_nested_inline_text_still_passes_coverage(self):
        self.page.set_content('<p id="proof" style="font:30px/42px serif;width:700px">'
                              'The complete <strong>proving sentence</strong> must be visible from beginning to end.</p>')
        result = measure_target(self.page, self.page.locator('#proof'), {'target_text': self.sentence})
        self.assertTrue(result['text_coverage']['complete'])

    def test_pretest_and_capture_agree_and_chart_selector_still_works(self):
        url = 'https://fixture.invalid/source'
        self.page.route(url, lambda route: route.fulfill(body=f'<p id="proof" style="width:320px;font:24px/34px serif">{self.sentence}</p>'))
        spec = {'id': 'proof', 'url': url, 'target_text': self.sentence}
        pretest = pretest_one(self.page, spec)
        self.assertTrue(pretest['ok'], pretest)
        with tempfile.TemporaryDirectory() as tmp:
            result = capture_target(self.page, HarvestTarget('proof', url, target_text=self.sentence), Path(tmp))
            self.assertEqual(result.bbox, pretest['bbox'])
            self.assertEqual(result.highlights, pretest['highlights'])
        self.page.set_content('<div id="chart" style="width:500px;height:300px;background:teal"></div>')
        result = measure_target(self.page, self.page.locator('#chart'), {'selector': '#chart'})
        self.assertIsNone(result['highlights'])
        self.assertIsNone(result['text_coverage'])

    def test_pretest_rejects_http_error_even_if_page_has_target(self):
        url = 'https://fixture.invalid/missing'
        self.page.route(url, lambda route: route.fulfill(status=404, body='<h1>Proof</h1>'))
        result = pretest_one(self.page, {'id': 'proof', 'url': url, 'target_text': 'Proof'})
        self.assertFalse(result['ok'])
        self.assertEqual(result['failure_code'], 'http')

    def test_real_redirect_is_reserved_or_blocked_before_destination_request(self):
        requests = []
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append(self.path)
                if self.path == '/start':
                    self.send_response(302); self.send_header('Location', '/destination'); self.end_headers()
                else:
                    self.send_response(200); self.end_headers(); self.wfile.write(b'<h1>Source</h1>')
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            for blocked in (True, False):
                requests.clear()
                registry = AgentSwarmCoordinator(Path(tempfile.gettempdir()) / 'swarm-guard-test').registry
                target = HarvestTarget('source', base + '/start')
                registry.reserve_target('A', target)
                registry.planned_urls = {base + '/destination'} if blocked else set()
                recorded = []
                session, errors = install_navigation_guard(self.page, target, 'A', registry,
                                                            lambda *args: recorded.append(args))
                try:
                    if blocked:
                        with self.assertRaises(Exception):
                            self.page.goto(target.url, timeout=5000)
                        self.assertTrue(errors)
                        self.assertNotIn('/destination', requests)
                    else:
                        self.page.goto(target.url, timeout=5000)
                        self.assertEqual(self.page.url, base + '/destination')
                        self.assertIn(base + '/destination', registry.visited_urls)
                        self.assertEqual(recorded, [('source', base + '/destination')])
                finally:
                    session.detach()
        finally:
            server.shutdown(); server.server_close()


def fake_capture(target, root, agent, registry, save):
    path = root / 'captures' / f'{target.target_id}.png'
    image = Image.new('RGB', (1080, 1920), 'white')
    rng, draw = random.Random(target.target_id), ImageDraw.Draw(image)
    for _ in range(30):
        x, y = rng.randrange(1000), rng.randrange(1850)
        draw.rectangle((x, y, x + 80, y + 70), fill=tuple(rng.randrange(256) for _ in range(3)))
    image.save(path)
    return MeasuredCapture(target.target_id, target.url, 'viewport', str(path), 1080, 1920, 1080, 1920,
                           0, target.target_text or '', [20, 40, 500, 100], 'viewport_png', time.time(),
                           compute_sha256(path), True, 'selector', [[20, 40, 450, 30]], 'light', {'complete': True}, target.url)


class SwarmRecoveryTests(unittest.TestCase):
    def test_case_variant_ids_cannot_overwrite_the_same_windows_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            targets = [HarvestTarget('Proof', 'https://openai.com/a'), HarvestTarget('proof', 'https://anthropic.com/b')]
            result = run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=fake_capture)
            self.assertEqual([c.id for c in result], ['Proof'])
            self.assertEqual(result[0].image_sha256, compute_sha256(Path(result[0].png_path)))
            summary = json.loads((folder / 'swarm_harvest_summary.json').read_text())
            self.assertEqual(summary['total_rejected'], 1)
            self.assertEqual(sum(a['attempted'] for a in summary['agents'].values()), 1)

    def test_success_reused_only_failed_target_retried_and_attempts_persist(self):
        calls = []
        targets = [HarvestTarget('good', 'https://openai.com/a'), HarvestTarget('bad', 'https://anthropic.com/b')]
        def first(target, *args):
            calls.append(target.target_id)
            if target.target_id == 'bad':
                raise CaptureFailure('timeout', 'Temporary navigation timeout')
            return fake_capture(target, *args)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            one = run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=first)
            self.assertEqual([c.id for c in one], ['good'])
            def second(target, *args):
                calls.append(target.target_id)
                return fake_capture(target, *args)
            two = run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=second)
            self.assertEqual({c.id for c in two}, {'good', 'bad'})
            self.assertEqual(calls.count('good'), 1)
            summary = json.loads((folder / 'swarm_harvest_summary.json').read_text())
            self.assertEqual(summary['total_reused'], 1)
            self.assertEqual(summary['agents']['DisclosuresHarvester']['attempted'], 3)

    def test_two_attempt_limit_survives_resumes_and_changed_ids_cannot_reuse_url(self):
        targets = [HarvestTarget('one', 'https://openai.com/a')]
        calls = []
        def fail(target, *args):
            calls.append(target.target_id)
            raise CaptureFailure('timeout', 'Timed out')
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for _ in range(3):
                run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=fail)
            self.assertEqual(len(calls), 2)
            run_harvest(AgentSwarmCoordinator(folder), [HarvestTarget('renamed', targets[0].url)], capture_fn=fail)
            self.assertEqual(len(calls), 2)

    def test_same_coordinator_can_resume_without_duplicate_counts(self):
        targets = [HarvestTarget('one', 'https://openai.com/a')]
        with tempfile.TemporaryDirectory() as tmp:
            coordinator = AgentSwarmCoordinator(Path(tmp))
            run_harvest(coordinator, targets, capture_fn=fake_capture)
            result = run_harvest(coordinator, targets, capture_fn=fake_capture)
            self.assertEqual(len(result), 1)
            self.assertEqual(coordinator.registry.attempt_counts['DisclosuresHarvester'], 1)

    def test_quota_overflow_is_reported_not_dropped_or_given_to_another_worker(self):
        targets = [HarvestTarget(f'item{i}', f'https://openai.com/{i}') for i in range(6)]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=fake_capture)
            summary = json.loads((folder / 'swarm_harvest_summary.json').read_text())
            self.assertEqual(summary['agents']['DisclosuresHarvester']['attempted'], 5)
            self.assertEqual(len(summary['audit_log']), 6)
            self.assertEqual(summary['audit_log'][-1]['failure_code'], 'quota')
            self.assertTrue(all(r['agent'] == 'DisclosuresHarvester' for r in summary['routing']))

    def test_concurrency_bounded_domains_serial_and_duplicate_acceptance_deterministic(self):
        active, maximum, domains = 0, 0, set()
        lock = threading.Lock()
        def worker(target, root, agent, registry, save):
            nonlocal active, maximum
            domain = registry.extract_domain(target.url)
            with lock:
                self.assertNotIn(domain, domains)
                domains.add(domain); active += 1; maximum = max(maximum, active)
            time.sleep(.08)
            result = fake_capture(target, root, agent, registry, save)
            with lock:
                domains.remove(domain); active -= 1
            return result
        targets = [HarvestTarget('first', 'https://openai.com/a'), HarvestTarget('second', 'https://openai.com/b'),
                   HarvestTarget('third', 'https://anthropic.com/c')]
        with tempfile.TemporaryDirectory() as tmp:
            run_harvest(AgentSwarmCoordinator(Path(tmp)), targets, capture_fn=worker)
        self.assertEqual(maximum, 2)

    def test_changed_or_corrupt_capture_not_reused(self):
        targets = [HarvestTarget('one', 'https://openai.com/a', selector='h1')]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=fake_capture)
            (folder / 'captures/one.png').write_bytes(b'broken')
            with patch('tools.swarm_runtime.browser_capture'):
                result = run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=fake_capture)
            self.assertEqual(len(result), 1)
            summary = json.loads((folder / 'swarm_harvest_summary.json').read_text())
            self.assertEqual(summary['total_reused'], 0)
            self.assertEqual(summary['agents']['DisclosuresHarvester']['attempted'], 2)

    def test_duplicate_winner_follows_plan_order_not_completion_speed(self):
        targets = [HarvestTarget('slow', 'https://openai.com/a'), HarvestTarget('fast', 'https://anthropic.com/b')]
        def worker(target, *args):
            if target.target_id == 'slow':
                time.sleep(.12)
            result = fake_capture(target, *args)
            Image.new('RGB', (1080, 1920), 'white').save(result.png_path)
            result.image_sha256 = compute_sha256(Path(result.png_path))
            return result
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            result = run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=worker)
            self.assertEqual([c.id for c in result], ['slow'])
            report = json.loads((folder / 'swarm_harvest_summary.json').read_text())
            self.assertEqual(report['audit_log'][-1]['failure_code'], 'duplicate')
            self.assertFalse((folder / 'captures/fast.png').exists())

    def test_interrupted_reservation_consumes_attempt_and_recovers_once(self):
        targets = [HarvestTarget('one', 'https://openai.com/a')]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=fake_capture)
            checkpoint = folder / 'harvest_checkpoint.json'
            state = json.loads(checkpoint.read_text())
            state['attempts'][0]['status'] = 'started'
            state['attempts'][0].pop('capture')
            checkpoint.write_text(json.dumps(state))
            result = run_harvest(AgentSwarmCoordinator(folder), targets, capture_fn=fake_capture)
            self.assertEqual(len(result), 1)
            self.assertEqual(len(json.loads(checkpoint.read_text())['attempts']), 2)

    def test_run_lock_excludes_another_harvest_and_explicit_routing_is_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            with run_lock(Path(tmp)), self.assertRaisesRegex(ValueError, 'Another screenshot'):
                with run_lock(Path(tmp)):
                    pass
            coordinator = AgentSwarmCoordinator(Path(tmp))
            rows = route_targets([HarvestTarget('one', 'https://new-lab.example/a', agent='DisclosuresHarvester'),
                                  HarvestTarget('two', 'https://new-lab.example/b', agent='NewsHarvester')],
                                 create_default_swarm(), coordinator.registry)
            self.assertEqual(rows[0]['routing'], 'explicit')
            self.assertIsNotNone(rows[1]['error'])

    def test_readability_uses_renderer_geometry_and_warns_about_tiny_type(self):
        brief = {'captures': [{'id': 'a', 'target_text': 'A complete sentence.'}],
                 'shots': [{'capture_id': 'a', 'type': 'evidence', 'duration': 5}], 'cutouts': []}
        assets = [{'id': 'a', 'bbox': [50, 500, 980, 40], 'highlights': [[50, 501, 960, 14]]}]
        with tempfile.TemporaryDirectory() as tmp:
            report = assess_readability(brief, assets, tmp)
        self.assertLess(report['shots'][0]['minimum_line_box_phone_px'], 12)
        self.assertIn('360px', report['shots'][0]['warnings'][0])


if __name__ == '__main__':
    unittest.main()
