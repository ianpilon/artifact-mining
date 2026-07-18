#!/usr/bin/env python3
"""
Golden-set calibration gate for the artifact-mining skill.

This implements the regression test from spec section 3: "re-run them periodically
and check the agent still labels them the way I did."

Workflow (driven by SKILL.md):
  1. The agent grades golden-set.jsonl BLIND, i.e. it reads ONLY the verbatim text
     of each G1..G9 and assigns {label, heat, markers} WITHOUT seeing the locked
     answers. It writes that to a JSON array -> labels file.
  2. This script diffs the agent's blind verdicts against Ian's locked labels.
  3. Any drift = the methodology / rubric / few-shot anchors need fixing before a
     real mining run can be trusted.

Pass/fail rule per example:
  - label must match exactly                                     -> else HARD FAIL
  - a golden marker that is `true` must be detected as `true`     -> else HARD FAIL
    (missing a hard signal the human flagged present is real drift)
  - golden `false` produced as `true`                            -> WARN (over-firing)
  - golden `implied` is lenient (matches anything)               -> ok
  - heat within one band                                         -> ok, else WARN

Exit code: 0 if NO hard fails (calibration holds); 1 otherwise.

Usage:
  ./selfcheck.py --labels labels.json
  ./selfcheck.py --golden ../golden-set.jsonl --labels /path/to/labels.json
  cat labels.json | ./selfcheck.py --stdin
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_GOLDEN = HERE.parent / "golden-set.jsonl"

HEAT_BAND = {
    "none": 0, "": 0, None: 0,
    "low": 1,
    "moderate": 2, "medium": 2,
    "high": 3,
    "very-high": 4, "very high": 4, "veryhigh": 4,
}

MARKERS = ("workaround", "frequency", "consequence", "wallet")


def band(heat) -> int:
    return HEAT_BAND.get(str(heat).strip().lower(), 0)


def load_golden(path: Path) -> dict:
    golden = {}
    with path.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            golden[obj["id"]] = obj
    return golden


def load_labels(path: Path | None, stdin: bool) -> dict:
    raw = sys.stdin.read() if stdin else path.read_text()
    items = _parse_json_or_jsonl(raw)
    return {ex["id"]: ex for ex in items}


def _parse_json_or_jsonl(raw: str) -> list:
    """Accept either one JSON value (array / {id:...} / {examples:[...]}) or newline-delimited JSON objects."""
    raw = raw.strip()
    try:
        data = json.loads(raw)
        if isinstance(data, dict) and "examples" in data:
            data = data["examples"]
        if isinstance(data, dict):
            return list(data.values())
        return data
    except json.JSONDecodeError:
        pass
    # fall back to JSONL (one object per line)
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def check(golden: dict, labels: dict) -> tuple[list, int]:
    rows = []
    hard_fails = 0
    all_ids = sorted(set(golden) | set(labels))
    for gid in all_ids:
        if gid not in golden:
            rows.append((gid, "WARN", "extra id produced by agent, not in golden set"))
            continue
        if gid not in labels:
            rows.append((gid, "FAIL", "MISSING from agent labels"))
            hard_fails += 1
            continue

        g, p = golden[gid], labels[gid]
        problems = []
        warns = []

        # 1. label (hard gate)
        if str(g["label"]).upper() != str(p.get("label", "")).upper():
            problems.append(f"label golden={g['label']} produced={p.get('label')}")

        # 2. markers
        gm, pm = g.get("markers", {}), p.get("markers", {})
        for m in MARKERS:
            gv, pv = gm.get(m, False), pm.get(m, False)
            # normalize to bool where possible
            gvb = True if gv is True else (False if gv is False else "implied")
            pvb = True if pv is True else (False if pv is False else "implied")
            if gvb == "implied":
                continue
            if gvb is True and pvb is not True:
                problems.append(f"marker {m} golden=true produced={pv} (missed a hard signal)")
            elif gvb is False and pvb is True:
                warns.append(f"marker {m} golden=false produced=true (over-firing)")

        # 3. heat band (advisory)
        diff = abs(band(g.get("heat")) - band(p.get("heat")))
        if diff > 1:
            warns.append(f"heat golden={g.get('heat')} produced={p.get('heat')} (>1 band)")

        if problems:
            status = "FAIL"
            hard_fails += 1
        elif warns:
            status = "WARN"
        else:
            status = "PASS"
        detail = "; ".join(problems + warns) if (problems or warns) else "ok"
        rows.append((gid, status, detail))
    return rows, hard_fails


def main() -> int:
    ap = argparse.ArgumentParser(description="Golden-set calibration gate.")
    ap.add_argument("--golden", default=str(DEFAULT_GOLDEN), help="path to golden-set.jsonl")
    ap.add_argument("--labels", help="path to agent's blind labels JSON")
    ap.add_argument("--stdin", action="store_true", help="read labels JSON from stdin")
    args = ap.parse_args()

    if not args.stdin and not args.labels:
        ap.error("--labels or --stdin is required")

    golden = load_golden(Path(args.golden))
    labels = load_labels(Path(args.labels) if args.labels else None, args.stdin)
    rows, hard_fails = check(golden, labels)

    width = max(len(r[0]) for r in rows)
    print(f"{'ID':<{width}}  STATUS   DETAIL")
    print("-" * (width + 60))
    for gid, status, detail in rows:
        print(f"{gid:<{width}}  {status:<8} {detail}")
    print("-" * (width + 60))

    n_pass = sum(1 for _, s, _ in rows if s == "PASS")
    n_warn = sum(1 for _, s, _ in rows if s == "WARN")
    n_fail = sum(1 for _, s, _ in rows if s == "FAIL")
    print(f"PASS={n_pass}  WARN={n_warn}  FAIL={n_fail}")

    if hard_fails:
        print("\nCALIBRATION FAILED. The agent drifted from Ian's labels.")
        print("Do NOT trust a mining run until the rubric / few-shot anchors are fixed and this passes.")
        return 1
    if n_warn:
        print("\nCalibration HOLDS (labels reproduced), with advisory warnings. Review before proceeding.")
    else:
        print("\nCalibration HOLDS. All verdicts reproduced. Safe to mine.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
