# codon_opt evaluation — extropic-ai/codon_opt

Igor asked Dec 22, 2026 9:53 PM ET: "Could we utilize this?"
Cloned read-only to `external/codon_opt/` at commit
`57053b85994dd83102289c9a479c515d0935bfc1` [MEASURED, clone receipt].
License Apache-2.0 except `qodon/` GPL-3.0 [MEASURED, README/LICENSE].
Paper arXiv:2606.17327, revised Dec 2026 manuscript in `paper/plos/`.

## Run status: NOT RUN — execution-risk gate

The cloned content failed an execution-risk check on arrival. Per that
gate I did not install, import, test, or execute any of it; inspection
below is plain-text source reading only. Running the quickstart/tests
needs Igor's explicit go-ahead to execute this external code. No energy,
GC, or runtime numbers from our box exist yet — anything numeric below
is the authors', labeled [CLAIMED].

## What it is [MEASURED from source]

Codon optimization as categorical (Potts) sampling: each amino-acid
position picks one of ≤6 synonymous codons. Energy
`E = c_f·Σ rarity(c_p) + c_GC·(GCfrac − ρ_T)² + c_R·Σ repeat(c_p,c_{p+1})`
(`problem.py: compute_energy`). Three solvers: native Potts block-Gibbs,
Ising via domain-wall encoding (DWC), genetic-algorithm baseline
(`qodon/`, GPL-3.0 — do not vendor). THRML provides block-Gibbs
primitives; JAX simulates the TSU.

## What they do better than our RTPTPA v2.1 thrml usage

Our Kaggle RTPTPA (`rtptpa-v21-fixed/kaggle/rtptpa_jax_thrml.py`)
evolves a CPPN on a hand-written diffusion/recon surrogate, then uses
thrml once, as a post-hoc "snap": dense all-pairs IsingEBM, 48
single-spin blocks (no coloring), fixed β=1.92, output is just m².
thrml never influences selection. Their patterns, all [MEASURED] in
source:

1. **Graph coloring → parallel block Gibbs.** Chain graph 2-colored
   (even/odd) for Potts (`potts/model.py: create_base_codon_model`);
   Ising graph 4-colored by (position parity, spin parity). We update
   one spin per block — the slowest legal schedule.
2. **Annealing as the optimizer.** Log-spaced β schedule inside
   `jax.lax.scan`, weights rescaled per step (`scale_model_by_beta`),
   chains vmapped. Sampling *is* the search, scored by the true energy
   (`create_metrics_fn`), not a surrogate.
3. **Adaptive Lagrangian for the global term.** The quadratic GC term
   would be all-to-all; instead a per-chain linear coefficient λ is
   updated from GC error and clamped to the true gradient
   (`problem.py: adapt_gc_coeff`). This is the transferable trick for
   any global budget constraint.
4. **Domain-wall encoding.** K-state categorical → K−1 spins,
   thermometer pattern, chain constraints (K−2 edges) instead of
   one-hot clique (K(K−1)/2), P-independent mixing at the wall,
   GC-sorted state ordering so single flips move GC by ≤1, and
   **P-ramping**: constraint penalty annealed on its own schedule,
   low early (defect shortcuts), high late (validity).
5. **Exact-optimum baseline.** `bench/cpu/` contains an exact DP
   solution of the chain objective — they benchmark the sampler
   against ground truth, not just against a GA. (Honest corollary:
   for a pure chain objective, DP is exact and annealing is the
   hardware story, not an algorithmic win. [DERIVED])
6. **Energy methodology.** `bench/`: measured GPU energy counter +
   sampled power, idle-subtracted, per-chain at saturation, score
   checked against the paper table before timings count, RAPL on CPU,
   native-C CPU baseline so "GPU vs TSU" isn't rigged by a GPU-shaped
   implementation. TSU ~6 µJ/run vs GPU ~1 mJ–several J is
   [CLAIMED by authors] — TSU figure is an estimate including
   program/readout, not a measurement on silicon we can inspect.

## Utilization map

