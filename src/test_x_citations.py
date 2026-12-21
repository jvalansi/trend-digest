"""Grok invents post IDs (x.com/Fed/status/1870123456789012345); keep only posts its x_search cited."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "fetchers"))
from x import keep_cited

items = [
    {"title": "real", "url": "https://x.com/BullTheoryio/status/2135034723638682099"},
    {"title": "invented", "url": "https://x.com/Fed/status/1870123456789012345"},
    {"title": "no url"},
]
cited = {"https://x.com/i/status/2135034723638682099"}
out = keep_cited(items, cited)
assert [i["title"] for i in out] == ["real"], out
assert out[0]["url"] == "https://x.com/i/status/2135034723638682099"
print("ok")
