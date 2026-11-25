"""Offline evidence-boundary and caption timing regression coverage."""
import unittest
from datetime import date, timedelta
from email.message import Message
from unittest.mock import Mock, patch

from tools.source_grounding import audit_live, retrieve
from tools.caption_timing import caption_cues


URL = "https://example.org/announcement"
TEXT = ("Official announcement: the system supports 200000 processors and exactly 75 percent efficiency. "
        "The chief engineer said: We built this together. These are the published measurements.")


def source(**changes):
    return {"url": URL, "date": "2020-01-01", "publisher": "Example", "claim": "200000 processors", **changes}


def fetcher(text=TEXT):
    return Mock(return_value=(text, URL, "abc123"))


class GroundingTests(unittest.TestCase):
    def test_live_excerpt_quote_and_formatted_stat(self):
        fetch = fetcher(TEXT.replace("200000", "200,000"))
        brief = {"sources": [source(excerpt="200,000 processors"), source()], "shots": [
            {"type": "quote", "quoteText": "We built this together.", "source_url": URL},
            {"type": "stat", "statValue": 200000, "source_url": URL}]}
        report = audit_live(brief, fetch=fetch)
        self.assertTrue(report["ok"], report)
        fetch.assert_called_once_with(URL)
        self.assertEqual(report["sources"][0]["sha256"], "abc123")

    def test_bad_dates_and_urls_fail_without_retrieval(self):
        for fields in ({"date": "not-a-date"}, {"date": (date.today() + timedelta(days=1)).isoformat()},
                       {"url": "file:///private"}, {"url": "https:///missing-host"}):
            with self.subTest(fields=fields):
                fetch = fetcher()
                self.assertFalse(audit_live({"sources": [source(**fields)]}, fetch=fetch)["ok"])
                fetch.assert_not_called()

    def test_missing_or_empty_sources_fail_closed(self):
        for brief in ({}, {"sources": []}):
            with self.subTest(brief=brief):
                self.assertFalse(audit_live(brief, fetch=fetcher())["ok"])

    def test_retrieval_error_short_page_and_wrong_excerpt_fail(self):
        failure = Mock(side_effect=OSError("offline"))
        for fetch, entry in ((failure, source()), (fetcher("Denied"), source()),
                             (fetcher(), source(excerpt="an invented claim"))):
            with self.subTest(entry=entry):
                report = audit_live({"sources": [entry]}, fetch=fetch)
                self.assertFalse(report["ok"])
                self.assertEqual(report["checks"][0]["status"], "FAIL")

    def test_quote_must_be_exact_and_linked(self):
        for quote, linked in (("We built this alone.", URL), ("We built this together.", URL + "/other"), ("", URL)):
            with self.subTest(quote=quote, linked=linked):
                report = audit_live({"sources": [source()], "shots": [
                    {"type": "quote", "quoteText": quote, "source_url": linked}]}, fetch=fetcher())
                self.assertFalse(report["ok"])

    def test_number_requires_full_token_and_matching_claim(self):
        for value, claim in ((20000, "20000 processors"), (75, "only 200000 processors"), (5, "5 percent")):
            with self.subTest(value=value):
                report = audit_live({"sources": [source(claim=claim)], "shots": [
                    {"type": "stat", "statValue": value}]}, fetch=fetcher())
                self.assertFalse(report["ok"])

    def test_large_number_not_scientific_notation(self):
        report = audit_live({"sources": [source(claim="1,000,000 processors")], "shots": [
            {"type": "stat", "statValue": 1000000}]}, fetch=fetcher(TEXT.replace("200000", "1,000,000")))
        self.assertTrue(report["ok"], report)

    def test_invalid_stat_returns_failed_audit(self):
        for shot in ({"type": "stat"}, {"type": "stat", "statValue": "invalid"},
                     {"type": "stat", "statValue": float("nan")}):
            with self.subTest(shot=shot):
                self.assertFalse(audit_live({"sources": [source()], "shots": [shot]}, fetch=fetcher())["ok"])

    def test_decimal_stat_keeps_human_decimal_representation(self):
        report = audit_live({"sources": [source(claim="75.1 percent efficiency")], "shots": [
            {"type": "stat", "statValue": 75.1}]}, fetch=fetcher(TEXT.replace("75 percent", "75.1 percent")))
        self.assertTrue(report["ok"], report)

    def test_html_visible_spacing_and_hidden_content(self):
        headers = Message()
        headers["Content-Type"] = "text/html; charset=utf-8"
        response = Mock()
        response.headers = headers
        response.read.return_value = b"<p>First claim.</p><p>Second <b>verified</b> claim.</p><script>FAKE</script><style>HIDDEN</style>"
        response.geturl.return_value = URL
        context = Mock()
        context.__enter__ = Mock(return_value=response)
        context.__exit__ = Mock(return_value=False)
        with patch("tools.source_grounding.urlopen", return_value=context):
            text, final, digest = retrieve(URL)
        self.assertIn("First claim. Second", text)
        self.assertEqual(" ".join(text.split()), "First claim. Second verified claim.")
        self.assertNotIn("FAKE", text)
        self.assertNotIn("HIDDEN", text)
        self.assertEqual(final, URL)
        self.assertEqual(len(digest), 64)


