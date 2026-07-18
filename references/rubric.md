# The Rubric — what counts as a "dig signal"

A piece of text is a **signal** if it reveals a real, recurring problem the author has,
whether or not they frame it as a problem. The strongest signals come from people who
*aren't* complaining — they're just describing the convoluted thing they do.

Score each candidate on four pain markers. Presence of each is **0/1**; note the evidence
from the verbatim.

## The four markers

| Marker | What it looks like | Why it matters |
|---|---|---|
| **Workaround** | A manual/convoluted process, a spreadsheet hack, a "what I do is…", a duct-taped chain of tools | The workaround exists because the pain was worth the effort. **Core signal.** |
| **Frequency** | "every week," "constantly," "every time a customer…," daily/recurring cues | Distinguishes a recurring fire from a one-off annoyance |
| **Consequence** | Something bad happened or nearly did — lost the deal, missed the appt, angry customer, stayed late | Distinguishes urgent pain from mild friction |
| **Wallet / time** | They paid for something, hired someone, or sink real hours into the workaround | Hardest evidence the problem is real. A vitamin gets nodded at; a painkiller gets paid for |

## Heat score

Heat = weighted sum of markers, with **wallet and consequence weighted highest (~2×)** because
they're the hardest to fake and the closest proxy for willingness to pay.

Heat band guide (0–10):

- **0–2 (none/low):** trivial workaround alone, cold. Heat *without* a workaround is noise.
- **3–5 (moderate):** workaround + frequency, but no stake. A real annoyance, not a fire.
- **6–8 (high):** workaround + frequency + (consequence OR wallet). A strong candidate.
- **9–10 (very high):** workaround + frequency + consequence + wallet, or amplified by strong
  independent corroboration. The archetype.

Decision rules:

- **Workaround + frequency + (consequence OR wallet) ⇒ strong.** This is the archetype (see G1).
- **Workaround alone ⇒ weak.** (See G8.)
- **Emotional heat with no workaround ⇒ noise.** Annoyance, not a fire. (See G7, contrast G4.)
- **Workaround + frequency with only implied stakes can still be STRONG** when the workaround is
  elaborate/normalized (see G2). The label is a judgment the golden set calibrates; reproduce it.

## Hard exclusions — NOT signals

- **Pure feature requests with no pain behind them** ("would be nice if it had dark mode") — see G6.
- **One-star rage with no diagnostic content** ("this is garbage, avoid") — see G5.
- **Pricing complaints unattached to a workflow problem.**
- **Praise, even detailed praise.**

## Out of scope (from section 1)

Anything where the complaint is about a specific named product's bug/pricing with **no
underlying workflow pain** behind it. We mine the job, not the vendor.

## Precision over recall

Throwing away 9,900 of 10,000 comments is the job. 20 real fires beats 500 maybes. **When in
doubt, exclude.** A borderline mention should not survive to clustering; a lukewarm cluster of
200 mild gripes loses to 12 hot ones.
