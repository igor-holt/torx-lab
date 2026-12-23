# RTPTPA v2.2 design — annealed block-Gibbs scored by true energy

Igor, Dec 22, 2026 11:09 PM ET: skip codon_opt execution, go straight to
design. Design + prototype spec only. extropic-ai/codon_opt @ 57053b85
inspected read-only (Apache-2.0 patterns; `qodon/` GPL-3.0 never used);
no external code executed. Inputs: `CODON-OPT-EVAL.md`,
`rtptpa-v21-fixed/` v2.1, REGISTRY/BACKLOG.

**Status note [MEASURED]:** a parallel spike already prototyped the
naive version (`rtptpa-v21-fixed/v22/rtptpa_v22_annealed.py`, pre-reg
`experiments/2026-12-22-codon-patterns-rtptpa-v22-prune.md`): per-node
9-level gains, exact-conditional Gibbs, 4 color blocks, adaptive-λ,
8 chains × 60 sweeps, 5 seeds → **−2.140 ± 0.123**, vs evolved
**−1.623 ± 0.295** [MEASURED, Kaggle v2.1]. Controls G1 −6.577 /
random −6.357 / shuffled −6.376. So the falsifier is **not met by the
spike**; the binding constraint is the gain family
`G_ij = 0.2+1.8·σ(a_i+a_j)` (rank-1-ish, 48 dof) vs v2.1's free CPPN
matrix. A free-matrix annealer spike (v23) did far worse (~−5.9).
This design is the fix: richer categorical parameterization + proper
schedules, same falsifier.

## 1. Architecture

Replace v2.1's CPPN evolution on a surrogate + post-hoc thrml snap
(48 single-spin blocks, fixed β=1.92, thrml never influences
selection) with annealing as the optimizer, scored by the true
objective inside the scan (codon_opt pattern 2).

**Honest structural constraint [DERIVED]:** v2.1's true fitness is a
global function of the whole gain matrix (10-layer diffusion →
held-out recon + variance floor). It does **not** decompose into
unary+pairwise factors, so thrml's factor-Gibbs cannot score the true
energy — using thrml directly means re-introducing a pairwise
surrogate energy, i.e. the v2.1 defect in new clothes. Therefore:

- **Track A (primary): exact-conditional Gibbs in own JAX.**
  Each variable's conditional is computed exactly by scoring all K
  levels with the true objective (vmap over levels × variables),
  sampled at inverse temperature β, variables updated in color
  blocks. Within-block parallel update is pseudo-Gibbs (dense
  coupling — coloring buys parallelism, not independence; disclosed,
  same as spike). Chains vmapped; β log-spaced in `lax.scan`;
  best true-fitness state tracked per chain.
- **Track B (secondary, hardware-facing): thrml Potts/DWC.**
  Only if a pairwise-decomposable energy is wanted for TSU-shaped
  deployment: categorical nodes (`CategoricalNode`,
  `CategoricalEBMFactor`, 2-color chain) or DWC Ising
  (`SpinNode`, `SpinEBMFactor`, 4-color (parity, spin-parity),
  P-ramping). Energy there is an explicitly-labeled surrogate;
  Track B results never substitute for Track A fitness. API surface
  verified read-only from codon_opt source + v2.1's working
  `IsingEBM/IsingSamplingProgram/sample_states` usage [MEASURED].

**Parameterization (the v2.2 change that matters).** Per node i:
level `a_i` ∈ 9 levels in [−2,2] **plus** embedding `u_i` ∈
{−1,−0.5,0,0.5,1}^4 (each coordinate a categorical variable):
`G_ij = 0.2 + 1.8·σ(a_i + a_j + u_i·u_j/2)`, `G_ii=0`. 240 categorical
variables, gain range identical to v2.1 [0.2, 2.0]. This family can
express cluster-selective coupling (the field is 3 clusters) that
rank-1 cannot, without v23's free-matrix blowup (1,128 edge vars,
annealing lost). Fallback family if embedding underperforms:
cluster-pair + distance-band offsets (48 + 6 + 4 vars).

