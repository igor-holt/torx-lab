# TORX Lab

Research lab for TORX in Igor Apollovich Holt's work. Staged Dec 21, 2026
on Igor's voice direction ("we should also have a Torx lab"); published to
GitHub Dec 21, 2026 on his explicit go-ahead:
https://github.com/igor-holt/torx-lab

## What TORX is here

TORX is the thermodynamic gradient / orthogonality analysis line that runs
alongside the deterministic-embedding program and the CUDA-Q quantum-kernel
axis. Its recurring question: do thermodynamic (TORX) gradients and
quantum/classical embedding gradients carry independent, orthogonal signal —
and can that signal improve retrieval, reranking, or model selection?

Honest status as of Dec 21, 2026: the headline orthogonality hypothesis is
**refuted** (gradients are positively aligned, not orthogonal), several
derived scoring ideas are refuted, and no TORX variant has yet produced a
measured retrieval gain. The lab exists to keep that record exact and to run
the remaining ideas under protocol instead of by assertion. See
[REGISTRY.md](REGISTRY.md) for the verified history and
[BACKLOG.md](BACKLOG.md) for ranked next experiments.

## Principles

1. **Pre-register before running.** Every experiment states its hypothesis,
   protocol, and confirm/refute thresholds in advance (use
   [experiments/TEMPLATE.md](experiments/TEMPLATE.md)). Thresholds do not move
   after results are seen; a moved threshold is a new experiment.
2. **Controls always.** Shuffled, random, G=1 (no-tower / identity), and
   collapsed-centroid arms run alongside any TORX arm. A result that does not
   beat its controls is a null, reported as a null.
3. **Label every number.** [MEASURED] (read from a run artifact),
   [DERIVED] (arithmetic from measured inputs), [CLAIMED / UNVERIFIED]
   (another agent's or vendor's assertion). Verify other agents' claims
   against source before recording them as fact.
4. **No retrieval claim without nDCG evidence.** Synthetic-field fitness,
   gradient geometry, and fidelity numbers are not retrieval results.
   Retrieval claims require judged nDCG@10 under a stated protocol.
5. **Colab runs go to GitHub.** Per Igor's standing rule (Dec 20, 2026): every
   Colab run is posted to the relevant repo with notebook + outputs/results +
   hashes + protocol disclosure.
6. **Refutations are results.** A clean refutation closes a lane and is
   recorded with the same care as a confirmation. Revival requires fresh
   pre-registration and Igor's gate, not repetition.

## Verification gate (free GitHub Action)

Deterministic PASS/FAIL regression gate for evaluation metrics —
integer micro-unit deltas, protocol + judged-count denominator guards,
required hash matches, SHA-256 hash receipts, no LLM judge. Same
inputs always produce the same verdict and receipt. Published
Dec 23, 2026; not listed on the GitHub Marketplace.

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

The step exits `1` on FAIL, `0` on PASS. It gates numbers you supply
under a tolerance you choose; it does not run your evaluation,
recompute metrics, or judge statistical significance. Detail:
[verification-gate/github-action/README.md](verification-gate/github-action/README.md).
Worked receipts on two real, already-refuted scenarios (SciFact
0.8520 → 0.8287 FAIL; FiQA withdrawn denominator FAIL):
[verification-gate/demo/](verification-gate/demo/).

A hosted $0.99 attested-receipt tier is planned but **not live** —
there is no payment link and nothing to buy here yet. Demand is being
tested under a pre-registered 30-day falsifier (published Dec 23,
2026; day-30 check Jan 22, 2027): fewer than 25 installs/repos or
fewer than 5 qualified conversations kills the paid tier; the free
gate stays either way.

## Connections

- **Primary repo:** `igor-holt/deterministic-embedding-retrieval-proof` —
  judged-only results package, unified Colab CUDA-Q + TORX run at
  `colab/2026-12-20-cudaq-torx-unified/` (commit `40c5ae8a`).
- **MTEB placement:** `~/workspace/judged-rerun-2026-12-20/MTEB-TOP-PLACEMENT-ANALYSIS.md`
  (Dec 21, 2026). TORX/determinism earn no leaderboard visibility by
  themselves; the lab's job for MTEB is instrumentation support for the
  tiny-exact distill and dual-teacher paths, not a placement claim.
- **Plugin path:** [PLUGIN-PLAN.md](PLUGIN-PLAN.md) — use cases first, then
  a local tool surface, then Muse connection, then OpenClaw plugin. Each
  external step gated on Igor's go-ahead.

## Layout

- `REGISTRY.md` — verified experiment history (date, hypothesis, protocol,
  result, verdict, artifact).
- `BACKLOG.md` — ranked next experiments with falsifiers and compute
  estimates.
- `experiments/` — pre-registrations (`TEMPLATE.md` inside).
- `results/` — run outputs and verdict notes, hashed.
- `PLUGIN-PLAN.md` — plugin/connection plan.
- `plugin/` — MCP server (prune, verification gate, registry query) + tests.
- `verification-gate/` — free GitHub Action wrapper + demo receipts.