def metrics(text="One two", duration=2.0):
    return {"chunks": [{"text": text, "audio_seconds": duration}],
            "output": {"duration_seconds": duration}, "pause_ms": 450}


class CaptionTests(unittest.TestCase):
    def test_estimated_pause_and_end_exclusive_intervals(self):
        data = {"chunks": [{"text": "One two", "audio_seconds": 2},
                           {"text": "Three four", "audio_seconds": 2}], "pause_ms": 500}
        pages = caption_cues(data)
        self.assertEqual(len(pages), 2)
        self.assertEqual((pages[0]["startFrame"], pages[0]["endFrame"]), (0, 60))
        self.assertEqual((pages[1]["startFrame"], pages[1]["endFrame"]), (75, 135))
        self.assertTrue(all(p["timing"] == "estimated" for p in pages))
        for frame in range(135):
            active = [w for page in pages for w in page["words"] if w["startFrame"] <= frame < w["endFrame"]]
            self.assertLessEqual(len(active), 1)
            if 60 <= frame < 75:
                self.assertEqual(active, [])

    def test_pages_bounded_and_punctuation_breaks(self):
        pages = caption_cues(metrics("One two three four five. Six seven eight nine ten.", 5))
        self.assertTrue(all(len(p["words"]) <= 4 and len(p["text"]) <= 28 for p in pages))
        self.assertEqual(" ".join(p["text"] for p in pages), "One two three four five. Six seven eight nine ten.")
        self.assertFalse(any("five. Six" in p["text"] for p in pages))

    def test_aligned_preserves_pause_and_provenance(self):
        words = [{"text": "One", "start": .1, "end": .5}, {"text": "two", "start": 1, "end": 1.9}]
        pages = caption_cues(metrics(), aligned_words=words)
        self.assertEqual([(p["startFrame"], p["endFrame"]) for p in pages], [(3, 15), (30, 57)])
        self.assertTrue(all(p["timing"] == "aligned" for p in pages))

    def test_invalid_alignment_rejected(self):
        invalid = [
            [{"text": "One", "start": -.1, "end": .5}],
            [{"text": "One", "start": .5, "end": .5}],
            [{"text": "One", "start": float("nan"), "end": 1}],
            [{"text": "One", "start": 0, "end": float("inf")}],
            [{"text": "One", "start": 0, "end": 1}, {"text": "two", "start": .9, "end": 2}],
            [{"text": "One", "start": 0, "end": 1}, {"text": "two", "start": 1, "end": 3}],
            [{"text": "Different", "start": 0, "end": 1}],
            [{"text": " ", "start": 0, "end": 1}],
        ]
        for aligned in invalid:
            with self.subTest(aligned=aligned), self.assertRaises(ValueError):
                caption_cues(metrics(), aligned_words=aligned)

    def test_invalid_estimated_durations_and_fps_rejected(self):
        for duration in (-1, 0, float("nan"), float("inf")):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                caption_cues(metrics(duration=duration))
        for fps in (0, -30, float("nan"), float("inf")):
            with self.subTest(fps=fps), self.assertRaises(ValueError):
                caption_cues(metrics(), fps=fps)

    def test_subframe_alignment_never_overlaps(self):
        aligned = [{"text": "One", "start": 0, "end": .005},
                   {"text": "two", "start": .005, "end": .01}]
        # If frame resolution cannot represent the alignment, rejecting it is valid.
        try:
            pages = caption_cues(metrics(), aligned_words=aligned)
        except ValueError:
            return
        words = [w for page in pages for w in page["words"]]
        self.assertEqual(" ".join(w["text"] for w in words), "One two")
        for left, right in zip(words, words[1:]):
            self.assertLessEqual(left["endFrame"], right["startFrame"])


if __name__ == "__main__":
    unittest.main()


class CaptionGapBridgeTests(unittest.TestCase):
    def test_short_gap_bridged_onsets_kept(self):
        from tools.caption_timing import caption_cues
        metrics = {"chunks": [{"text": "a big cat", "audio_seconds": 1.0}]}
        words = [{"text": "a", "start": 0.0, "end": 0.03},
                 {"text": "big", "start": 0.15, "end": 0.4},
                 {"text": "cat", "start": 0.9, "end": 1.0}]
        cues = [w for p in caption_cues(metrics, aligned_words=words) for w in p["words"]]
        self.assertEqual([w["startFrame"] for w in cues], [0, 4, 27])
        self.assertEqual(cues[0]["endFrame"], 4)   # 0.12s gap bridged
        self.assertEqual(cues[1]["endFrame"], 12)  # 0.5s pause left alone
