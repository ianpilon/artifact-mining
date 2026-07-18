# artifact-mining

A pi skill that mines existing artifacts of self-disclosure (reviews, forums, comment threads)
for the hottest, most-validated problems a target population already has — in their own words —
and ranks **where to dig.** Discovery, not validation.

Built from the *Artifact-Mining Agent — Spec*.

## Install

This is a **skill**: instructions an AI coding agent (Claude Code or pi) runs. The repo root *is*
the skill, so installing is one `git clone` into your agent's skills folder.

**Claude Code**

```bash
git clone https://github.com/ianpilon/artifact-mining.git ~/.claude/skills/artifact-mining
```

**pi**

```bash
git clone https://github.com/ianpilon/artifact-mining.git ~/.pi/agent/skills/artifact-mining
```

Then start your agent and run the skill (see [Use](#use--zero-setup) below). The core RSS
gatherer and the calibration gate need only **Python 3.9+** (standard library, no `pip install`).
The optional official-API gatherer needs `praw` — see [requirements.txt](requirements.txt) and
`setup_fetcher.sh`.

> **Note:** you need an AI agent (Claude Code or pi) to run the "brain" that scores and ranks.
> The skill is not a standalone binary — the ranking is reasoning the agent performs by following
> `SKILL.md`.

## What it does

- Ranks problems **blind to the solution.** The builder's solution vocabulary lives in exactly
  one sealed file (`references/skill-fit.md`) and only enters in a final, read-only pass that
  cannot re-rank anything. This is the governing design principle.
- Scores candidates on four pain markers (workaround, frequency, consequence, wallet), with
  consequence & wallet weighted ~2×.
- Calibrates against a golden set (G1–G9 from the spec + C1–C6) that doubles as a few-shot
  anchor and a regression test you must pass before any run is trusted.
- Outputs 6–8 ranked problem themes, then a fenced skill-fit pass that flags any high-heat
  cluster that is *not* a fit for what you build.

## Two layers

- **Layer A — the brain (this skill).** Source-agnostic: it reasons over whatever text it's
  handed. `SKILL.md` + `scripts/selfcheck.py` (calibration gate) + rubric + schemas.
- **Layer B — the eyes (gatherers).** `scripts/fetch_reddit_rss.py` pulls what tradespeople say
  on Reddit **with zero setup** (public RSS feeds, no login, no app) and writes JSONL the brain
  ingests. `data/sample-artifacts.jsonl` is a synthetic bundle for testing the pipeline offline.

## Use — zero setup

```bash
cd ~/.pi/agent/skills/artifact-mining

# gather where tradespeople talk (plumbers, electricians, HVAC, builders, ...)
python3 scripts/fetch_reddit_rss.py --top month --limit 30 --comments 15

# quick check the feeds are reachable
python3 scripts/fetch_reddit_rss.py --subs plumbing --self-test
```

Reddit rate-limits anonymous RSS, so the fetcher backs off politely on 429. Use a few subs and a
modest limit per run; space runs out rather than hammering it. For higher volume there's an
optional official-API path (`scripts/fetch_reddit.py` + praw, needs a free Reddit app) — but you
do **not** need it.

In pi:

```
/skill:artifact-mining              # full run (scope + gather/supply artifacts -> ranked report)
/skill:artifact-mining gather       # run the RSS fetcher to produce an artifacts file
/skill:artifact-mining calibrate    # Phase 0 only: golden-set calibration gate
/skill:artifact-mining score <x>    # score one chunk against the rubric
```

## Calibration gate

```bash
python3 scripts/selfcheck.py --labels /tmp/your-blind-labels.json
```

Accepts a JSON array or JSONL. Exit 0 = calibration holds; exit 1 = drift — fix the rubric/anchors
before trusting a run.

## Structure

See [SKILL.md](SKILL.md). Per-source access details in
[references/access-plan.md](references/access-plan.md).
