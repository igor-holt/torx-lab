# TORX verification gate receipt — fiqa

FiQA withdrawn all-queries computation vs corrected judged-only baseline

**Verdict: FAIL**

## Inputs (as recorded; not re-measured by this demo)

| run | label | metric | judged_count (denominator) | protocol |
|---|---|---|---|---|
| baseline | fiqa-corrected-judged-only | ndcg10_fiqa = 0.3174 | 648 | judged-only |
| candidate | fiqa-withdrawn-all-queries-unjudged-zeros | ndcg10_fiqa = 0.0575 | 6,648 | all-queries-including-unjudged-zeros |

Tolerance: 0.001 (demo choice, not a significance threshold). Required hash match: protocol_descriptor. Judged-count shrink guard: on.

## Gate result

- `ndcg10_fiqa`: 0.3174 -> 0.0575, delta **-259,900 micro (-0.2599)**, tolerance 1,000 micro
- Failures:
  - `hash_mismatch` (protocol_descriptor): hashes differ between runs
  - `protocol_mismatch`: protocols differ: 'judged-only' vs 'all-queries-including-unjudged-zeros'
  - `regression` (ndcg10_fiqa): delta_micro -259900 exceeds tolerance_micro 1000

## Receipt hashes (SHA-256 over canonical JSON)

- baseline_sha256: `c51652220017b02394a6da86616accdd1794384cfe844f0783f59b860a9cd346`
- candidate_sha256: `de26929405dcddf8ee0ace8039da8e503ad3038dc9fcb73ed4fe4559d4564532`
- verdict_sha256: `0d15c235f0146ba0f6024f1ea6a10bc5d0007e30f39a5a39e1f4090aced4dd54`

## Guard demonstration (reverse direction, same numbers)

Same two runs swapped (withdrawn = baseline, corrected = candidate). Metric delta is +259,900 micro, but the verdict is still FAIL: judged_shrunk (6648 -> 648), protocol_mismatch and hash_mismatch. Denominator/protocol changes must be re-baselined, not passed as candidate improvements.

- Reverse verdict: **FAIL**, delta 259,900 micro (+0.2599), failures: `hash_mismatch`, `judged_shrunk`, `protocol_mismatch`
- Reverse verdict_sha256: `4ab1bd8207b3be5308b1792b41dfcb5e5329251ea95cdc3ab343524c32446b01`

## What this proves

- Comparing the withdrawn 0.0575 (averaged over 6,648 queries including unjudged-as-zero) against the corrected judged-only 0.3174 (648 judged) FAILs on regression (delta -259,900 micro), protocol_mismatch and hash_mismatch: unlike denominators/protocols are flagged, not silently compared.
- In the reverse direction the judged_count shrink guard fires (6648 -> 648) even though the metric improves by +259,900 micro, so shrinking the denominator cannot launder a PASS.
- Receipt hashes bind the exact inputs and verdict; re-running reproduces them byte-identically.

## What this does not prove

- That the corrected 0.3174 is itself correct -- it is taken as recorded, not recomputed from qrels here.
- That the judged_shrunk guard alone catches the withdrawn computation: in the primary direction the denominator grew (648 -> 6,648), so that guard does not fire; protocol/hash/regression checks catch it. Pinning protocol/qrels hashes is what makes the unlike-denominator comparison visible.
- The descriptor hashes are SHA-256 of demo descriptor strings, not of real qrels/protocol files; production use should pin real file hashes via require_hash_match.

## Reproduce

```sh
python3 run_demo.py   # rewrites receipt-*.json/.md deterministically
```

Metric values, judged counts and protocols are the historical figures supplied in the task brief. This script does not re-run any embedding/retrieval evaluation and does not recompute them from qrels; it only runs the deterministic gate over those inputs.
