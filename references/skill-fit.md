# FENCED: Skill-fit pass (runs LAST, READ-ONLY)

> ⛔ **Do not read this file until Phase 5, after the ranked cluster list is LOCKED.**
>
> This is the ONLY place the builder's solution enters the pipeline. The entire scoring,
> clustering, and ranking up to this point ran blind to the solution, by design: a
> solution-primed agent can only ever hand back a reflection of the starting assumption, and
> the highest-value outcome is finding the hot problem that wasn't on the list.
>
> The skill-fit pass may only **TAG** clusters. It must NOT re-order, filter, or re-weight them.

## The builder's skills (the solution vocabulary)

The clusters are tagged against these two capabilities:

1. **AI "second brain" / knowledge-capture-and-retrieval** — systems that capture, organize,
   and surface information a person or team already has but can't reliably find or re-use.
2. **Voice-driven read/write** — interacting with that captured knowledge (or the business's
   systems) by speaking and hearing, hands-free / eyes-free, on the fly.

## Tags

For each cluster, assign exactly one:

- **strong-fit** — the underlying job maps directly onto one of the two capabilities above.
- **partial-fit** — adjacent; one capability addresses part of the pain but not the whole job.
- **no-fit** — neither capability meaningfully addresses this job.

Add one line of why, in plain language.

## The most valuable output of the whole run

**Surface, explicitly, every high-heat cluster that is `no-fit`.** Do not bury them.

> "Here are the N hottest problems this population has. #1 and #4 are a strong fit for what
> you can build. #2 is the hottest of all and is NOT something you currently do — look here."

A high-heat non-fit is either a signal to **expand what you build**, or **the wedge you hadn't
considered.** The whole point of running blind is to let these surface. Flag them at the top of
the report, not in a footnote.
