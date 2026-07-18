# Source access plan (flag, don't hand-wave)

> Spec section 7: access & legality is a design constraint, not an afterthought. Plan around
> what's actually accessible per source rather than assume everything can be hoovered up.
>
> This is the **layer-B** concern: how raw artifacts get *into* the pipeline. The skill's brain
> (layer A) is source-agnostic — it operates on whatever text it's handed. Fill in the real
> access method per source before a live run, and record it in the report's `meta.sources`.

Record, per source: **venue · access method · friction/cost · ToS notes · dedup approach.**

## Candidate sources for the SMB / information-handling population

| Source | Access method | Notes |
|---|---|---|
| **Reddit** (r/plumbing, r/electricians, r/HVAC, r/Construction, r/Carpentry, r/sweatystartup, ...) | ✅ **IMPLEMENTED (zero-setup)** — public Atom/RSS feeds via `scripts/fetch_reddit_rss.py`. **No login, no app, no credentials.** An official-API variant (`fetch_reddit.py` + praw) is bundled for higher volume if you register an app. | RSS is the legitimately-open path (Reddit locked the `.json`/API behind OAuth — HTTP 403 without it). Anonymous RSS is rate-limited, so run politely: few subs, small `--limit`, built-in backoff. |
| **App stores** (iOS App Store, Google Play) | RSS / official connectors / public review feeds. Reviews of note-taking, CRM, scheduling, field-service apps. | Strong for workaround-in-the-wild (G1/G2 pattern). Watch for one-star rage (G5) — filter on diagnostic content. |
| **YouTube comments + video transcripts** | YouTube Data API (comments); transcript fetch for walkthroughs. | "What I do is…" walkthrough videos are G2 gold. Transcripts reveal the duct-tape in the creator's own words. |
| **G2 / Capterra / TrustRadius (B2B review sites)** | Often **hostile to scraping**; ToS matter. Prefer official data partnerships or manual collection of a bounded sample. | High-quality structured pain, but access is the constraint. Flag clearly if a sample is hand-collected. |
| **Niche forums / trade communities** (e.g. HVAC, salon, auto shop boards) | Public web; respectful, bounded fetch respecting robots.txt & ToS. | Where Ian's verticals live. Often the richest "chaos with handoffs" language (G9). |
| **Amazon reviews** (relevant tools/books) | Product API or bounded public fetch. | Useful but watch for praise/rage noise. |

## Operating constraints to enforce at ingest

1. **Dedup BEFORE scoring.** Cross-source near-duplicates and reposts inflate `corroboration`.
   Fingerprint on normalized verbatim; cluster near-dups and count as one independent voice.
2. **Source diversity is a quality metric, not just coverage.** A cluster confirmed across
   reviews AND forums AND comments ranks higher than one concentrated in a single venue.
3. **Provenance is non-negotiable.** Every signal keeps its link and date. No paraphrased-away
   quotes — the verbatim IS the evidence.
4. **Note the access method per source in the report.** If a source was sampled by hand because
   scraping was off-limits, say so. Flag, don't hand-wave.
5. **Stay in scope.** Population = SMB owners/operators (~<50 employees) and the people who work
   for them. Activity surface = how they capture / find / hand off / act on information. Exclude
   named-product bug/pricing complaints with no workflow pain behind them.

> ⚠️ This file is a plan, not authorization. Confirm current ToS and rate limits per source
> before any live collection. When access is uncertain, collect a small bounded sample by hand
> rather than scrape at scale.
