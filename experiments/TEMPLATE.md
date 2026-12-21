# Pre-registration: <experiment name>

- **Date:** YYYY-MM-DD
- **Owner / runner:**
- **Status:** draft | frozen | running | complete (verdict in REGISTRY.md)

## Hypothesis

One falsifiable sentence. State the expected direction and magnitude.

## Protocol

- Model(s) + revision(s), dataset(s) + split, judged-only or full-set:
- Arms: TORX arm(s) + controls (shuffled / random / G=1 / collapsed):
- Seeds, batch, sequence length, prompts, precision:
- Metric(s): (retrieval claims require judged nDCG@10)

## Confirm / refute thresholds (frozen before running)

- Confirm if:
- Refute if:
- Null/inconclusive if:

## Compute estimate

GPU type, expected wall time, quota source (Kaggle primary/secondary, Colab,
local). Colab runs are posted to GitHub per standing rule.

## Artifacts

Output paths + sha256 hashes, notebook/kernel IDs, repo commit.

## Verdict

Filled after the run: result [MEASURED], controls comparison, verdict
(CONFIRMED / REFUTED / NULL), registry entry number. Thresholds above do not
move; a changed threshold is a new pre-registration.
