import sys

import trends_reddit  # puts ~/reddit-tool on sys.path
import reddit_browser


class FakeSession:
    paths = []
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def listing(self, path):
        self.paths.append(path)
        if "hot.json" in path:
            raise RuntimeError("reddit 403")  # blocked even in the browser (2026-12-07)
        return [{"data": {"title": "t", "permalink": "/r/science/comments/a/t/", "created_utc": 0, "score": 5}}]


class DownSession:
    def __enter__(self): raise TimeoutError("browser didn't answer")
    def __exit__(self, *a): pass


def run(session, mode):
    reddit_browser.Session = session
    sys.argv = ["trends_reddit.py", "--mode", mode, "--limit", "3"]
    try:
        trends_reddit.main()
        return 0
    except SystemExit as e:
        return e.code


if __name__ == "__main__":
    assert run(FakeSession, "science") == 0
    assert FakeSession.paths == ["/r/science.json?limit=3"], FakeSession.paths  # hot listing that isn't blocked
    assert run(FakeSession, "news") == 0 and FakeSession.paths[-1] == "/r/popular.json?limit=3"
    assert run(DownSession, "tech") == 1  # a dead browser is "fetcher failed", not "no items"
    print("ok")
