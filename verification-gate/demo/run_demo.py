#!/usr/bin/env python3
"""TORX verification-gate demo: two real, already-refuted scenarios.

Imports verification_gate by path from ../../plugin/server.py (no copy,
no reimplementation) and writes deterministic receipts next to this file:

  receipt-scifact.json / .md
  receipt-fiqa.json    / .md

Scenarios (numbers as recorded in the task brief / project history;
NOT re-measured by this script -- see "does_not_prove" in each receipt):

  1. SciFact: baseline nDCG@10 0.8520 (judged-only, 300 judged) vs
     pull-lift candidate 0.8287, same protocol/judged_count.
     Expected: FAIL on regression alone, delta -23,300 micro.

  2. FiQA: corrected judged-only baseline 0.3174 (648 judged) vs the
     withdrawn computation 0.0575 averaged over 6,648 queries including
     unjudged-as-zero. Expected: FAIL on regression + protocol_mismatch
     + hash_mismatch. Note the judged_count guard does NOT fire in this
     direction (648 -> 6,648 is denominator *growth*); a second,
     reverse-direction check in the same receipt shows the shrink guard
     firing when a denominator change would otherwise look like a
     +259,900 micro improvement. A denominator/protocol change must be
     re-baselined, never passed off as a candidate improvement.

Descriptor hashes: SHA-256 of the short descriptor strings below. They
stand in for the protocol/qrels file hashes a production run would pin
via require_hash_match; they are NOT hashes of real qrels/model files.

Deterministic: no timestamps, no randomness. Re-running produces
byte-identical receipts.

Run:  python3 run_demo.py
Exit: 0 if both scenarios FAIL as expected, 1 otherwise.
"""

import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER_PY = os.path.normpath(os.path.join(HERE, "..", "..", "plugin",
                                          "server.py"))


