# TORX Lab — Backlog

Ranked next experiments. Each needs a pre-registration in `experiments/`
(hypothesis, protocol, controls, confirm/refute thresholds) before any run.
Compute estimates are [DERIVED] from Dec 20–21 run costs; falsifier is the
result that closes the lane.

## 0. codon_opt patterns → RTPTPA v2.2 / prune selection (Dec 22, 2026)

From `CODON-OPT-EVAL.md` (extropic-ai/codon_opt @ 57053b85, read-only
inspection; execution blocked on Igor go-ahead after execution-risk
gate). Port: colored block-Gibbs annealing scored by true energy
(replacing RTPTPA surrogate-then-snap), adaptive-Lagrangian global
constraint term, DWC + P-ramping. Then offline annealed chunk
selection for `semantic_cache_prune`.

- **Falsifier:** annealed sampler fails to beat RTPTPA evolved fitness
  −1.623±0.295 at equal wall-clock (5 seeds, controls retained), or
  annealed prune selection fails to beat greedy relevance retained
  (0.800 @25% lexical / 0.600 paraphrase) at equal budget.
- **Compute:** CPU-minutes quickstart first (needs Igor go-ahead to
  execute external code); spike ~1–3 GPU-h Kaggle/Colab.
- **Gate:** Igor go-ahead before running codon_opt itself; Apache-2.0
  parts only, never `qodon/` (GPL-3.0).
- **Status Dec 22, 2026:** Igor skipped codon_opt execution, directed
  design. Spike (rank-1 family) measured −2.140±0.123 vs evolved
  −1.623 — falsifier unmet. Design written:
  `RTPTPA-V22-DESIGN.md` (embedding family, exact-conditional Gibbs,
  frozen falsifier/ablations/kill criteria). Next: build + pre-reg
  file, then equal-wall-clock Kaggle/Colab run (1–3 GPU-h).

## 1. TORX gradients on the Biomed model corpus (Igor's idea, Dec 21 — not run)

Plot TORX gradients on the Biomed model's existing corpus and test whether
gradient structure identifies an enhancement direction.

- **Falsifier:** gradient structure indistinguishable from shuffled/random
  controls, or any enhancement arm fails to beat baseline judged nDCG@10 on
  a held-out split.
- **Compute:** ~1–3 GPU-h (Kaggle T4 / Colab) for gradient extraction +
  plots; enhancement arm extra.
- **Gate:** pre-registration first; no retrieval claim from plots alone.

## 2. TORX as a rerank/fusion feature, dev-frozen protocol

One TORX-derived feature added to a frozen fusion/rerank stack (cf. FiQA
fusion system score 0.3384, NFCorpus ensemble 0.386 — system scores, not
model scores). Feature weight chosen on dev only, frozen before test.

- **Falsifier:** test ΔnDCG@10 CI includes 0, or shuffled-feature ablation
  matches the real feature (the ELF-6 failure mode — see REGISTRY entry 4).
- **Compute:** ~2–6 GPU-h including ablations.
- **Gate:** fresh pre-registration (ELF-6 revival rule) + Igor's go-ahead.

## 3. Determinism/exactness instrumentation

Reusable checks: bit-identical repeat encoding, hash-repeat determinism,
integer-exact parity (exact_embed-style 0-ULP witness checks) packaged as a
single probe any model/arm can run.

- **Falsifier:** probe disagrees with known ground truth on a seeded
  nondeterministic arm, or overhead makes it unusable in eval loops.
- **Compute:** CPU-minutes per check; ~1 GPU-h validation sweep.
- **Note:** earns no MTEB visibility by itself (see MTEB analysis); value is
  audit/commercial, and it is plugin use case #3.

## 4. MTEB tiny-exact distill support

Instrumentation + eval harness for the ≤22M integer-exact distill path
(MTEB-TOP-PLACEMENT-ANALYSIS.md path 1: 62–65 eng [DERIVED], 10–25 GPU-h):
full 41-task coverage runner, zero-shot disclosure tracking, exactness
verification of the distilled artifact.

- **Falsifier:** distilled model cannot hold exactness parity at target
  score, or full-suite coverage cost exceeds estimate by >2×.
- **Compute:** harness ~2–4 GPU-h to validate; distill itself 10–25 GPU-h
  (owned by the MTEB lane, not this lab).
- **Gate:** Igor's go-ahead before any model publish/submission.

- **Status Dec 23, 2026: RTPTPA v2.2 REFUTED (REGISTRY #7).** Main dim4
  −1.643 vs frozen bar −1.623, λ saturated 32/32 chains all seeds,
  annealer had 1.68× evolved wall-clock and still failed. Lane closed,
  no schedule-tuning rescue. Prune-selection annealer was already
  tested Dec 22 in a parallel chat and REFUTED (REGISTRY #8):
  @25% lexical 0.600 vs greedy 0.800, paraphrase 0.333 vs 0.600 —
  not an open sub-item; greedy stays the ship path. Free-matrix
  annealer (v2.3) also REFUTED Dec 22 (REGISTRY #9, −6.017±0.146).
