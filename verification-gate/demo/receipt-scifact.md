# TORX verification gate receipt — scifact

SciFact pull-lift candidate vs judged-only baseline

**Verdict: FAIL**

## Inputs (as recorded; not re-measured by this demo)

| run | label | metric | judged_count (denominator) | protocol |
|---|---|---|---|---|
| baseline | scifact-baseline-judged-only | ndcg10_scifact = 0.8520 | 300 | judged-only |
| candidate | scifact-pull-lift-candidate | ndcg10_scifact = 0.8287 | 300 | judged-only |

Tolerance: 0.001 (demo choice, not a significance threshold). Required hash match: protocol_descriptor. Judged-count shrink guard: on.

## Gate result

- `ndcg10_scifact`: 0.8520 -> 0.8287, delta **-23,300 micro (-0.0233)**, tolerance 1,000 micro
- Failures:
  - `regression` (ndcg10_scifact): delta_micro -23300 exceeds tolerance_micro 1000

## Receipt hashes (SHA-256 over canonical JSON)

- baseline_sha256: `589ad6e5ed95730cd72ad37c66a96b8bb16cc4f291ef4c7d7b31b9b8a4482333`
- candidate_sha256: `e3193c50af5c61e687ed0ec36467484307466acec360473cdc84de2d24161466`
- verdict_sha256: `38a1dd71fd86eb3bdbaba3e7b61f098ab8e8d08cfe0c5556bbaa183835147a95`

## What this proves

- Given baseline 0.8520 and candidate 0.8287 under the same protocol and judged_count (300), with tolerance 0.001, the gate deterministically returns FAIL with delta -23,300 micro (-0.0233); regression is the sole failure, so the verdict is not an artifact of a protocol/denominator change.
- The receipt hashes bind the exact baseline, candidate and verdict inputs; re-running this script reproduces them byte-identically.

## What this does not prove

- That 0.8520 / 0.8287 are themselves correct measurements -- they are taken as recorded, not recomputed here.
- Statistical significance of the -0.0233 delta, or that pull-lift is refuted in general; only that this candidate regresses past the stated tolerance against this baseline.
- Anything about encoder quality beyond this one metric on this one judged set.

## Reproduce

```sh
python3 run_demo.py   # rewrites receipt-*.json/.md deterministically
```

Metric values, judged counts and protocols are the historical figures supplied in the task brief. This script does not re-run any embedding/retrieval evaluation and does not recompute them from qrels; it only runs the deterministic gate over those inputs.
