#!/usr/bin/env python3
"""Run: python src/fetchers/test_trends_google.py"""

from datetime import datetime, timezone

import trends_google
from trends_google import parse_export, parse_traffic

SAMPLE = (
    '"Trends","Search volume","Started","Ended","Trend breakdown","Explore link"\n'
    '"stock market","200K+","November 5, 2026 at 3:10:00 PM UTC",,"stock market,nasdaq","https://x"\n'
    '"lotus","500+","November 5, 2026 at 5:00:00 AM UTC","November 5, 2026 at 6:00:00 AM UTC","Lotus","https://x"\n'
)

rows = parse_export(SAMPLE)
assert [r["query"] for r in rows] == ["stock market", "lotus"]
assert rows[0]["volume"] == 200_000 and rows[1]["volume"] == 500
assert rows[0]["started"] == datetime(2026, 11, 5, 15, 10, tzinfo=timezone.utc)
assert rows[0]["related"] == ["stock market", "nasdaq"] and rows[1]["related"] == ["Lotus"]
# An unreadable date costs that row its timestamp, not the whole list; rows sort by volume
rows = parse_export(SAMPLE.replace("November 5, 2026 at 5:00:00 AM UTC", "soon").replace('"500+"', '"900K+"'))
assert rows[0]["query"] == "lotus" and rows[0]["started"] is None
assert parse_traffic("1M+") == 1_000_000 and parse_traffic("") == 0

# Geos a pass misses are retried after a wait; ones that never load are left out
passes, waits = [], []
async def fake_pass(geos, hours, timeout_s):
    passes.append((list(geos), hours))
    return {g: [] for g in geos if g == "US" or (g == "IL" and len(passes) == 3)}
real_pass, trends_google.fetch_pass = trends_google.fetch_pass, fake_pass
got = trends_google.fetch_trending(["US", "IL", "FR"], hours=4, sleep=waits.append, clock=lambda: sum(waits))
assert sorted(got) == ["IL", "US"]
assert [p for p, _ in passes] == [["US", "IL", "FR"], ["IL", "FR"], ["IL", "FR"]] and {h for _, h in passes} == {4}
assert waits == list(trends_google.RETRY_DELAYS_S)
# One straggler among many geos isn't retried; nor is anything once the run's time is spent
passes.clear(); waits.clear()
trends_google.fetch_trending(["US"] * 9 + ["FR"], sleep=waits.append, clock=lambda: sum(waits))
assert len(passes) == 1
passes.clear()
trends_google.fetch_trending(["FR"], sleep=waits.append, clock=lambda: len(passes) * trends_google.RUN_TIMEOUT_S)
assert len(passes) == 1
trends_google.fetch_pass = real_pass

# Trends missing from the RSS get a Google News headline in their geo's language; misses keep related terms
trends_google.fetch_trending = lambda geos: {"IL": parse_export(SAMPLE)}
trends_google.fetch_headlines = lambda geo: {}
asked = []
news = {"stock market": ("Nasdaq drops 3%", "https://n"), "lotus": ("Lotus unveils EV", "https://l")}
trends_google.news_headline = lambda q, geo: asked.append((q, geo)) or news[q]
items = trends_google.fetch("IL", 5)
assert sorted(asked) == [("lotus", "IL"), ("stock market", "IL")]
assert items[0]["summary"] == "Nasdaq drops 3%" and items[0]["url"] == "https://n"  # names a related term
assert items[1]["summary"] == "Lotus unveils EV"  # its only related term is itself, so nothing to fall back on
# An off-topic News hit doesn't replace Google's own related terms
news["stock market"] = ("Weather turns cold", "https://w")
items = trends_google.fetch("IL", 5)
assert items[0]["summary"] == "nasdaq" and "trends.google.com" in items[0]["url"]
print("ok")