### (a) RTPTPA / TORX upgrade — highest value
Replace the surrogate-then-snap design with their loop: formulate the
selection/operator problem as Potts/Ising energy, anneal with colored
block Gibbs, score with the true objective inside the scan. Concrete
ports: 2-/4-coloring of our graph (ours is dense all-pairs — needs
sparsification or DWC-style restructuring first, that is the real
work), β-annealing schedule, per-chain adaptive λ for any global
constraint (budget, variance floor — our var_ratio penalty is exactly
a GC-style global term currently handled by a hand penalty).
Falsifier: annealed sampler fails to beat evolved-surrogate fitness
(−1.623±0.295 Kaggle [MEASURED]) at equal wall-clock on the same
synthetic field, 5 seeds, G1/random/shuffled controls retained.

### (b) TORX Lab plugin — categorical selection
`semantic_cache_prune` chunk selection is a budget-constrained
selection problem: unary relevance + pairwise redundancy + global
token budget. That maps to Potts with the adaptive-λ budget term
replacing our current greedy fill. [DERIVED] Expected gain is
relevance-at-budget, testable on the existing 120-chunk fixture
(0.800 @25% lexical / 0.600 paraphrase [MEASURED]) — falsifier:
annealed selection does not beat greedy relevance retained at equal
budget on both fixtures. Caveat: plugin is stdlib-only/deterministic
by design; a JAX/thrml sampler breaks byte-identical receipts unless
seeded and pinned — keep it an optional offline optimizer, not the
per-turn path (53 ms now; annealing will not beat that).
Verification-gate threshold search is a 1-D scan — Potts machinery
is overkill there. [DERIVED]

### (c) Benchmark / energy methodology — GEM audit
Adopt `bench/` protocol for any thermodynamic-energy claim we make:
measured counter not TDP×time, idle subtraction with fresh baseline,
per-unit at saturation, quality-score gate before energy counts,
native baseline for the incumbent hardware. This is directly
sellable rigor in a $495 GEM audit of someone else's efficiency
claims, and it disciplines our own Landauer/thermodynamic framing.
No code dependency needed — methodology only, Apache-2.0 if adapted
with attribution.

### (d) Biotech service angle — weak, honest caveat
Codon optimization as an x402 tool: the code is Apache-2.0 and the
problem is real, but demand evidence is zero in our records, buyers
(pharma/biotech) have validated in-house tools and regulatory
constraints, and a wrong-but-plausible sequence is a liability-shaped
output. [DERIVED] Rank below (a)–(c); revisit only with a named
buyer. If ever offered: Potts/Ising paths only, never `qodon/`
(GPL-3.0), cite Jelinčič & Walker + Fox et al.

### (e) Do NOT use
- Spike-protein specifics as a product or demo centerpiece — it's
  their benchmark sequence; no value to us, needless surface.
- TSU ~6 µJ as our number. [CLAIMED by authors], estimated, revised
  once already. Cite as theirs or measure our own.
- `qodon/` code in anything we ship (GPL-3.0; combining makes the
  combined program GPL per their README).
- Annealing where exact DP/greedy already wins — chain objectives
  and 1-D thresholds don't need a sampler.

## Ranked next steps

1. **Igor go-ahead → run it** (quickstart 100-AA Potts + tests, CPU
   JAX, ~15 min): receipts for energy/GC/runtime on our box.
   Falsifier for the whole lane: quickstart fails to converge near
   authors' quality or deps are unfixable on the box.
2. **RTPTPA v2.2 spike:** colored block-Gibbs annealing + adaptive-λ
   global term on the synthetic field vs current evolved fitness.
   Falsifier in (a).
3. **Prune-selection offline optimizer** on existing fixtures.
   Falsifier in (b).
4. **Energy-protocol checklist** into GEM audit materials from
   `bench/README.md` methodology.

## Verdict

Yes, utilize — as a pattern library, not a product. The transferable
assets are colored block-Gibbs annealing scored by the true energy,
the adaptive-Lagrangian global-constraint trick, DWC+P-ramping, and
the energy-benchmark protocol. All four attack known weaknesses in
RTPTPA v2.1 (surrogate fitness, uncolored single-spin blocks, hand
global penalty). Codon optimization itself is not a lane for us
without a buyer.
