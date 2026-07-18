#!/usr/bin/env bash
# One-time setup for the Reddit gatherer. Creates a private python env inside the
# skill and installs praw (the official Reddit library). Safe to re-run.
set -e
cd "$(dirname "$0")"   # script lives in the skill root

echo "==> creating python env (.venv)"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi

echo "==> installing praw"
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet "praw>=7.7"

echo
echo "==> verifying"
.venv/bin/python -c "import praw; print('praw', praw.__version__, 'OK')"

echo
echo "Done. Next:"
echo "  1) Put your Reddit credentials in config/reddit.env (copy config/reddit.env.example)"
echo "  2) Test them:        .venv/bin/python scripts/fetch_reddit.py --self-test"
echo "  3) Gather posts:     .venv/bin/python scripts/fetch_reddit.py --subs plumbing,electricians --top month --limit 50"
