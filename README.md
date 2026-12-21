# TORX Lab

Local research lab for TORX in Igor Apollovich Holt's work. Staged Dec 21, 2026
on Igor's voice direction ("we should also have a Torx lab"). Local only —
nothing here is published, posted, or submitted without Igor's explicit
per-item go-ahead.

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
- `PLUGIN-PLAN.md` — plugin/connection plan, staged only.
