---
name: artifact-mining
description: "On-demand discovery tool that mines existing artifacts of self-disclosure (reviews, forums, comment threads) for the hottest, most-validated problems a target population already has, in their own words, then ranks where to dig. Discovery, not validation. Ranks problems BLIND to the builder's solution — the solution only enters in a final fenced, read-only skill-fit pass. Use when deciding what to build next for a population: feed it harvested artifacts, get a ranked 'where to dig' report of 6-8 problem themes. NOT a continuous monitor and NOT validation — it surfaces candidate fires; live interviews confirm them."
license: MIT
compatibility: "Runnable as a skill on its own. The golden-set calibration gate needs Python 3.9+ (scripts/selfcheck.py). Data sourcing is out of skill scope — feed it artifacts you harvested per references/access-plan.md."
metadata:
  author: ianpilon
  version: "1.0"
  source_spec: "Artifact-Mining Agent — Spec"
---

# Artifact-Mining

Find **where to dig** — the hottest, most-validated problems a target population already has,
expressed in their own words — by mining existing artifacts of self-disclosure (reviews, forums,
comment threads). This is **discovery, not validation.** It surfaces candidate fires; live
interviews confirm them.

Deliverable: **one structured report per run.** Ranked problem themes, not a quote firehose.

## The governing principle — read this twice

> **The agent ranks problems blind to the solution. It does not know what the builder is planning
> to build until the very last step. This is deliberate.**

A solution-primed agent can only ever hand back a reflection of the starting assumption, and the
highest-value outcome is finding the hot problem that wasn't on the list.

**Therefore: the words "AI", "second brain", "voice", "assistant", "automation" and any other
solution vocabulary MUST NOT appear anywhere in the scoring, clustering, or ranking.** They live
in exactly one place — `references/skill-fit.md` — which you do not open until Phase 5, after the
ranking is locked.

Treat that file as sealed. Do not peek, summarize, or let it color earlier phases.

## Scope (problem-and-population, solution-stripped)

- **Population:** SMB owners and operators (roughly <50 employees), and the people who work for them.
- **Activity surface:** how they **capture, find, hand off, and act on** information in the course
  of running the business — notes, customer details, follow-ups, who-said-what, where-things-are.
  Stated as the underlying job, NOT as a product category. Do not narrow to "note-taking apps" or
  any tool class — that smuggles a solution back in.
- **Out of scope:** complaints about a specific named product's bug/pricing with no underlying
  workflow pain behind it.

Scoping on **population + activity** sharpens precision honestly. Scoping on a solution
("problems a voice assistant could solve") is contamination. Keep to the former.

## How a run works (6 phases)

Run these in order. Do not skip Phase 0.

### Phase 0 — Calibration gate (mandatory, before every trusted run)

Before trusting any run, the agent must reproduce the golden labels. This is spec section 3:
*"re-run them periodically and check the agent still labels them the way I did."*

1. Read `golden-set.jsonl`. Use ONLY the `verbatim` field of each `G1..G9` as input. **Do not look
   at `label`, `markers`, or `heat`** — grade each one blind against [the rubric](references/rubric.md).
2. For each, produce `{id, label (STRONG|WEAK|NOISE), heat, markers{workaround,frequency,consequence,wallet}}`.
3. Write the array to a temp file, e.g. `/tmp/am-labels.json`.
4. Run the diff:

```bash
cd "$(dirname "$0")/.."   # skill root
python3 scripts/selfcheck.py --labels /tmp/am-labels.json
```

5. **If the script exits non-zero (CALIBRATION FAILED), STOP.** Do not proceed to a real run.
   The rubric or few-shot anchors drifted; re-read the rubric, fix the labeling behavior, and
   re-run Phase 0 until it passes. Record the result in the report's `calibration` block.

The golden set (`G1..G9`) is also the few-shot anchor set — these examples define the labeling
calibration. Keep them in mind when scoring real candidates.

### Phase 1 — Ingest + dedup

- **Gather** artifacts with a Layer B fetcher (source-neutral — never by solution
  keyword). The implemented, **zero-setup** source is **Reddit via public RSS**
  (`scripts/fetch_reddit_rss.py`) — no login, no app, no credentials. It covers the
  trade subreddits where tradespeople talk. An official-API variant
  (`scripts/fetch_reddit.py`) exists for higher volume once you have app credentials,
  but you do not need it. A synthetic bundle lives at `data/sample-artifacts.jsonl`
  for an end-to-end pipeline test without any network.

```bash
# ZERO SETUP — public RSS feeds, no login, no app:
python3 scripts/fetch_reddit_rss.py --top month --limit 30 --comments 15
python3 scripts/fetch_reddit_rss.py --subs plumbing,electricians --self-test
```

  Reddit rate-limits anonymous RSS, so this runs politely (built-in backoff on 429).
  Prefer fewer subs / smaller limits per run; space runs out.

  If you (or the user) supply artifacts another way (pasted text, a file), that's
  fine — anything shaped per [artifact.schema.json](templates/artifact.schema.json)
  (or raw text the agent wraps) feeds Phase 1 the same way.

