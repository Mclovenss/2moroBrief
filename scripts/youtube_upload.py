"""Shared Final-only YouTube publishing. See PRODUCTION.md."""
import hashlib
import json
import os
import re
from contextlib import closing
from pathlib import Path

HOME = Path.home() / '.hermes'
TOKEN_PATH = HOME / 'youtube_token.json'
CLIENT_PATH = HOME / 'youtube_client.json'
CHANNEL_PATH = HOME / 'youtube_channel.json'
BASE = 'https://www.googleapis.com/auth/'
SCOPES = [BASE + 'youtube.upload', BASE + 'youtube.readonly', BASE + 'yt-analytics.readonly']  # analytics: tools/retention_report.py


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(path, data):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    temp.replace(path)


def get_creds():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    if not TOKEN_PATH.exists():
        raise ValueError('Run ./produce.ps1 youtube-auth --connect first.')
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        save(TOKEN_PATH, json.loads(creds.to_json()))
    if not creds.valid:
        raise ValueError('Login expired. Run ./produce.ps1 youtube-auth --connect.')
    return creds


def service():
    from googleapiclient.discovery import build
    return build('youtube', 'v3', credentials=get_creds(), cache_discovery=False)


def channel(yt):
    items = yt.channels().list(part='snippet', mine=True).execute().get('items', [])
    if len(items) != 1:
        raise ValueError('Expected exactly one authenticated YouTube channel.')
    return {'id': items[0]['id'], 'title': items[0]['snippet']['title']}


def auth(args):
    HOME.mkdir(parents=True, exist_ok=True)
    if args.connect:
        from google_auth_oauthlib.flow import InstalledAppFlow
        flow = InstalledAppFlow.from_client_secrets_file(str(args.client or CLIENT_PATH), SCOPES + [BASE + 'youtube.force-ssl'])
        creds = flow.run_local_server(port=0, timeout_seconds=180, prompt='consent')
        save(TOKEN_PATH, json.loads(creds.to_json()))
    current = channel(service())
    if CHANNEL_PATH.exists() and read(CHANNEL_PATH)['id'] != current['id']:
        raise ValueError('Authenticated channel differs from saved channel; review youtube_channel.json.')
    if not CHANNEL_PATH.exists():
        save(CHANNEL_PATH, current)
    return {'authenticated': True, 'channel': current, 'can_publish': get_creds().has_scopes([BASE + 'youtube.force-ssl'])}


def select_package(root, requested=None):
    root = root.resolve()
    if requested:
        package = requested.resolve()
    else:
        choices = sorted((p for p in root.iterdir() if p.is_dir() and re.match(r'^\d{4}-\d{2}-\d{2}_', p.name)), key=lambda p: p.name, reverse=True) if root.is_dir() else []
        if not choices:
            raise ValueError('No approved Final video found. Final approval is required first.')
        matches = [p for p in choices if p.name[:10] == choices[0].name[:10]]
        if len(matches) != 1:
            raise ValueError('Multiple newest Final videos; specify --run-dir: ' + ', '.join(p.name for p in matches))
        package = matches[0].resolve()
    if package.parent != root:
        raise ValueError('Upload requires a dedicated package directly inside 2moroBrief Final.')
    for name in ('final.mp4', 'brief.json', 'thumbnail.jpg'):
        path = package / name
        if path.resolve().parent != package or not path.is_file() or not path.stat().st_size:
            raise ValueError('Missing or invalid Final asset: ' + name)
    return package


