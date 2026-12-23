# TORX Lab — Experiment Registry

Verified history only. Each entry: date, hypothesis, protocol, result,
verdict, artifact path/hash. Numbers are [MEASURED] unless labeled otherwise.
Sources: workspace artifacts and Igor's memory record (Dec 20–21, 2026
reports); hashes re-verified locally where noted.

## 1. Gradient orthogonality — REFUTED (Dec 20, 2026)

- **Hypothesis:** CUDA-Q (parameter-shift) gradients and TORX thermodynamic
  gradients are orthogonally symmetric (shared θ, permutation nulls,
  pre-registered confirm/refute thresholds).
- **Protocol:** Kaggle confirmatory run; sine/cosine φ decomposition as the
  pre-registered fallback analysis.
- **Result:** gradients are **positively aligned**, not orthogonal
  (Crosswalk #b7jdna). Sine/cosine φ unstable. CUDA-Q fidelity max diff
  0.0054 (Kaggle) / 0.0039 (Colab unified run, entry 2).
- **Verdict:** REFUTED. Orthogonality lane closed; revival needs fresh
  pre-registration + Igor's gate.
- **Artifacts:** `~/workspace/colab-cudaq-torx-2026-12-20/CONSOLIDATED-RESULTS-2026-12-20.md`;
  memory `~/memory/topics/kaggle-determinism.md`.

## 2. Unified Colab CUDA-Q + TORX run — REFUTED, reproduced (Dec 20, 2026)

- **Hypothesis:** same orthogonality claim, run end-to-end in one Colab
  notebook as originally planned (Igor's Dec 20 voice go-ahead).
- **Protocol:** Google Colab Tesla T4, 17-cell notebook, all 11 code cells,
  no errors; EmbeddingGemma-2 SciFact judged-only; CUDA-Q 0.17.0 Bell +
  fidelity; TORX gradient cells.
- **Result [MEASURED]:** SciFact judged-only nDCG@10 **0.8531** (300 judged);
  Bell 00:505 / 11:495, fidelity max_abs_diff 0.0039; TORX mean cos²
  **0.15855** CI90 [0.14193, 0.17535] (SciFact; NFCorpus 0.1550), asymmetry
  **1.026** (NFCorpus 1.443); random null 0.125, orthogonality bar 0.0625.
- **Verdict:** REFUTED — reproduces the Kaggle confirmatory (entry 1).
- **Artifacts:** `igor-holt/deterministic-embedding-retrieval-proof`
  commit `40c5ae8a0ed9c60de1b9f851083eeba0aaf8febc`,
  `colab/2026-12-20-cudaq-torx-unified/` (notebook sha256 `f371c7dd…`,
  summary sha256 `41cdaee7…`); local
  `~/workspace/colab-cudaq-torx-2026-12-20/colab_cudaq_torx_unified.ipynb`,
  `CONSOLIDATED-RESULTS-2026-12-20.md` line 14. Crosswalk #jtijm5.

## 3. Antiderivative-as-score + gamma phases — REFUTED (Dec 20, 2026)

- **Hypothesis:** antiderivative/gamma-phase scoring of retained embeddings
  beats null on SciFact/NFCorpus.
- **Protocol:** recalculation on retained embeddings, permutation nulls.
- **Result [MEASURED]:** SciFact integral 0.2437 / gamma 0.0014 vs null
  0.0011, p=.294; NFCorpus 0.0779 / 0.0048 vs null 0.0110, p=.941.
- **Verdict:** REFUTED. Crosswalk #etftur.
- **Artifact:** `CONSOLIDATED-RESULTS-2026-12-20.md` line 17.

## 4. ELF-6 tower/pull family — REFUTED, closed (Dec 20–21, 2026)

Standing refutations the lab must not relitigate without fresh
pre-registration + Igor's gate:

- **G0 tower = equal weights:** A1-original tower ratio 1.000 (collapse
  confirmed); corrected−equal-weight CIs include 0 on both corpora;
  K-rerank itself destroys ranking (Crosswalk #qj7igw, GitHub `5ebf9edf`).
- **A6 antiderivative pull:** literal NFCorpus +0.0006 (CI incl. 0); FiQA
  +0.0199, Holm p=0.102; ablations indistinguishable (Crosswalk #cytp2v,
  GitHub `404ff2a5`).
- **K-blend:** refuted.
- **SciFact generic sin(δ) pull-lift:** 0.8287 vs baseline 0.8508,
  Δ −0.0221 CI [−0.0395, −0.0058], permutation p=0.0095 — actively hurts
  (Crosswalk #g0nzj0, GitHub `7b1ad00e`). FiQA lift exploratory only.
- **Artifact:** `CONSOLIDATED-RESULTS-2026-12-20.md` lines 44–47;
  `~/workspace/colab-cudaq-torx-2026-12-20/ELF6-*.md` protocols.

## 5. RTPTPA v2.1 corrected build, local — PASS, synthetic only (Dec 21, 2026)

- **Hypothesis:** corrected RTPTPA operator (PQ attestation ML-DSA-65 +
  HyperNEAT + Extropic thrml alongside Power Tower) evolves non-degenerate
  weights beating controls. Original spec audit found blocking defects:
  crystalline fitness rewarded total collapse, ferromagnetic thrml snap gate
  self-fulfilling, evolution optimized a hand sigmoid surrogate, ephemeral
  PQ keys attested no identity.
- **Protocol:** corrected local build; Go ML-DSA-65 (circl v1.6.5) vet/test;
  5 seeds vs G=1 / random / shuffled / collapsed-centroid controls.
- **Result [MEASURED]:** evolved fitness **−2.27±0.34** vs G=1 −6.24,
  random −5.50, shuffled −5.00; collapsed centroid worst −6.69. ML-DSA-65
  roundtrip + tamper-fail PASS. Falcon-512 stubbed (liboqs absent);
  cross-verification not executed. Nothing spent/submitted on Extropic.
- **Verdict:** operator works as corrected — **synthetic field only, no
  retrieval/nDCG claim.**
- **Artifacts:** `~/workspace/rtptpa-v21-fixed/`; memory
  `~/memory/2026-12-21.md` (audit + build entries).

## 6. RTPTPA v2.1 Kaggle thrml run — PASS, synthetic only (Dec 21, 2026)

- **Hypothesis:** entry 5 replicates on Kaggle with real thrml.
- **Protocol:** kernel `invariantx/rtptpa-v21-jax-thrml`, JAX 0.11.1, 2×T4,
  thrml_used=true, ising_m_sq=0.6318, wall 1994.6s, 5 seeds.
- **Result [MEASURED]:** evolved **−1.623±0.295** vs G1 −6.577±0.198,
  random −6.389±0.193, shuffled −5.383±0.440 — beats controls 5/5 seeds,
  larger separation than local. No collapsed arm on Kaggle.
- **Verdict:** direction replicated — **synthetic only, no retrieval claim.**
- **Artifact:** `~/workspace/rtptpa-v21-fixed/kaggle-output/rtptpa_results.json`,
  sha256 `be759383e6ba720d57ed2a5a4884a71c698930041fca043f34a5ef558aff7c8c`
  (re-verified locally Dec 21, 2026).

---

Registry seeded Dec 21, 2026: **6 entries** (4 refuted/closed, 2 synthetic
passes). New entries append below with the same fields; verdicts cite the
pre-registration in `experiments/`.

## 7. RTPTPA v2.2 annealed Track A — REFUTED, synthetic only (Dec 23, 2026)

- **Hypothesis:** exact-conditional Gibbs annealing scored by true energy,
  per-node level + 4-dim categorical embedding family, adaptive-λ (cap 60),
  beats v2.1 evolved mean −1.623 (frozen falsifier, `RTPTPA-V22-DESIGN.md`).
- **Protocol:** private Kaggle kernel `invariantx/rtptpa-v22-annealed`
  (kernelId 154262802), JAX 0.11.1, 2×T4, 32 chains × 80 sweeps, seeds
  11/23/37/53/71, v2.1 evolution re-measured same session.
- **Result [MEASURED]:** main dim4 **−1.643±0.117** vs bar −1.623 and
  evolved re-measured **−1.623±0.295** (exact replication of v2.1 mean).
  Per-seed main: −1.636/−1.488/−1.772/−1.778/−1.544 (wins 3/5 vs evolved).
  Ablations: dim2 −1.676, dim8 −1.788, rank1 −2.129 (spike −2.140
  replicated), no-adaptive −1.964, no-annealing −1.980. Controls beaten
  5/5 (G1/collapsed −6.577 — identical by diffuse normalization scale
  invariance — random −6.357, shuffled −5.592).
- **Kill criteria triggered:** λ saturated at cap 60 on 32/32 chains, all
  5 seeds → variance-floor constraint formulation misspecified. Equal
  wall-clock also not met: annealer 253s/seed vs evolved 151s/seed
  (1.68× budget) and still failed — refutation is stronger, not weaker.
- **Verdict:** falsifier **FAIL**; lane closed per design, no
  schedule-tuning rescue. Adaptive-λ and annealing each help (~+0.33)
  but the embedding family + annealer does not beat CPPN evolution.
  Synthetic only, no retrieval claim.
- **Artifacts:** `~/workspace/rtptpa-v22/` (code sha256 394f1e56…,
  results sha256 c92b6fcb1f5147fa789456c60f40935126934347e21310a13eabe52bbbdbea1b).

## 8. Annealed prune selection — REFUTED, greedy stays ship path (Dec 22, 2026)

- **Hypothesis:** offline Potts + adaptive-λ annealed chunk selection
  beats greedy `semantic_cache_prune` relevance retained at equal budget
  (pre-registration `experiments/2026-12-22-codon-patterns-rtptpa-v22-prune.md`).
- **Result [MEASURED]:** @25% budget lexical **0.600 vs greedy 0.800**,
  paraphrase **0.333 vs 0.600**; @50% lexical 0.967 vs 0.967,
  paraphrase 0.900 vs 0.967. Annealed ~1.3–2.0s vs greedy ~0.1s,
  seeded repeat identical. Raw: `plugin/annealed_prune_results.json`.
- **Verdict:** falsifier **FAIL**; do not re-run as an open sub-item.
  Greedy deterministic prune remains the ship path; annealer stays
  offline-only and out of `server.py`. Synthetic fixtures only.

## 9. RTPTPA free-matrix annealer (v2.3) — REFUTED, synthetic only (Dec 22, 2026)

- **Hypothesis:** removing the per-node gain-family restriction (1,128
  independent edge variables) lets annealing beat evolved −1.623
  (pre-registration `experiments/2026-12-22-rtptpa-free-matrix-annealer.md`,
  sha256 b00e1528… before any run).
- **Result [MEASURED, local CPU, 5 seeds]:** annealed **−6.017±0.146**
  vs frozen refute band ≤−1.918; 0/5 seed wins vs evolved; λ saturated
  at clamp on every chain. Raw: `~/workspace/rtptpa-v21-fixed/v23/rtptpa_v23_results.json`.
- **Verdict:** falsifier **FAIL** decisively; evaluation-count parity is
  not search-move parity [DERIVED, post-hoc]. No variant retry without
  fresh pre-registration + Igor go-ahead. Synthetic only, no retrieval claim.