- Record `meta.sources` with the access method per source (spec §7: flag, don't
  hand-wave).
- **Dedup before scoring.** Cross-source near-duplicates and reposts inflate
  corroboration. Fingerprint on normalized verbatim; count near-dups as one
  independent voice. (The fetcher already exact-dedups within a run.)
- Provenance is non-negotiable: every artifact keeps its link and date.

### Phase 2 — Score (rubric)

- Score each surviving candidate against [the rubric](references/rubric.md). Apply the hard
  exclusions: pure feature-wishes, bare rage, pricing-without-workflow, and praise are NOT signals.
- Emit one [signal record](templates/signal.schema.json) per signal: verbatim (unedited), the
  underlying activity (as a job, not a tool), the workaround described, the four markers, heat
  (0–10, consequence & wallet ~2×), and notes citing the evidence.
- **Optimize for precision, not recall.** When in doubt, exclude. Throwing away 9,900 of 10,000
  is the job. 20 real fires beats 500 maybes.

### Phase 3 — Cluster by job-to-be-done

- Cluster signals by the **underlying problem / job-to-be-done**, NOT by keyword.
- A cluster is stronger when it spans multiple independent venues (reviews AND forums AND
  comments) — source diversity is a quality metric, not just coverage.
- `corroboration` counts only independent voices (post-dedup).

### Phase 4 — Rank clusters (BLIND — the "where to dig" payload)

Rank clusters. A cluster ranks higher when:

- more **independent sources** hit it,
- more of those sources show **consequence/wallet** markers,
- the **average heat** is higher.

**Volume of low-marker mentions ranks low** — 200 mild gripes lose to 12 hot ones.

Output the **top 6–8 clusters**, each with: a one-line problem statement in the population's own
language, the marker profile across the cluster, source diversity, average heat, and the **3
hottest verbatims** under it. Lock this ranked list. See [report schema](templates/report.schema.json).

### Phase 5 — Fenced skill-fit pass (READ-ONLY, runs LAST)

> The ranking just happened on the merits, **blind**. Do not let this step re-order, filter, or
> re-weight clusters.

1. NOW read `references/skill-fit.md`. Tag each cluster **strong-fit / partial-fit / no-fit**
   against the builder's capabilities, with one line of why.
2. **Surface, explicitly, every high-heat cluster that is `no-fit`.** Do not bury them. These are
   the most valuable output of the whole run — a signal to expand what's built, or the wedge that
   wasn't considered. Lead the report with them.

Output reads like: *"Here are the 7 hottest problems this population has. #1, #4 are a strong fit.
#2 is the hottest of all and is NOT something you currently do — look here."*

## Run modes

- **`/skill:artifact-mining`** — interactive: you'll be asked for the population/activity scope
  (defaults to the SMB info-handling scope above), then to gather or supply artifacts. The agent
  runs Phases 0–5 and returns the report.
- **`/skill:artifact-mining gather`** — run the Layer B RSS fetcher (zero-setup,
  no login) to produce an artifacts file for Phase 1.
- **`/skill:artifact-mining calibrate`** — run ONLY Phase 0 (golden-set gate). Use to check the
  labeling calibration before a big run, or after editing the rubric / golden set.
- **`/skill:artifact-mining score <text-or-file>`** — score a single chunk against the rubric
  and emit one signal record. Good for spot-checking.

## Files

```
artifact-mining/
├── SKILL.md                     # you are here — the methodology
├── golden-set.jsonl             # G1..G9 (spec) + C1..C6 (calibration): few-shot anchor + regression fixture
├── setup_fetcher.sh             # one-time: builds .venv + installs praw (Layer B)
├── config/
│   ├── reddit.env.example       # credential template
│   └── trade-subs.txt           # where tradespeople talk (plumbing, electricians, HVAC, ...)
├── scripts/
│   ├── fetch_reddit_rss.py     # the "eyes" — Reddit via public RSS, ZERO SETUP (Layer B)
│   ├── fetch_reddit.py         # alt: official Reddit API (praw) for higher volume (needs app creds)
│   └── selfcheck.py             # Phase 0 diff: agent's blind labels vs golden (exit 0/1)
├── data/
│   └── sample-artifacts.jsonl   # synthetic pipeline-test bundle (flagged synthetic:true)
├── references/
│   ├── rubric.md                # the four markers, heat weighting, exclusions
│   ├── skill-fit.md             # ⛔ SEALED — builder's solution; only read in Phase 5
│   └── access-plan.md           # layer B: per-source access method / legality
└── templates/
    ├── artifact.schema.json     # raw artifact (fetcher output / Phase 1 input)
    ├── signal.schema.json       # per-text-unit signal record (section 4)
    └── report.schema.json       # final ranked report (sections 5–6)
```

## Operating guardrails (spec section 7)

- **Access & legality is a design constraint.** Plan per-source access; note the method in the
  report. Don't assume everything can be hoovered up.
- **Dedup before clustering** or corroboration gets inflated.
- **Source diversity** is a quality metric — a cluster confirmed across venues beats one
  concentrated in a single venue.
- **Provenance:** every signal keeps link + date. No paraphrased-away quotes; the verbatim is the
  evidence.
