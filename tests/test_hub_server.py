from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest import mock
import urllib.error
import urllib.request

from hub import server as hub_server
from scripts import cloud_autopilot


class CommandHubServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), hub_server.HubHandler)
        cls.port = cls.httpd.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _get_json(self, path: str):
        with urllib.request.urlopen(self.base + path, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def test_root_html_and_static_assets_serve(self):
        with urllib.request.urlopen(self.base + "/", timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
            self.assertIn("2moroBrief Command Hub", html)
        with urllib.request.urlopen(self.base + "/static/app.js", timeout=5) as resp:
            self.assertEqual(resp.status, 200)
        with urllib.request.urlopen(self.base + "/static/styles.css", timeout=5) as resp:
            self.assertEqual(resp.status, 200)

    def test_overview_videos_cutouts_and_schedule_endpoints(self):
        st, ov = self._get_json("/api/overview")
        self.assertEqual(st, 200)
        self.assertIn("counts", ov)
        self.assertIn("total", ov["counts"])

        st, vids = self._get_json("/api/videos")
        self.assertEqual(st, 200)
        self.assertIsInstance(vids["videos"], list)
        self.assertGreater(len(vids["videos"]), 0)

        # Verify detail view + HTTP 206 byte-range streaming on the first rendered MP4
        with_mp4 = next((v for v in vids["videos"] if v.get("has_mp4")), None)
        self.assertIsNotNone(with_mp4)
        st, detail = self._get_json(f"/api/videos/{with_mp4['bucket']}/{with_mp4['slug']}")
        self.assertEqual(st, 200)
        self.assertIn("beats", detail)
        self.assertIn("upload", detail)
        if detail["beats"]:
            self.assertIn("start_sec", detail["beats"][0])
            self.assertIn("end_sec", detail["beats"][0])

        req = urllib.request.Request(self.base + with_mp4["mp4_url"], headers={"Range": "bytes=0-1023"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            self.assertEqual(resp.status, 206)
            chunk = resp.read()
            self.assertEqual(len(chunk), 1024)
            self.assertTrue(resp.headers.get("Content-Range", "").startswith("bytes 0-1023/"))

        st, cuts = self._get_json("/api/cutouts")
        self.assertEqual(st, 200)
        self.assertGreaterEqual(len(cuts["cutouts"]), 39)

        st, today_slots = self._get_json("/api/today-slots")
        self.assertEqual(st, 200)
        self.assertEqual(len(today_slots["slots"]), 4)
        self.assertIn("coherence_issues", detail)

        st, q = self._get_json("/api/queue")
        self.assertEqual(st, 200)
        self.assertIsInstance(q["queue"], list)

    def test_path_traversal_is_blocked(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(self.base + "/cutout-asset/..%2F..%2F.env", timeout=5)
        self.assertIn(ctx.exception.code, (400, 403, 404))

    def test_overview_exposes_auth_engine_and_produce_auto_queues_when_busy(self):
        st, ov = self._get_json("/api/overview")
        self.assertEqual(st, 200)
        self.assertTrue(ov.get("auth_engine"))
        self.assertIsInstance(ov.get("youtube_auth"), dict)
        self.assertIn("ok", ov["youtube_auth"])

        # Simulate an active render job so /api/produce auto-queues instead of colliding on .production.lock
        with mock.patch.object(hub_server, "_has_active_render_job", return_value=True):
            req = urllib.request.Request(
                self.base + "/api/produce",
                data=json.dumps({"format": "short", "lane": "tech", "freshness": "breaking_48h", "mode": "draft", "topic": "Test Collision Guard"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                self.assertEqual(resp.status, 202)
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data.get("queued"))
                item_id = data["item"]["id"]

            # Clean up queued test item via DELETE /api/queue/<id>
            del_req = urllib.request.Request(self.base + f"/api/queue/{item_id}", method="DELETE")
            with urllib.request.urlopen(del_req, timeout=5) as resp:
                self.assertEqual(resp.status, 200)

            # Verify batch enqueue of 5 videos + DELETE /api/queue clear
            batch_req = urllib.request.Request(
                self.base + "/api/queue/batch",
                data=json.dumps({
                    "items": [
                        {"format": "short", "lane": "tech", "freshness": "breaking_48h", "mode": "draft", "topic": f"Batch Story {i}"}
                        for i in range(1, 6)
                    ]
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(batch_req, timeout=5) as resp:
                self.assertEqual(resp.status, 202)
                bdata = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(bdata["added_count"], 5)
                self.assertEqual(len(bdata["queue"]), 5)

            clear_req = urllib.request.Request(self.base + "/api/queue", method="DELETE")
            with urllib.request.urlopen(clear_req, timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                cdata = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(cdata["removed"], 5)
                self.assertEqual(cdata["queue"], [])

        # Verify schedule time validation rejects bad HH:MM cleanly
        bad_time_req = urllib.request.Request(
            self.base + "/api/schedule/time",
            data=json.dumps({"name": "2moroBrief_01_MorningShort", "time": "25:99"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(bad_time_req, timeout=5)
        self.assertEqual(ctx.exception.code, 400)

    def test_subdomain_blocking_and_clean_archival_dossiers(self):
        self.assertTrue(cloud_autopilot.is_blocked_domain("yahoo.com"))
        self.assertTrue(cloud_autopilot.is_blocked_domain("finance.yahoo.com"))
        self.assertTrue(cloud_autopilot.is_blocked_domain("m.facebook.com"))
        self.assertFalse(cloud_autopilot.is_blocked_domain("science.nasa.gov"))
        self.assertFalse(
            cloud_autopilot.is_clean_editorial_excerpt(
                "CEO of Anthropic Dario Amodei inside the Nasdaq MarketSite ahead of the company summit in New York."
            )
        )
        self.assertFalse(
            cloud_autopilot.is_clean_editorial_excerpt(
                "Anthropic did not comment for this story, though several cryptography researchers questioned the timeline."
            )
        )
        filtered = cloud_autopilot.filter_cutouts_for_shot_types(
            [{"shot": 1, "file": "a.png"}, {"shot": 2, "file": "b.png"}, {"shot": 3, "file": "c.png"}],
            [{"type": "evidence"}, {"type": "quote"}, {"type": "stat"}, {"type": "split"}],
        )
        self.assertEqual([c["shot"] for c in filtered], [2])

        for lane, dossiers in cloud_autopilot.ARCHIVAL_DOSSIERS.items():
            for d in dossiers:
                self.assertTrue(d.get("search_query"), f"Missing search_query on {lane}/{d['topic']}")
                self.assertGreaterEqual(len(d.get("urls") or []), 1, f"Empty urls on {lane}/{d['topic']}")
                for _pub, url, _dt in d["urls"]:
                    dom = cloud_autopilot.extract_domain(url)
                    self.assertFalse(
                        cloud_autopilot.is_blocked_domain(dom),
                        f"Blocked domain {dom} in ARCHIVAL_DOSSIERS {lane}/{d['topic']}: {url}",
                    )


if __name__ == "__main__":
    unittest.main()