def metadata(package):
    brief = read(package / 'brief.json')
    path = package / 'upload.json'
    if not path.exists():
        raise ValueError('Create upload.json with title, description, tags, hashtags from the verified brief. See PRODUCTION.md.')
    data = read(path)
    title, description = data.get('title', ''), data.get('description', '')
    tags, hashtags = data.get('tags'), data.get('hashtags')
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100 or any(c in title for c in '<>'):
        raise ValueError('SEO title must be 1-100 characters with no angle brackets.')
    if not isinstance(description, str) or not description.strip():
        raise ValueError('Description is required.')
    if not isinstance(tags, list) or not tags or any(not isinstance(t, str) or not t.strip() for t in tags):
        raise ValueError('tags must be a nonempty string array.')
    if sum(len(t) + (2 if ' ' in t else 0) for t in tags) + len(tags) - 1 > 500:
        raise ValueError('YouTube tags exceed 500 characters.')
    if not isinstance(hashtags, list) or not 1 <= len(hashtags) <= 5 or any(not isinstance(h, str) or not re.fullmatch(r'#[\w]+', h) for h in hashtags):
        raise ValueError('Provide 1-5 hashtags, e.g. #AINews.')
    title = title.strip()
    is_longform = brief.get('format') == 'longform'
    if is_longform:
        # Long-Form videos keep hashtags in the description only — hashtags in widescreen titles hurt Browse/Home CTR.
        title = re.sub(r'(?:\s+#[\w]+)+\s*$', '', title).strip()
        if not 1 <= len(title) <= 100:
            raise ValueError('Longform SEO title must be 1-100 characters.')
    else:
        title_hashtags = {h.casefold() for h in re.findall(r'#[\w]+', title)}
        for hashtag in hashtags:
            if hashtag.casefold() not in title_hashtags:
                title += ' ' + hashtag
                title_hashtags.add(hashtag.casefold())
        if len(title) > 100:
            raise ValueError('SEO title including required hashtags exceeds 100 characters; shorten the title or choose fewer relevant hashtags in upload.json.')
    sources = brief.get('sources', [])
    if not sources or any(not s.get('claim') or not s.get('publisher') or not re.match(r'https?://', s.get('url', '')) for s in sources):
        raise ValueError('Final brief must contain source provenance.')
    chapters_path = package / 'chapters.json'
    if chapters_path.is_file() and '00:00' not in description:
        chapters = read(chapters_path)
        if isinstance(chapters, list) and len(chapters) >= 2 and chapters[0].get('timestamp') == '00:00':
            description += '\n\nCHAPTERS\n' + '\n'.join(f"{c['timestamp']} {c['title']}" for c in chapters)
    missing = [u for u in dict.fromkeys(s['url'] for s in sources) if u not in description]
    if missing:
        description += '\n\nSources:\n' + '\n'.join(missing)
    description = (description + '\n\n' + ' '.join(h for h in hashtags if h not in description)).strip()
    if len(description.encode('utf-8')) > 5000 or any(c in description for c in '<>'):
        raise ValueError('Description exceeds 5000 UTF-8 bytes or contains angle brackets.')
    from PIL import Image
    thumb = package / 'thumbnail.jpg'
    with Image.open(thumb) as im:
        if im.format != 'JPEG':
            raise ValueError('thumbnail.jpg must be a JPEG image.')
        im.verify()
    if thumb.stat().st_size > 2 * 1024 * 1024:
        raise ValueError('YouTube thumbnail must be no larger than 2 MB.')
    # YouTube categories: 28 Science & Technology, 25 News & Politics, 27 Education. Lane comes from brief.json (AGENTS.md, Channel scope).
    category = {'politics': '25', 'explainer': '27', 'supernatural': '27', 'conspiracy': '27'}.get(brief.get('lane'), '28')
    return {'title': title.strip(), 'description': description, 'tags': tags, 'categoryId': category, 'defaultLanguage': 'en'}


def fingerprint(package, snippet):
    digest = hashlib.sha256(json.dumps(snippet, sort_keys=True).encode())
    for name in ('final.mp4', 'thumbnail.jpg'):
        with (package / name).open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
    return digest.hexdigest()


