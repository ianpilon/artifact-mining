#!/usr/bin/env python3
"""
fetch_reddit_rss.py — the zero-setup Reddit gatherer (works, no login, no app).

Reddit's .json feeds now require OAuth (HTTP 403), but Reddit's PUBLIC RSS feeds —
the format meant for feed readers — remain open and need NO credentials. This script
uses those. Per spec section 7 (flag, don't hand-wave): the access method here is
Reddit's public Atom/RSS syndication. It is rate-limited, so we run politely: a delay
between requests and clean back-off on HTTP 429.

Same output shape as fetch_reddit.py: one JSONL artifact per line, posts + the top
comments under each. Solution-neutral — pulls broadly from trade subreddits, never by
solution keyword.

RUN (system python, no venv, no deps, no credentials):
  python3 scripts/fetch_reddit_rss.py --top month --limit 30 --comments 15
  python3 scripts/fetch_reddit_rss.py --subs plumbing,electricians --self-test
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import ssl
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent
SUBS_FILE = SKILL_ROOT / "config" / "trade-subs.txt"
DEFAULT_OUT = SKILL_ROOT / "data"
USER_AGENT = "artifact-mining/1.0 (personal research feed reader; respects rate limits)"
BASE = "https://www.reddit.com"
ATOM = "{http://www.w3.org/2005/Atom}"

try:
    import certifi
    _SSL = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _SSL = ssl.create_default_context()


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def load_subs(arg: str | None) -> list[str]:
    if arg:
        return [s.strip() for s in arg.split(",") if s.strip()]
    if not SUBS_FILE.exists():
        return []
    return [l.strip() for l in SUBS_FILE.read_text().splitlines() if l.strip() and not l.startswith("#")]


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", s or ""))).strip()


def iso_date(s: str | None) -> str | None:
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).isoformat()
    except Exception:
        return s


def fetch(url: str, timeout: int = 25, retries: int = 3) -> bytes:
    """Fetch bytes, backing off on rate-limiting (429)."""
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml,application/atom+xml,application/xml"})
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=_SSL) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 10 * (attempt + 1) + random.uniform(0, 3)
                print(f"    (rate-limited; backing off {wait:.0f}s)", file=sys.stderr)
                time.sleep(wait)
                continue
            raise
        except urllib.error.URLError as e:
            if attempt < retries - 1:
                time.sleep(5)
                continue
            raise
    raise RuntimeError("rate-limited too many times; try again later or reduce --limit/--subs")


def parse_entries(xml_bytes: bytes) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    out = []
    for e in root.findall(f"{ATOM}entry"):
        link_el = e.find(f"{ATOM}link")
        content = e.find(f"{ATOM}content")
        out.append({
            "title": (e.findtext(f"{ATOM}title") or "").strip(),
            "author": (e.findtext(f"{ATOM}author/{ATOM}name") or "").strip(),
            "link": link_el.get("href") if link_el is not None else "",
            "updated": e.findtext(f"{ATOM}updated"),
            "id": (e.findtext(f"{ATOM}id") or "").strip(),
            "content_html": content.text if content is not None else "",
        })
    return out


def post_id_from_link(link: str) -> str | None:
    m = re.search(r"/comments/([a-z0-9]+)", link or "")
    return m.group(1) if m else None


def sub_from_link(link: str) -> str | None:
    m = re.search(r"reddit\.com/r/([^/]+)/comments", link or "")
    if m:
        return m.group(1)
    return None


def nice_delay(base: float):
    time.sleep(base + random.uniform(0.3, 1.0))


def fetch_listing(sub: str, category: str, time_window: str, limit: int):
    params = {"limit": str(limit), "t": time_window}
    url = f"{BASE}/r/{sub}/{category}/.rss?{urllib.parse.urlencode(params)}"
    return parse_entries(fetch(url))


def fetch_comments(sub: str, post_id: str, limit: int):
    url = f"{BASE}/r/{sub}/comments/{post_id}/.rss?limit={limit}"
    return parse_entries(fetch(url))


def main() -> int:
    ap = argparse.ArgumentParser(description="Zero-setup Reddit gatherer via public RSS feeds (no login, no app).")
    ap.add_argument("--subs", help="comma list of subreddits (default: all in config/trade-subs.txt)")
    ap.add_argument("--category", choices=["hot", "new", "top"], default="top")
    ap.add_argument("--time", choices=["hour", "day", "week", "month", "year", "all"], default="month")
    ap.add_argument("--limit", type=int, default=30, help="posts per subreddit")
    ap.add_argument("--comments", type=int, default=15, help="top comments per post")
    ap.add_argument("--min-len", type=int, default=40, help="skip bodies shorter than this")
    ap.add_argument("--delay", type=float, default=3.0, help="polite seconds between requests")
    ap.add_argument("--out", help="output .jsonl (default: data/artifacts-<timestamp>.jsonl)")
    ap.add_argument("--self-test", action="store_true", help="fetch ONE post (no comments), write nothing")
    args = ap.parse_args()

    subs = load_subs(args.subs)
    if not subs:
        print("ERROR: no subreddits. Pass --subs a,b,c or put some in config/trade-subs.txt", file=sys.stderr)
        return 2

    if args.self_test:
        sub = subs[0]
        print(f"self-test: fetching top post from r/{sub} via public RSS (no login)...")
        try:
            entries = fetch_listing(sub, args.category, args.time, 1)
            if not entries:
                print("  no entries returned.")
                return 1
            e = entries[0]
            print(f"  ok: '{e['title'][:70]}' by {e['author']}")
            print("self-test PASSED. Public RSS feeds reachable — no login needed.")
        except Exception as e:
            print(f"self-test FAILED: {e}", file=sys.stderr)
            return 1
        return 0

    out_path = Path(args.out) if args.out else DEFAULT_OUT / f"artifacts-{dt.datetime.now():%Y%m%d-%H%M%S}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    seen: set[str] = set()
    n_post = n_com = n_skip = 0
    print(f"fetching r/{', r/'.join(subs)}  [{args.category}/{args.time}]  limit={args.limit} comments={args.comments}")
    print(f"(polite delay {args.delay}s between requests — this will take a while for many subs)")

    with out_path.open("w") as f:
        for sub_name in subs:
            try:
                posts = fetch_listing(sub_name, args.category, args.time, args.limit)
            except Exception as e:
                print(f"  ! r/{sub_name}: {e}", file=sys.stderr)
                continue
            nice_delay(args.delay)
            for p in posts:
                sub_real = sub_from_link(p["link"]) or sub_name
                pid = post_id_from_link(p["link"])
                body = strip_tags(p["content_html"])
                # prefer selftext in content; title as fallback identifier
                t = norm(body or p["title"])
                if len(body) >= args.min_len and t and t not in seen:
                    seen.add(t)
                    f.write(json.dumps({
                        "source": "reddit-rss", "venue": f"r/{sub_real}", "url": p["link"],
                        "date": iso_date(p["updated"]), "kind": "submission", "thread_id": pid,
                        "parent_id": None, "author": p["author"].replace("/u/", "u/"),
                        "title": p["title"], "body": body, "score": None, "num_comments": None,
                    }) + "\n")
                    n_post += 1
                else:
                    n_skip += 1
                # comments
                if pid and args.comments > 0:
                    try:
                        nice_delay(args.delay)
                        comms = fetch_comments(sub_real, pid, args.comments)
                    except Exception as e:
                        print(f"    (comments skipped for {pid}: {e})", file=sys.stderr)
                        comms = []
                    for c in comms:
                        cbody = strip_tags(c["content_html"])
                        ct = norm(cbody)
                        if len(cbody) >= args.min_len and ct not in seen:
                            seen.add(ct)
                            f.write(json.dumps({
                                "source": "reddit-rss", "venue": f"r/{sub_real}", "url": c["link"],
                                "date": iso_date(c["updated"]), "kind": "comment", "thread_id": pid,
                                "parent_id": None, "author": c["author"].replace("/u/", "u/"),
                                "title": None, "body": cbody, "score": None, "num_comments": None,
                            }) + "\n")
                            n_com += 1
                        else:
                            n_skip += 1
            print(f"  r/{sub_name}: done ({n_post + n_com} so far)")

    print(f"\nWrote {n_post + n_com} artifacts ({n_post} posts, {n_com} comments; skipped {n_skip} short/dup) -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