**Adaptive Lagrangian (codon_opt pattern 3).** Sampling objective
`−recon − λ·max(0, 0.5 − var_ratio)`, λ per chain, updated
`λ ← clip(λ + η·(violation − 0.01), 0, 20)`, η=4. Reporting always
uses original true fitness `−recon − 10·max(0,0.5−var_ratio)²`,
never the λ-objective. Spike note: λ saturated at cap 20 on all
seeds [MEASURED] — v2.2 raises cap to 60 and logs λ trajectory;
saturation = constraint fighting recon, report it, don't hide it.

**Schedules.** β log-spaced 5 → 200 over sweeps (spike values;
ablate 2→100, 10→400). Track B adds P-ramping: constraint penalty
log-spaced low→high on independent schedule (defect shortcuts early,
validity late). Chains ≥32 on GPU (spike: 8 CPU), sweeps set by
equal-wall-clock budget (§3).

## 2. Energy, state space, constraints, determinism

- **True energy (minimize):** `E = recon + 10·max(0, 0.5−var_ratio)²`
  where recon/var_ratio exactly as v2.1 `fitness()` (diffuse α=0.45,
  10 layers; 3-NN held-out prediction). Fitness = −E. Unchanged from
  v2.1 so comparison is like-for-like.
- **State space:** 240 categorical vars (48 a_i ×9 levels, 192 u
  coords ×5 levels). All states valid by construction in Track A —
  no invalid-state penalty needed. Track B DWC: invalid thermometer
  states penalized by ferromagnetic chain couplings P/4, P ramped.
- **Constraint handling:** variance floor via adaptive-λ (above);
  gain bounds via σ squash; symmetry/diag by construction.
- **Collapse guard (v2.1 audit lesson):** original spec fitness
  rewarded total collapse (C=1.0 optimum). Here collapse ⇒
  var_ratio→0 ⇒ penalty 10·0.25=2.5 and recon large; collapsed arm
  retained as explicit control and must remain worst. Any energy
  edit re-runs the collapse check before any anneal.
- **Determinism:** seeded JAX PRNG per chain (`jax.random.key(seed)`,
  split per chain/sweep — no host RNG in scan). Same seed + same
  device + pinned jax/thrml versions ⇒ reproducible trajectory;
  receipts = SHA-256 over (config JSON, seed, best-state bytes,
  fitness float64 hex). **Where bit-exactness breaks:** GPU
  nondeterminism in reductions/atomics and cross-device float
  differences (Kaggle T4 vs Colab T4 happened to match bitwise in
  v2.1 [MEASURED], not guaranteed); sampling is stochastic by
  design, so claims are distributional (mean±sd over seeds), never
  "the sampler deterministically finds X". No exact_embed-style
  0-ULP claim attaches to v2.2.

## 3. Pre-registered experiment

Frozen before run; file under `experiments/` per lab charter.

- **Falsifier:** annealed mean true fitness (5 seeds 11/23/37/53/71,
  field `make_field(1000+seed)`, best-of-chains per seed) fails to
  beat **−1.623** at equal wall-clock vs v2.1 evolution on same
  Kaggle/Colab T4. Spike already shows −2.140 for rank-1 family;
  v2.2 must beat −1.623 with the embedding family or the lane
  closes as refuted (registry entry).
- **Equal wall-clock:** measure v2.1 evolution wall time per seed on
  the same device in the same session; annealer gets identical
  budget (chains×sweeps scaled to fill it). Report both wall times.
- **Controls, same field/seeds:** G=1, random gains, shuffled gains,
  collapsed (all gains max / var_ratio→0 arm). Annealer must beat
  all controls on all seeds (v2.1 did).
- **Ablations:** (i) no adaptive-λ (fixed hand penalty in sampling
  objective), (ii) no annealing (fixed β=200 greedy conditional),
  (iii) surrogate-only (pairwise energy, Track B style, scored by
  true fitness only at report), (iv) rank-1 family (spike rerun as
  internal baseline), (v) embedding dim 2 vs 4 vs 8.
- **Stats:** mean±sd, per-seed table, sign-flip exact p vs evolved
  (n=5 floor p=0.0625, disclosed). No pooling across devices.
