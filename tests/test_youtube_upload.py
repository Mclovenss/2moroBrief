import argparse
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from PIL import Image
from scripts import youtube_upload as u
from workflow_fixtures import reviewed_package, complete_review


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.final = self.root / 'Final'
        self.package = self.final / '2026-09-12_story'
        self.package.mkdir(parents=True)
        (self.package / 'final.mp4').write_bytes(b'test video')
        Image.new('RGB', (720, 1280), 'blue').save(self.package / 'thumbnail.jpg')
        reviewed_package(self.package, {'script': 'Example claim.', 'sources': [{'claim': 'Example claim', 'publisher': 'Example', 'url': 'https://example.com/release', 'date': '2020-01-01'}]})
        self.meta = {'title': 'Example story', 'description': 'Verified summary.', 'tags': ['AI news'], 'hashtags': ['#AINews']}
        u.save(self.package / 'upload.json', self.meta)
        complete_review(self.package)
        self.channel_path = self.root / 'channel.json'
        u.save(self.channel_path, {'id': 'channel'})
        self.patcher = patch.object(u, 'CHANNEL_PATH', self.channel_path)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.yt = MagicMock()
        self.yt.channels.return_value.list.return_value.execute.return_value = {'items': [{'id': 'channel', 'snippet': {'title': '2moroBrief'}}]}
        self.yt.videos.return_value.insert.return_value.next_chunk.return_value = (None, {'id': 'video123'})
        self.yt.videos.return_value.list.return_value.execute.return_value = {'items': [{'status': {'privacyStatus': 'private', 'license': 'youtube', 'containsSyntheticMedia': True}}]}
        self.yt.videos.return_value.update.return_value.execute.return_value = {'status': {'privacyStatus': 'public'}}

    def test_final_selection_and_draft_rejected(self):
        self.assertEqual(u.select_package(self.final), self.package)
        with self.assertRaisesRegex(ValueError, 'directly inside'):
            u.select_package(self.final, self.root)
        other = self.final / '2026-09-12_other'
        other.mkdir()
        (other / 'final.mp4').write_bytes(b'video')
        with self.assertRaisesRegex(ValueError, 'Multiple'):
            u.select_package(self.final)

    def test_metadata_validation_and_sources(self):
        snippet = u.metadata(self.package)
        self.assertIn('https://example.com/release', snippet['description'])
        self.assertIn('#AINews', snippet['description'])
        self.assertEqual(snippet['title'], 'Example story #AINews')
        self.assertEqual(snippet['categoryId'], '28')
        brief = u.read(self.package / 'brief.json')
        brief['lane'] = 'politics'
        u.save(self.package / 'brief.json', brief)
        self.assertEqual(u.metadata(self.package)['categoryId'], '25')
        brief['lane'] = 'explainer'
        u.save(self.package / 'brief.json', brief)
        self.assertEqual(u.metadata(self.package)['categoryId'], '27')
        self.meta['title'] = 'x' * 101
        u.save(self.package / 'upload.json', self.meta)
        with self.assertRaisesRegex(ValueError, 'title'):
            u.metadata(self.package)

    def test_title_hashtags_are_case_insensitive_and_not_substring_matches(self):
        self.meta.update(title='Example #ainews #AInewsDaily', hashtags=['#AINews', '#Claude', '#Claude'])
        u.save(self.package / 'upload.json', self.meta)
        self.assertEqual(u.metadata(self.package)['title'], 'Example #ainews #AInewsDaily #Claude')
        self.meta.update(title='Example #AInewsDaily', hashtags=['#AINews'])
        u.save(self.package / 'upload.json', self.meta)
        self.assertEqual(u.metadata(self.package)['title'], 'Example #AInewsDaily #AINews')

    def test_title_limit_includes_hashtags_without_silent_truncation(self):
        self.meta['title'] = 'x' * 92
        u.save(self.package / 'upload.json', self.meta)
        self.assertEqual(len(u.metadata(self.package)['title']), 100)
        self.meta['title'] += 'x'
        u.save(self.package / 'upload.json', self.meta)
        with self.assertRaisesRegex(ValueError, 'including required hashtags'):
            u.metadata(self.package)

    def test_longform_title_omits_hashtags_but_keeps_description_hashtags(self):
        brief = u.read(self.package / 'brief.json')
        brief['format'] = 'longform'
        u.save(self.package / 'brief.json', brief)
        self.meta.update(title='Why NASA Shut Down Voyager Sensors #DeepSpace', hashtags=['#DeepSpace', '#2moroBrief'])
        u.save(self.package / 'upload.json', self.meta)
        snippet = u.metadata(self.package)
        self.assertEqual(snippet['title'], 'Why NASA Shut Down Voyager Sensors')
        self.assertNotIn('#', snippet['title'])
        self.assertIn('#DeepSpace', snippet['description'])
        self.assertIn('#2moroBrief', snippet['description'])

    def test_missing_metadata_and_thumbnail_block(self):
        (self.package / 'upload.json').unlink()
        with self.assertRaisesRegex(ValueError, 'upload.json'):
            u.metadata(self.package)
        (self.package / 'thumbnail.jpg').unlink()
        with self.assertRaisesRegex(ValueError, 'thumbnail'):
            u.select_package(self.final)

    def test_dry_run_never_contacts_youtube(self):
        args = argparse.Namespace(run_dir=None, dry_run=True, publish=False)
        with patch.object(u, 'service') as svc:
            self.assertEqual(u.run(args, self.final)['status'], 'ready')
            svc.assert_not_called()

    def test_retry_reuses_video_after_thumbnail_failure(self):
        snippet = u.metadata(self.package)
        self.yt.thumbnails.return_value.set.return_value.execute.side_effect = [RuntimeError('thumbnail denied'), {}]
        with self.assertRaisesRegex(RuntimeError, 'thumbnail denied'):
            u.execute_upload(self.package, snippet, False, self.yt)
        self.assertEqual(u.read(self.package / 'youtube_upload.json')['video_id'], 'video123')
        result = u.execute_upload(self.package, snippet, False, self.yt)
        self.assertTrue(result['thumbnail_set'])
        self.assertEqual(result['privacy'], 'private')
        insert_status = self.yt.videos.return_value.insert.call_args.kwargs['body']['status']
        self.assertNotIn('containsSyntheticMedia', insert_status)
        self.yt.videos.return_value.insert.assert_called_once()
        self.yt.videos.return_value.update.assert_not_called()
        u.execute_upload(self.package, snippet, False, self.yt)
        self.assertEqual(self.yt.thumbnails.return_value.set.call_count, 2)

    def test_politics_lane_discloses_synthetic_media(self):
        brief = u.read(self.package / 'brief.json')
        brief['lane'] = 'politics'
        u.save(self.package / 'brief.json', brief)
        u.execute_upload(self.package, u.metadata(self.package), False, self.yt)
        insert_status = self.yt.videos.return_value.insert.call_args.kwargs['body']['status']
        self.assertTrue(insert_status['containsSyntheticMedia'])

    def test_uncertain_upload_blocks_duplicate(self):
        self.yt.videos.return_value.insert.return_value.next_chunk.side_effect = RuntimeError('connection lost')
        snippet = u.metadata(self.package)
        with self.assertRaises(RuntimeError):
            u.execute_upload(self.package, snippet, False, self.yt)
        with self.assertRaisesRegex(ValueError, 'uncertain'):
            u.execute_upload(self.package, snippet, False, self.yt)
        self.yt.videos.return_value.insert.assert_called_once()

    def test_publish_waits_for_thumbnail_and_preserves_status(self):
        snippet = u.metadata(self.package)
        result = u.execute_upload(self.package, snippet, True, self.yt)
        self.assertEqual(result['privacy'], 'public')
        body = self.yt.videos.return_value.update.call_args.kwargs['body']
        self.assertTrue(body['status']['containsSyntheticMedia'])
        calls = str(self.yt.mock_calls)
        self.assertLess(calls.index('thumbnails().set('), calls.index('videos().update('))
        inserted = self.yt.videos.return_value.insert.call_args.kwargs['body']
        self.assertEqual(inserted['status']['privacyStatus'], 'private')
        self.assertEqual(inserted['snippet'], snippet)

    def test_changed_assets_and_wrong_channel_block(self):
        snippet = u.metadata(self.package)
        u.execute_upload(self.package, snippet, False, self.yt)
        (self.package / 'final.mp4').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'changed'):
            u.execute_upload(self.package, snippet, False, self.yt)
        u.save(self.channel_path, {'id': 'different'})
        with self.assertRaisesRegex(ValueError, 'Channel'):
            u.execute_upload(self.package, snippet, False, self.yt)

    def test_lock_prevents_concurrent_upload(self):
        (self.package / '.youtube-upload.lock').touch()
        args = argparse.Namespace(run_dir=None, dry_run=False, publish=False)
        with patch.object(u, 'service') as svc:
            with self.assertRaisesRegex(ValueError, 'lock'):
                u.run(args, self.final)
            svc.assert_not_called()


if __name__ == '__main__':
    unittest.main()
