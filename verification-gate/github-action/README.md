# TORX Verification Gate — GitHub Action

Deterministic PASS/FAIL regression gate for evaluation metrics. Integer
micro-unit deltas, protocol + judged-count denominator guards, required
hash matches, SHA-256 hash receipts. No LLM judge: same inputs always
produce the same verdict and receipt.

> Status: published Dec 23, 2026 in this repo (not listed on the
> GitHub Marketplace). Free local gate: it runs entirely in your CI,
> no hosted service, no LLM judge. A hosted $0.99 attested-receipt
> tier is planned but **not live** — there is no payment link and
> nothing to buy here. It assumes the torx-lab layout (`gate_cli.py`
> loads the gate from `../../plugin/server.py`); if extracted
> standalone, vendor `plugin/server.py` next to `gate_cli.py` or pass
> `server-path`.

## Usage

File inputs (full run objects with `metrics`, `hashes`, `judged_count`,
`protocol` — see `examples/`):

```yaml
- name: TORX verification gate
  uses: igor-holt/torx-lab/verification-gate/github-action@main
  with:
    baseline: eval/baseline.json
    candidate: eval/candidate.json
    tolerance: "0.001"
    require-hash-match: "protocol_descriptor,qrels"
    output: torx-gate-receipt.json
```

Or inline metrics only (no denominator/protocol guards can fire without
`judged_count`/`protocol` — prefer files for real evaluations):

```yaml
- name: TORX verification gate
  uses: igor-holt/torx-lab/verification-gate/github-action@main
  with:
    baseline-metrics: '{"ndcg10_scifact": 0.8520}'
    candidate-metrics: '{"ndcg10_scifact": 0.8287}'
    tolerance: "0.001"
```

The step exits `1` on FAIL (failing the job), `0` on PASS, `2` on
usage/input error, prints the receipt JSON, and exposes a `verdict`
output (`PASS`/`FAIL`).

Inputs: `baseline`, `candidate`, `baseline-metrics`,
`candidate-metrics`, `tolerance` (default `0`), `lower-is-better`
(comma-separated), `require-hash-match` (comma-separated), `output`,
`server-path`.

## What it checks

- **Regression**: candidate metric worse than baseline by more than
  `tolerance` (higher-is-better unless listed in `lower-is-better`),
  compared in integer micro-units (0.8520 → 0.8287 is delta −23,300).
- **Denominator guard**: candidate `judged_count` must not shrink below
  the baseline's (and must be present/non-zero when the baseline has
  one), so a score cannot improve by quietly judging fewer queries.
- **Protocol guard**: differing `protocol` strings FAIL — unlike
  denominators/protocols are not silently compared. (Denominator
  *growth*, e.g. averaging in unjudged-as-zero queries, is caught by
  this + hash pinning, not by the shrink guard; see
  `../demo/receipt-fiqa.md`.)
- **Hash pinning**: names in `require-hash-match` must be present and
  identical in both runs (pin real protocol/qrels/model file hashes).
- **Receipts**: SHA-256 over canonical JSON of baseline, candidate and
  verdict, so a verdict can be re-derived and checked later.

## What it does not do

It does not run your evaluation, recompute metrics, or judge statistical
significance. It gates numbers you supply, under a tolerance you choose.
A PASS means "no regression past tolerance under the same
protocol/denominator/hashes" — nothing more.

## Local CLI (same code path as the Action)

```sh
# FAIL example (SciFact 0.8520 -> 0.8287, tolerance 0.001): exit 1
python3 gate_cli.py --baseline examples/baseline.json \
                    --candidate examples/candidate.json --tolerance 0.001

# PASS example (identical inline metrics): exit 0
python3 gate_cli.py --baseline-metrics '{"ndcg10_scifact": 0.8520}' \
                    --candidate-metrics '{"ndcg10_scifact": 0.8520}' \
                    --tolerance 0.001
```

See `LOCAL-TEST.txt` for an actual local run of both, and `../demo/`
for full receipts on the SciFact and FiQA scenarios.
