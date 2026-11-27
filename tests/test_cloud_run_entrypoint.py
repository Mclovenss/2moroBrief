from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest

from scripts.cloud_run_entrypoint import (
    build_autopilot_args,
    configure_youtube_credentials,
    merge_histories,
    resolve_slot_for_utc,
)


class CloudRunEntrypointTests(unittest.TestCase):
    def test_resolve_slot_for_utc_matches_all_four_daily_windows(self):
        self.assertEqual(resolve_slot_for_utc(datetime(2026, 11, 27, 14, 0, tzinfo=timezone.utc)), "morning_short")
        self.assertEqual(resolve_slot_for_utc(datetime(2026, 11, 27, 18, 5, tzinfo=timezone.utc)), "midday_longform")
        self.assertEqual(resolve_slot_for_utc(datetime(2026, 11, 27, 22, 1, tzinfo=timezone.utc)), "afternoon_short")
        self.assertEqual(resolve_slot_for_utc(datetime(2026, 11, 27, 2, 0, tzinfo=timezone.utc)), "evening_short")
        self.assertEqual(
            resolve_slot_for_utc(datetime(2026, 11, 27, 14, 0, tzinfo=timezone.utc), "midday_longform"),
            "midday_longform",
        )

    def test_configure_youtube_credentials_from_single_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            bundle = {
                "youtube_token.json": json.dumps({"token": "abc"}),
                "youtube_client.json": json.dumps({"installed": {"project_id": "painted-stoic"}}),
                "youtube_channel.json": json.dumps({"id": "UC123"}),
            }
            hermes = configure_youtube_credentials(
                home_dir=Path(tmp),
                env={"YOUTUBE_AUTH_BUNDLE_JSON": json.dumps(bundle)},
            )
            self.assertEqual(json.loads((hermes / "youtube_token.json").read_text())["token"], "abc")
            self.assertEqual(
                json.loads((hermes / "youtube_client.json").read_text())["installed"]["project_id"],
                "painted-stoic",
            )
            self.assertEqual(json.loads((hermes / "youtube_channel.json").read_text())["id"], "UC123")

    def test_merge_histories_deduplicates_and_preserves_entries(self):
        local_data = {
            "version": 1,
            "published": [
                {"video_id": "v1", "slug": "s1", "title": "First"},
                {"video_id": "v2", "slug": "s2", "title": "Second"},
            ],
        }
        remote_data = {
            "version": 1,
            "published": [
                {"video_id": "v2", "slug": "s2", "title": "Second"},
                {"video_id": "v3", "slug": "s3", "title": "Third"},
            ],
        }
        merged = merge_histories(local_data, remote_data)
        self.assertEqual([item["video_id"] for item in merged["published"]], ["v1", "v2", "v3"])

    def test_build_autopilot_args_supports_overrides(self):
        args, privacy = build_autopilot_args(
            {
                "AUTOPILOT_SLOT": "auto",
                "AUTOPILOT_PRIVACY": "dry_run",
                "AUTOPILOT_LANE": "uap",
                "AUTOPILOT_FORMAT": "short",
            },
            now_utc=datetime(2026, 11, 27, 18, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(privacy, "dry_run")
        self.assertEqual(args, ["--slot", "midday_longform", "--privacy", "dry_run", "--format", "short", "--lane", "uap"])


if __name__ == "__main__":
    unittest.main()
