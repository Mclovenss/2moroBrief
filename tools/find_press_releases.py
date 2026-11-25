import urllib.request
import re

url = "https://www.aft.org/press-release"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
try:
    html = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", errors="ignore")
    links = re.findall(r'href=["\'](/press-release/[^"\']+)["\']', html)
    for l in set(links):
        print("https://www.aft.org" + l)
except Exception as e:
    print(e)