- **Compute:** ~1–3 GPU-h Kaggle/Colab total (main + ablations)
  [DERIVED from spike: ~90 s/seed CPU at 8×60; GPU chains×32].
  Mind Kaggle quantum GPU split (entry Jan 13, 2027).
- **Kill criteria:** main arm ≤ −1.623 → close lane, registry
  refutation, no schedule-tuning rescue beyond the frozen ablations;
  λ saturation at raised cap on ≥4/5 seeds → constraint formulation
  declared misspecified, stop and redesign energy before more runs;
  any control beats annealer on ≥2 seeds → bug hunt, results void.

## 4. Implementation plan

Modules (new dir `rtptpa-v21-fixed/v22/` extension or
`torx-lab/experiments/rtptpa-v22/`):
`field.py` (make_field, diffuse, true_fitness — copied semantics
from v2.1, hash-pinned), `family.py` (levels→G, embedding family +
rank-1 fallback), `anneal.py` (exact-conditional colored Gibbs,
adaptive-λ, β schedule, vmapped chains, best-state tracking),
`controls.py`, `run.py` (seeds, equal-wall-clock harness, receipts
JSON + SHA-256), `track_b_thrml.py` (optional Potts/DWC surrogate,
clearly labeled).
- **thrml API needed (Track B only, verified read-only):**
  `thrml.Block`, `SamplingSchedule`, `sample_states`,
  `BlockGibbsSpec`, `FactorSamplingProgram`, `CategoricalNode`,
  `CategoricalEBMFactor`, `SpinNode`, `SpinEBMFactor`; v2.1-proven
  `IsingEBM/IsingSamplingProgram/hinton_init`. Pin thrml version in
  kernel; record in receipt.
- **Tests:** conditional-distribution unit test vs brute force on
  tiny field; collapse-arm-worst test; λ update bounds; seed
  reproducibility (same seed twice, CPU, identical best state);
  family gain-range/diag/symmetry; control fitness matches v2.1
  numbers on seed 11 within float tolerance.
- **Migration:** reuse v22 spike code as base (already exact-
  conditional + adaptive-λ); changes are family.py embedding vars,
  λ cap/logging, chains/sweeps scaling, equal-wall-clock harness,
  receipts. Est. 0.5–1 day build + 1–3 GPU-h runs [DERIVED].
- **Risks:** thrml version drift (pin + receipt; Track A has no
  thrml dependency — deliberate); coloring bugs (pseudo-Gibbs bias
  grows with block size — ablate colors 4 vs 48 sequential);
  energy mis-specification rewarding collapse (guard + control
  above); β schedule sensitivity (frozen ablations only, no
  post-hoc tuning); embedding family still too restricted (dim
  ablation; if dim-8 fails, family hypothesis refuted, not
  annealer — say so in registry).

## 5. Non-claims

v2.2 does **not** claim: retrieval/nDCG improvement (synthetic field
only; ELF-6 refutations stand); TSU energy figures (codon_opt's
~6 µJ is [CLAIMED by authors], not ours, not measured); production
readiness or plugin integration (prune-selection reuse is a separate
backlog item with its own falsifier); determinism beyond seeded
reproducibility on pinned versions/device; superiority over exact
methods where they exist (chain DP lesson from codon_opt bench).

## Summary

- Annealing scored by true energy replaces surrogate evolution +
  snap; exact-conditional Gibbs in own JAX because true fitness
  doesn't factorize for thrml (Track B thrml Potts/DWC = labeled
  surrogate, hardware-facing only).
- Spike measured −2.140±0.123 (rank-1 family) vs evolved −1.623:
  falsifier unmet; v2.2's bet is the per-node embedding family
  (240 categorical vars) + raised/logged adaptive-λ.
- Falsifier frozen: beat −1.623 mean, 5 seeds, equal wall-clock,
  G1/random/shuffled/collapsed controls, 5 ablations, kill criteria
  incl. λ-saturation stop.
- Build est. 0.5–1 day + 1–3 GPU-h Kaggle/Colab.
- No retrieval, TSU-energy, or production claim.