def execute_upload(package, snippet, publish, yt):
    from googleapiclient.http import MediaFileUpload
    current = channel(yt)
    if not CHANNEL_PATH.exists() or read(CHANNEL_PATH)['id'] != current['id']:
        raise ValueError('Channel is not configured or has changed. Run youtube-auth and review the channel.')
    receipt_path = package / 'youtube_upload.json'
    key = fingerprint(package, snippet)
    receipt = read(receipt_path) if receipt_path.exists() else {}
    if receipt and (receipt.get('fingerprint') != key or receipt.get('channel_id') != current['id']):
        raise ValueError('Previously uploaded package changed; review receipt before modifying the existing video.')
    if receipt and not receipt.get('video_id'):
        raise ValueError('Previous upload outcome is uncertain. Check YouTube Studio before retrying; do not delete the receipt blindly.')
    if not receipt:
        receipt = {'fingerprint': key, 'channel_id': current['id'], 'status': 'upload_started'}
        save(receipt_path, receipt)
        status = {'privacyStatus': 'private', 'selfDeclaredMadeForKids': False}
        upload_meta = read(package / 'upload.json') if (package / 'upload.json').exists() else {}
        if read(package / 'brief.json').get('lane') in ('politics', 'explainer') and upload_meta.get('disclose_synthetic_media', True):
            # Synthetic narrator plus illustrated politicians/public figures on political content: disclose (AGENTS.md, Channel scope).
            status['containsSyntheticMedia'] = True
        media = MediaFileUpload(str(package / 'final.mp4'), chunksize=8 * 1024 * 1024, resumable=True, mimetype='video/mp4')
        with closing(media.stream()):
            req = yt.videos().insert(part='snippet,status', body={'snippet': snippet, 'status': status}, media_body=media)
            response = None
            while response is None:
                _, response = req.next_chunk()
        receipt.update(video_id=response['id'], url='https://youtube.com/watch?v=' + response['id'], status='video_uploaded')
        save(receipt_path, receipt)
    if not receipt.get('thumbnail_set'):
        import time
        deadline = time.time() + 180
        while time.time() < deadline:
            proc = (yt.videos().list(part='processingDetails', id=receipt['video_id']).execute()
                    .get('items', [{}])[0].get('processingDetails', {}))
            status_val = proc.get('processingStatus')
            if status_val != 'processing':
                break
            time.sleep(5)
        media = MediaFileUpload(str(package / 'thumbnail.jpg'), mimetype='image/jpeg')
        with closing(media.stream()):
            yt.thumbnails().set(videoId=receipt['video_id'], media_body=media).execute()
        receipt.update(thumbnail_set=True, status='complete')
        save(receipt_path, receipt)
    actual = yt.videos().list(part='status', id=receipt['video_id']).execute()['items'][0]['status']
    if publish and actual['privacyStatus'] != 'public':
        writable = {k: v for k, v in actual.items() if k in {'privacyStatus', 'license', 'embeddable', 'publicStatsViewable', 'selfDeclaredMadeForKids', 'containsSyntheticMedia'}}
        writable['privacyStatus'] = 'public'
        actual = yt.videos().update(part='status', body={'id': receipt['video_id'], 'status': writable}).execute()['status']
    receipt['privacy'] = actual['privacyStatus']
    save(receipt_path, receipt)
    if publish and receipt['privacy'] != 'public':
        raise ValueError('YouTube kept the video private; inspect account/API project restrictions. Receipt saved.')

    # Optional post-publish engagement hooks: auto-add to lane series playlist & post debate first comment
    playlists_path = Path(__file__).resolve().parents[1] / 'youtube_playlists.json'
    if not receipt.get('playlist_added') and playlists_path.is_file():
        lane = read(package / 'brief.json').get('lane')
        pl_entry = read(playlists_path).get(lane)
        if isinstance(pl_entry, dict) and pl_entry.get('id'):
            try:
                yt.playlistItems().insert(
                    part='snippet',
                    body={'snippet': {'playlistId': pl_entry['id'], 'resourceId': {'kind': 'youtube#video', 'videoId': receipt['video_id']}}},
                ).execute()
                receipt['playlist_added'] = pl_entry['id']
                save(receipt_path, receipt)
            except Exception:
                pass

    upload_meta = read(package / 'upload.json') if (package / 'upload.json').exists() else {}
    pinned_q = str(upload_meta.get('pinned_comment') or '').strip()
    if publish and pinned_q and not receipt.get('comment_posted'):
        try:
            yt.commentThreads().insert(
                part='snippet',
                body={'snippet': {'videoId': receipt['video_id'], 'topLevelComment': {'snippet': {'textOriginal': pinned_q}}}},
            ).execute()
            receipt['comment_posted'] = True
            save(receipt_path, receipt)
        except Exception:
            pass

    return receipt


def run(args, final_root):
    package = select_package(final_root, args.run_dir)
    snippet = metadata(package)
    from tools.editorial_gate import validate_upload_package
    validate_upload_package(package)
    if args.dry_run:
        return {'status': 'ready', 'package': str(package), 'snippet': snippet, 'thumbnail': str(package / 'thumbnail.jpg'), 'privacy': 'public' if args.publish else 'private'}
    if args.publish and not get_creds().has_scopes([BASE + 'youtube.force-ssl']):
        raise ValueError('Publishing requires additional Google consent. Run ./produce.ps1 youtube-auth --connect.')
    lock = package / '.youtube-upload.lock'
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError('Upload lock exists. Check for another uploader before removing a stale lock.')
    try:
        os.close(fd)
        return execute_upload(package, snippet, args.publish, service())
    finally:
        lock.unlink(missing_ok=True)


def add_commands(sub):
    upload = sub.add_parser('upload', help='Upload an approved Final package with SEO metadata and thumbnail')
    upload.add_argument('--run-dir', type=Path)
    upload.add_argument('--dry-run', action='store_true')
    upload.add_argument('--publish', action='store_true', help='Requires an explicit user instruction to publish live')
    setup = sub.add_parser('youtube-auth', help='Verify channel connection or authorize once')
    setup.add_argument('--connect', action='store_true')
    setup.add_argument('--client', type=Path)


if __name__ == '__main__':
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from pipeline import main
    if len(sys.argv) == 1 or sys.argv[1] not in ('upload', 'youtube-auth'):
        sys.argv.insert(1, 'upload')
    main()
