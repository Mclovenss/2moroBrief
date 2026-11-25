import urllib.request
import json
from pathlib import Path

def download_wiki_thumb(title, out_path):
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
    req = urllib.request.Request(url, headers={'User-Agent': '2moroBrief-Bot/1.0'})
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        thumb_url = data.get('thumbnail', {}).get('source')
        # get higher res by replacing /thumb/ and width
        orig_url = data.get('originalimage', {}).get('source', thumb_url)
        print(f"{title} image URL: {orig_url}")
        
    req_img = urllib.request.Request(orig_url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req_img) as resp:
        Path(out_path).write_bytes(resp.read())
        print(f"Saved to {out_path} ({Path(out_path).stat().st_size} bytes)")

download_wiki_thumb("Sam_Altman", "runs/claude-hacks-openai-codebase-20260918/sam_altman_ref.jpg")
download_wiki_thumb("Mustafa_Suleyman", "runs/claude-hacks-openai-codebase-20260918/mustafa_suleyman_ref.jpg")
