import urllib.request
import re
from tools.source_grounding import html_text

urls = [
    "https://peoplesworld.org/article/labor-civil-rights-groups-sue-to-stop-ice-at-the-polls/",
    "https://www.justice.gov/crt/statutes-enforced-voting-section",
    "https://naacp.org/news",
    "https://truthout.org",
]

for u in urls:
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        resp = urllib.request.urlopen(req, timeout=10)
        html = resp.read().decode("utf-8", errors="ignore")
        print(f"OK: {u} (len={len(html)})")
    except Exception as e:
        print(f"ERR: {u}: {e}")
