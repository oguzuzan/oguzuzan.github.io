"""After publishing: tell Bing and the other IndexNow search engines which pages are new or changed.
Google does not take part, it reads sitemap.xml."""
import json, pathlib, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from content import INDEXNOW_KEY

since = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
maps = "".join((ROOT / "_site" / f).read_text("utf-8") for f in ["sitemap.xml", "moved.xml"])
urls = [u for u, changed in re.findall(r"<loc>(.*?)</loc><lastmod>(.*?)</lastmod>", maps) if changed >= since]
if urls:
    req = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps({"host": urls[0].split("/")[2], "key": INDEXNOW_KEY, "urlList": urls}).encode(),
                                 {"Content-Type": "application/json; charset=utf-8"})
    print(len(urls), "addresses sent, answer", urllib.request.urlopen(req, timeout=30).status)
