#!/usr/bin/env python3
"""
Reddit trending fetcher — hot posts from subreddits, read through the server's logged-in Chrome
(~/reddit-tool/reddit_browser.py). Reddit blocks this server's plain requests and RSS.

Usage:
  python fetchers/trends_reddit.py [--limit N] [--mode news|tech|finance|science]

Output: JSON array of normalized items to stdout. Exits 1 when no subreddit could be read, so the
digest reports the section as "fetcher failed" rather than "no items".
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

from stats import score_items

sys.path.append(os.path.expanduser("~/reddit-tool"))
import reddit_browser  # noqa: E402

SUBREDDITS = {
    "tech": ["technology", "programming", "learnprogramming", "compsci", "webdev", "MachineLearning", "Futurology"],
    "finance": ["investing", "stocks", "wallstreetbets", "economics"],
    "science": ["science"],
}


def to_items(children: list[dict]) -> list[dict]:
    items = []
    for child in children:
        post = child["data"]
        if post.get("stickied") or post.get("is_self") and not post.get("selftext"):
            continue
        published = datetime.fromtimestamp(post["created_utc"], tz=timezone.utc).isoformat()
        items.append({
            "title": post["title"].strip(),
            "summary": post.get("selftext", "")[:300].strip(),
            "url": f"https://reddit.com{post['permalink']}",
            "article_url": post.get("url", ""),
            "source": "Reddit",
            "category": "news",
            "score": post.get("score", 0),
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "published_at": published,
        })
    return items


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=25, help="Posts per subreddit (default: 25)")
    parser.add_argument("--mode", default="news", choices=["news", "tech", "finance", "science"], help="Subreddit set (default: news)")
    args = parser.parse_args()

    # /r/<sub>.json is the hot listing; /r/<sub>/hot.json answers 403 even in the browser
    paths = {"popular": f"/r/popular.json?limit={args.limit}"} if args.mode == "news" else {
        sub: f"/r/{sub}.json?limit={args.limit}" for sub in SUBREDDITS[args.mode]}
    all_items, errors = [], []
    try:
        with reddit_browser.Session() as session:
            for sub, path in paths.items():
                try:
                    items = to_items(session.listing(path))
                    all_items.extend(items)
                    print(f"  Reddit r/{sub}: {len(items)} items", file=sys.stderr)
                except Exception as e:
                    errors.append(e)
                    print(f"  Reddit r/{sub}: ERROR — {e}", file=sys.stderr)
    except Exception as e:  # browser down or hung
        errors.append(e)
        print(f"  Reddit: browser unavailable — {e}", file=sys.stderr)
    if not all_items and errors:
        sys.exit(1)

    all_items = score_items(all_items, "Reddit", "score", "upvotes")
    all_items = sorted(all_items, key=lambda x: x["engagement"], reverse=True)[:20]
    print(f"  Reddit total (capped): {len(all_items)} items", file=sys.stderr)

    print(json.dumps(all_items, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
