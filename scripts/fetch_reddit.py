#!/usr/bin/env python3
"""
fetch_reddit.py — the "eyes" for the artifact-mining skill.

Pulls what tradespeople actually say on Reddit (self-posts + the top comments under
them) and writes one JSONL line per artifact, in the exact shape the skill's Phase 1
ingests. Reddit is the first implemented source because it is genuinely accessible
(official API, free for personal use) and the trade subreddits are full of exactly the
"what I do is..." walkthroughs and "this is exactly my problem" comment clusters the
golden set is built on.

This is Layer B (sourcing). It is solution-neutral: it does NOT search for any
solution keywords. It pulls broadly from trade subreddits and lets the rubric (Layer A)
do all the filtering. That preserves the skill's blindness by design.

SETUP (once): run ../setup_fetcher.sh  (creates the python env + installs praw),
then put your Reddit credentials in ../config/reddit.env (see reddit.env.example).

RUN:   .venv/bin/python scripts/fetch_reddit.py --subs plumbing,electricians --top month --limit 50
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent
CONFIG = SKILL_ROOT / "config" / "reddit.env"
SUBS_FILE = SKILL_ROOT / "config" / "trade-subs.txt"
DEFAULT_OUT = SKILL_ROOT / "data"

try:
    import praw  # type: ignore
except ImportError:
    print(
        "ERROR: 'praw' is not installed in this Python.\n"
        "Run the one-time setup:  ./setup_fetcher.sh   (from the skill root)\n"
        "Then run this script with the venv python:  .venv/bin/python scripts/fetch_reddit.py ...",
        file=sys.stderr,
    )
    sys.exit(2)


# --- credentials ---------------------------------------------------------

def load_env(path: Path) -> dict:
    env = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    # actual environment variables win
    return {**env, **{k: v for k, v in os.environ.items() if k.startswith("REDDIT_")}}


def make_reddit() -> "praw.Reddit":
    env = load_env(CONFIG)
    cid = env.get("REDDIT_CLIENT_ID")
    secret = env.get("REDDIT_CLIENT_SECRET")
    ua = env.get("REDDIT_USER_AGENT", "artifact-mining/1.0 (research)")
    missing = [k for k, v in [("REDDIT_CLIENT_ID", cid), ("REDDIT_CLIENT_SECRET", secret)] if not v]
    if missing:
        print(
            "ERROR: missing Reddit credentials: " + ", ".join(missing) + "\n"
            f"Create {CONFIG.relative_to(SKILL_ROOT)} from config/reddit.env.example.\n"
            "How to get them (free, ~2 min):\n"
            "  1. Log in to Reddit, go to https://www.reddit.com/prefs/apps\n"
            "  2. 'create another app' -> type: script\n"
            "  3. name: anything; redirect uri: http://localhost\n"
            "  4. client_id = the short string under the app name\n"
            "  5. client_secret = the longer 'secret'\n"
            "  6. put both in config/reddit.env with REDDIT_USER_AGENT="
            "'artifact-mining/1.0 by <your-reddit-name>'",
            file=sys.stderr,
        )
        sys.exit(2)
    reddit = praw.Reddit(client_id=cid, client_secret=secret, user_agent=ua)
    reddit.read_only = True
    return reddit


# --- helpers -------------------------------------------------------------

def iso(epoch: float | None) -> str | None:
    if not epoch:
        return None
    return dt.datetime.fromtimestamp(epoch, tz=dt.timezone.utc).isoformat()


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def load_subs(arg: str | None) -> list[str]:
    if arg:
        return [s.strip() for s in arg.split(",") if s.strip()]
    if not SUBS_FILE.exists():
        return []
    out = []
    for line in SUBS_FILE.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


# --- fetching ------------------------------------------------------------

def iter_submissions(reddit, sub: str, category: str, time_window: str, limit: int):
    sr = reddit.subreddit(sub)
    if category == "hot":
        return sr.hot(limit=limit)
    if category == "new":
        return sr.new(limit=limit)
    return sr.top(time_filter=time_window, limit=limit)


def submission_artifact(sub) -> dict:
    return {
        "source": "reddit",
        "venue": f"r/{sub.subreddit.display_name}",
        "url": sub.url,
        "date": iso(sub.created_utc),
        "kind": "submission",
        "thread_id": sub.id,
        "parent_id": None,
        "author": str(sub.author) if sub.author else "[deleted]",
        "title": sub.title,
        "body": sub.selftext or "",
        "score": sub.score,
        "num_comments": sub.num_comments,
    }


def comment_artifact(sub, c) -> dict:
    return {
        "source": "reddit",
        "venue": f"r/{sub.subreddit.display_name}",
        "url": f"https://reddit.com{c.permalink}",
        "date": iso(c.created_utc),
        "kind": "comment",
        "thread_id": sub.id,
        "parent_id": c.parent_id,
        "author": str(c.author) if c.author else "[deleted]",
        "title": None,
        "body": c.body or "",
        "score": c.score,
        "num_comments": None,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch tradespeople's self-disclosure from Reddit.")
    ap.add_argument("--subs", help="comma list of subreddits (default: all in config/trade-subs.txt)")
    ap.add_argument("--category", choices=["hot", "new", "top"], default="top")
    ap.add_argument("--time", choices=["hour", "day", "week", "month", "year", "all"], default="month",
                    help="time window for --category top")
    ap.add_argument("--limit", type=int, default=50, help="submissions per subreddit")
    ap.add_argument("--comments", type=int, default=20, help="top comments to fetch per submission")
    ap.add_argument("--min-len", type=int, default=40, help="skip bodies shorter than this (noise filter)")
    ap.add_argument("--out", help="output .jsonl (default: data/artifacts-<timestamp>.jsonl)")
    ap.add_argument("--self-test", action="store_true", help="validate creds + fetch ONE item, write nothing")
    args = ap.parse_args()

    subs = load_subs(args.subs)
    if not subs:
        print("ERROR: no subreddits. Pass --subs a,b,c or put some in config/trade-subs.txt", file=sys.stderr)
        return 2

    reddit = make_reddit()

    if args.self_test:
        sub = subs[0]
        print(f"self-test: credentials OK, pulling 1 item from r/{sub}...")
        try:
            s = next(iter_submissions(reddit, sub, args.category, args.time, 1))
            print(f"  ok: '{s.title[:70]}' (r/{s.subreddit.display_name}, score {s.score})")
            print("self-test PASSED. Credentials work.")
        except Exception as e:
            print(f"self-test FAILED: {e}", file=sys.stderr)
            return 1
        return 0

    out_path = Path(args.out) if args.out else DEFAULT_OUT / f"artifacts-{dt.datetime.now():%Y%m%d-%H%M%S}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    seen_text: set[str] = set()
    n_sub = n_com = n_skip = 0
    print(f"fetching r/{', r/'.join(subs)}  [{args.category}/{args.time}]  limit={args.limit} comments={args.comments}")

    with out_path.open("w") as f:
        for sub_name in subs:
            try:
                submissions = list(iter_submissions(reddit, sub_name, args.category, args.time, args.limit))
            except Exception as e:
                print(f"  ! r/{sub_name}: {e}", file=sys.stderr)
                continue
            for sub in submissions:
                try:
                    art = submission_artifact(sub)
                    t = norm(art["body"] or art["title"] or "")
                    if not t or len(art["body"]) < args.min_len:
                        n_skip += 1
                    elif t in seen_text:
                        n_skip += 1
                    else:
                        seen_text.add(t)
                        f.write(json.dumps(art) + "\n")
                        n_sub += 1
                    # comments
                    sub.comments.replace_more(limit=0)
                    comments = [c for c in sub.comments.list() if isinstance(c, praw.models.Comment)]
                    comments.sort(key=lambda c: getattr(c, "score", 0) or 0, reverse=True)
                    for c in comments[: args.comments]:
                        cart = comment_artifact(sub, c)
                        ct = norm(cart["body"])
                        if len(cart["body"]) < args.min_len or ct in seen_text:
                            n_skip += 1
                            continue
                        seen_text.add(ct)
                        f.write(json.dumps(cart) + "\n")
                        n_com += 1
                except Exception as e:
                    print(f"  ! submission skipped: {e}", file=sys.stderr)
            print(f"  r/{sub_name}: done")

    print(f"\nWrote {n_sub + n_com} artifacts ({n_sub} posts, {n_com} comments; skipped {n_skip} short/dup) -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
