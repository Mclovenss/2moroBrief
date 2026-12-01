from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
import urllib.request

from hub import server as hub_server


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


if __name__ == "__main__":
    unittest.main()