def load_gate():
    spec = importlib.util.spec_from_file_location("torx_server", SERVER_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.verification_gate


def descriptor_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


TOLERANCE = 0.001  # demo choice; not derived from variance/significance

PROVENANCE = (
    "Metric values, judged counts and protocols are the historical "
    "figures supplied in the task brief. This script does not re-run "
    "any embedding/retrieval evaluation and does not recompute them "
    "from qrels; it only runs the deterministic gate over those inputs."
)


def scifact_scenario(gate):
    protocol_hash = descriptor_hash("judged-only protocol descriptor (demo)")
    baseline = {
        "label": "scifact-baseline-judged-only",
        "metrics": {"ndcg10_scifact": 0.8520},
        "hashes": {"protocol_descriptor": protocol_hash},
        "judged_count": 300,
        "protocol": "judged-only",
    }
    candidate = {
        "label": "scifact-pull-lift-candidate",
        "metrics": {"ndcg10_scifact": 0.8287},
        "hashes": {"protocol_descriptor": protocol_hash},
        "judged_count": 300,
        "protocol": "judged-only",
    }
    options = {"tolerance": TOLERANCE,
               "require_hash_match": ["protocol_descriptor"],
               "require_judged_not_shrunk": True}
    result = gate({"baseline": baseline, "candidate": candidate, **options})
    return {
        "scenario": "scifact",
        "title": "SciFact pull-lift candidate vs judged-only baseline",
        "provenance_note": PROVENANCE,
        "inputs": {"baseline": baseline, "candidate": candidate,
                   "gate_options": options},
        "gate_result": result,
        "interpretation": {
            "proves": [
                "Given baseline 0.8520 and candidate 0.8287 under the "
                "same protocol and judged_count (300), with tolerance "
                "0.001, the gate deterministically returns FAIL with "
                "delta -23,300 micro (-0.0233); regression is the sole "
                "failure, so the verdict is not an artifact of a "
                "protocol/denominator change.",
                "The receipt hashes bind the exact baseline, candidate "
                "and verdict inputs; re-running this script reproduces "
                "them byte-identically.",
            ],
            "does_not_prove": [
                "That 0.8520 / 0.8287 are themselves correct "
                "measurements -- they are taken as recorded, not "
                "recomputed here.",
                "Statistical significance of the -0.0233 delta, or that "
                "pull-lift is refuted in general; only that this "
                "candidate regresses past the stated tolerance against "
                "this baseline.",
                "Anything about encoder quality beyond this one metric "
                "on this one judged set.",
            ],
        },
    }


def fiqa_scenario(gate):
    judged_hash = descriptor_hash(
        "judged-only protocol, denominator 648 judged (demo descriptor)")
    withdrawn_hash = descriptor_hash(
        "all-queries incl. unjudged-as-zero, denominator 6648 "
        "(demo descriptor)")
    baseline = {
        "label": "fiqa-corrected-judged-only",
        "metrics": {"ndcg10_fiqa": 0.3174},
        "hashes": {"protocol_descriptor": judged_hash},
        "judged_count": 648,
        "protocol": "judged-only",
    }
    candidate = {
        "label": "fiqa-withdrawn-all-queries-unjudged-zeros",
        "metrics": {"ndcg10_fiqa": 0.0575},
        # Denominator count as entered: 6,648 averaged queries including
        # unjudged. The unlike denominator is exactly what the
        # protocol/hash guards exist to flag.
        "hashes": {"protocol_descriptor": withdrawn_hash},
        "judged_count": 6648,
        "protocol": "all-queries-including-unjudged-zeros",
    }
    options = {"tolerance": TOLERANCE,
               "require_hash_match": ["protocol_descriptor"],
               "require_judged_not_shrunk": True}
    result = gate({"baseline": baseline, "candidate": candidate, **options})

    # Reverse direction, same numbers: withdrawn as baseline, corrected
    # as candidate. The metric "improves" by +259,900 micro, yet the
    # gate still FAILs (judged_shrunk 6648 -> 648, protocol_mismatch,
    # hash_mismatch): a denominator/protocol change cannot silently
    # PASS as an improvement; it requires a new baseline.
    reverse = gate({"baseline": candidate, "candidate": baseline,
                    **options})
    return {
        "scenario": "fiqa",
        "title": "FiQA withdrawn all-queries computation vs corrected "
                 "judged-only baseline",
        "provenance_note": PROVENANCE,
        "inputs": {"baseline": baseline, "candidate": candidate,
                   "gate_options": options},
        "gate_result": result,
        "guard_demonstration_reverse_direction": {
            "description": (
                "Same two runs swapped (withdrawn = baseline, corrected "
                "= candidate). Metric delta is +259,900 micro, but the "
                "verdict is still FAIL: judged_shrunk (6648 -> 648), "
                "protocol_mismatch and hash_mismatch. Denominator/"
                "protocol changes must be re-baselined, not passed as "
                "candidate improvements."),
            "gate_result": reverse,
        },
        "interpretation": {
            "proves": [
                "Comparing the withdrawn 0.0575 (averaged over 6,648 "
                "queries including unjudged-as-zero) against the "
                "corrected judged-only 0.3174 (648 judged) FAILs on "
                "regression (delta -259,900 micro), protocol_mismatch "
                "and hash_mismatch: unlike denominators/protocols are "
                "flagged, not silently compared.",
                "In the reverse direction the judged_count shrink "
                "guard fires (6648 -> 648) even though the metric "
                "improves by +259,900 micro, so shrinking the "
                "denominator cannot launder a PASS.",
                "Receipt hashes bind the exact inputs and verdict; "
                "re-running reproduces them byte-identically.",
            ],
            "does_not_prove": [
                "That the corrected 0.3174 is itself correct -- it is "
                "taken as recorded, not recomputed from qrels here.",
                "That the judged_shrunk guard alone catches the "
                "withdrawn computation: in the primary direction the "
                "denominator grew (648 -> 6,648), so that guard does "
                "not fire; protocol/hash/regression checks catch it. "
                "Pinning protocol/qrels hashes is what makes the "
                "unlike-denominator comparison visible.",
                "The descriptor hashes are SHA-256 of demo descriptor "
                "strings, not of real qrels/protocol files; production "
                "use should pin real file hashes via require_hash_match.",
            ],
        },
    }


def fmt_micro(micro):
    return "%s micro (%+.4f)" % (format(micro, ","), micro / 1_000_000)


def render_md(receipt):
    result = receipt["gate_result"]
    inputs = receipt["inputs"]
    lines = [
        "# TORX verification gate receipt — %s" % receipt["scenario"],
        "",
        receipt["title"],
        "",
        "**Verdict: %s**" % result["verdict"],
        "",
        "## Inputs (as recorded; not re-measured by this demo)",
        "",
        "| run | label | metric | judged_count (denominator) | protocol |",
        "|---|---|---|---|---|",
    ]
    for role in ("baseline", "candidate"):
        run = inputs[role]
        metric = ", ".join("%s = %.4f" % (k, v)
                           for k, v in sorted(run["metrics"].items()))
        lines.append("| %s | %s | %s | %s | %s |" % (
            role, run["label"], metric,
            format(run["judged_count"], ","), run["protocol"]))
    lines += [
        "",
        "Tolerance: %s (demo choice, not a significance threshold). "
        "Required hash match: %s. Judged-count shrink guard: on."
        % (inputs["gate_options"]["tolerance"],
           ", ".join(inputs["gate_options"]["require_hash_match"])),
        "",
        "## Gate result",
        "",
    ]
    for name, delta in sorted(result["deltas"].items()):
        lines.append(
            "- `%s`: %s -> %s, delta **%s**, tolerance %s micro"
            % (name,
               format(delta["baseline_micro"] / 1_000_000, ".4f"),
               format(delta["candidate_micro"] / 1_000_000, ".4f"),
               fmt_micro(delta["delta_micro"]),
               format(delta["tolerance_micro"], ",")))
    if result["failures"]:
        lines.append("- Failures:")
        for failure in result["failures"]:
            lines.append("  - `%s`%s: %s" % (
                failure["check"],
                " (%s)" % failure["metric"] if failure["metric"] else "",
                failure["detail"]))
    else:
        lines.append("- Failures: none")
    lines += [
        "",
        "## Receipt hashes (SHA-256 over canonical JSON)",
        "",
        "- baseline_sha256: `%s`" % result["receipts"]["baseline_sha256"],
        "- candidate_sha256: `%s`" % result["receipts"]["candidate_sha256"],
        "- verdict_sha256: `%s`" % result["receipts"]["verdict_sha256"],
        "",
    ]
    guard = receipt.get("guard_demonstration_reverse_direction")
    if guard:
        rev = guard["gate_result"]
        rev_delta = next(iter(rev["deltas"].values()))
        lines += [
            "## Guard demonstration (reverse direction, same numbers)",
            "",
            guard["description"],
            "",
            "- Reverse verdict: **%s**, delta %s, failures: %s"
            % (rev["verdict"], fmt_micro(rev_delta["delta_micro"]),
               ", ".join("`%s`" % f["check"] for f in rev["failures"])),
            "- Reverse verdict_sha256: `%s`"
            % rev["receipts"]["verdict_sha256"],
            "",
        ]
    lines += ["## What this proves", ""]
    lines += ["- " + item for item in receipt["interpretation"]["proves"]]
    lines += ["", "## What this does not prove", ""]
    lines += ["- " + item
              for item in receipt["interpretation"]["does_not_prove"]]
    lines += [
        "",
        "## Reproduce",
        "",
        "```sh",
        "python3 run_demo.py   # rewrites receipt-*.json/.md deterministically",
        "```",
        "",
        receipt["provenance_note"],
        "",
    ]
    return "\n".join(lines)


def main():
    gate = load_gate()
    receipts = [scifact_scenario(gate), fiqa_scenario(gate)]
    ok = True
    for receipt in receipts:
        result = receipt["gate_result"]
        json_path = os.path.join(HERE, "receipt-%s.json"
                                 % receipt["scenario"])
        md_path = os.path.join(HERE, "receipt-%s.md" % receipt["scenario"])
        with open(json_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
        with open(md_path, "w", encoding="utf-8") as fh:
            fh.write(render_md(receipt))
        deltas = ", ".join("%s delta_micro=%d" % (k, v["delta_micro"])
                           for k, v in sorted(result["deltas"].items()))
        checks = ", ".join(f["check"] for f in result["failures"]) or "none"
        print("%s: verdict=%s %s failures=[%s] verdict_sha256=%s"
              % (receipt["scenario"], result["verdict"], deltas, checks,
                 result["receipts"]["verdict_sha256"]))
        print("  wrote %s" % json_path)
        print("  wrote %s" % md_path)
        if result["verdict"] != "FAIL":
            ok = False
    guard = receipts[1]["guard_demonstration_reverse_direction"]
    rev = guard["gate_result"]
    print("fiqa-reverse-guard: verdict=%s failures=[%s] verdict_sha256=%s"
          % (rev["verdict"],
             ", ".join(f["check"] for f in rev["failures"]),
             rev["receipts"]["verdict_sha256"]))
    if rev["verdict"] != "FAIL":
        ok = False
    print("expected FAIL in both scenarios (+ reverse guard): %s"
          % ("yes" if ok else "NO"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
