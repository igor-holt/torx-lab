# TORX Lab — STATUS (updated Dec 23, 2026)

Published to GitHub Dec 21, 2026 on Igor's explicit go-ahead:
https://github.com/igor-holt/torx-lab (initial commit
88d32a7f21bee855acd2ad2e1d7f04a71a82edf6, 18 files). Dual-licensed
MIT OR Apache-2.0 since Dec 22, 2026 (commit 1fdafad, Copyright 2026
Kovach Enterprises LLC). Registry entries #7–#9 published Dec 23, 2026
(commit 22a2542d).

## Built
- `plugin/server.py` — stdlib-only MCP stdio JSON-RPC server (748 lines), 3 tools:
  1. `semantic_cache_prune` — integer/hash embeddings (SHA-256 feature hashing,
     integer IDF/dot/isqrt norms, micro-cosine scores; no floats in scoring),
     pinned kept, duplicates dropped, budget fill, receipt hash.
  2. `verification_gate` — deterministic PASS/FAIL, integer micro-unit deltas,
     hash/judged-count/protocol guards, SHA-256 receipts, no LLM judge.
  3. `registry_query` — REGISTRY.md lookup with verdict filter + hash receipt.
- `plugin/test_plugin.py` — 24/24 PASS (re-run verified Dec 21 ~5:16 PM ET),
  incl. byte-identical determinism across processes and seeded regression
  caught (nDCG 0.8520→0.8287 FAIL, delta −23300 micro).
- `plugin/benchmark.py` + `plugin/BENCHMARK.md` — measured below.
- Packaging staged: `~/workspace/custom-skills/torx-lab/SKILL.md` (Muse),
  `plugin/openclaw/{SKILL.md,README.md}` (OpenClaw, manifest unverified),
  `plugin/README.md`.

## Measured [MEASURED, synthetic fixture]
120-chunk labeled agent context, 13,369 est. tokens, seed 42.
- 25% budget: prune saves 75.1% tokens, relevance retained 0.800 vs
  truncation 0.300; relevance/1k tok 0.2400 vs ~0.090.
- 50% budget: saves 50.1%, relevance 0.967 vs 0.633/0.533; 0.1449 vs
  0.0950/0.0800 per 1k tok.
- Latency: prune 53.4 ms mean; registry_query 0.188 ms; gate 0.030 ms.
- Limits: relevance lexical by construction (favors lexical embedding —
  mechanism check, not real-world claim); chars/4 token estimates;
  one seed/query.

## Seat replies (checked Dec 21 5:13 PM ET, SEAT-REPLIES.md)
- ChatGPT #gxej3p: no reply yet; seat alive, latency not death.
- opencode #lxdt8l→#vkpwvq: replied. 7d spend [CLAIMED as MEASURED]:
  cache reads 34.59M tok (93.8%), input 2.08M, output 222k, 210 req, $0
  (free models). Their fit ranking: 1 replay/verdict logging (= our #2 gate),
  2 registry query, 3 orthogonality/rerank/Biomed no demand evidence.
- Ranking unchanged: 1 prune, 2 gate, 3 registry, 4 judged harness,
  5 rerank research-only. Cache dominance corroborates #1 sink; $0 seat
  weakens dollar case there (paid capture = external users).

## Next gates — each awaits Igor's per-item tap
1. ~~Incumbent benchmark~~ DONE Dec 21 (verdict below: ship as complement).
2. ~~Muse connection~~ PUBLISHED Dec 21, 2026 on Igor's 5:39 PM ET
   go-ahead: custom skill installed + discoverable via skill search
   (`~/workspace/custom-skills/torx-lab/{SKILL.md,skill.yaml}`, proper
   trigger description), verified end-to-end (initialize, tools/list 3
   tools, registry_query orthogonality REFUTED, prune fixture 5→2 kept,
   gate PASS −1000 micro / FAIL −23300 micro with hash receipts), repo
   copy live at muse/SKILL.md + muse/skill.yaml, commit
   a7c44a87426953ab06c0e515100482e73f7f0fd0. Local MCP, no credential/host;
   a hosted custom.torx-lab connector only if a hosted surface is approved.
3. OpenClaw submit (verify manifest from primary docs first; Round 2
   closes Dec 23, staged entry is Only-Route Guard, not TORX).
4. x402 metering on hosted surface.
5. Judged-only eval harness tool (rank 4) build.

## Incumbent benchmark (Dec 21, 2026, Igor-approved)
vs @tarquinen/opencode-dcp v3.2.2 automatic strategy reimplemented from
source (compress leg is LLM-driven, unmeasured, bounded analytically).
- Fixture 1, 25% budget: TORX relevance 0.800 vs dcp-auto+truncate 0.267;
  50%: 0.967 vs 0.633. Fixture 2 paraphrase, 25%: 0.600 vs 0.333;
  50%: 0.967 vs 0.633. [MEASURED, synthetic]
- DCP-auto alone: 3.9–5.8% saved, relevance 1.000, no budget mechanism.
- Verdict: ship prune as deterministic budget enforcer/complement, not
  DCP replacement; ship gate+registry regardless. No "beats DCP" product
  claim. Detail: plugin/BENCHMARK.md incumbent section,
  plugin/incumbent_benchmark.py, plugin/incumbent_results.json.

## RTPTPA v2.2 falsifier run (Dec 23, 2026) — FAIL / REFUTED
Private Kaggle `invariantx/rtptpa-v22-annealed`, JAX 0.11.1 2×T4,
32 chains × 80 sweeps, 5 seeds. Main dim4 −1.643±0.117 vs frozen bar
−1.623; evolved re-measured −1.623±0.295 (exact v2.1 replication).
λ saturated cap 60 on 32/32 chains all seeds (kill criterion);
annealer wall 253s/seed vs evolved 151s (equal-wall-clock not met,
failure despite 1.68× budget). Ablations dim2 −1.676 / dim8 −1.788 /
rank1 −2.129 / no-adaptive −1.964 / no-annealing −1.980; controls
beaten 5/5. Registry #7; artifacts `~/workspace/rtptpa-v22/`,
results sha256 c92b6fcb…. Synthetic only, no retrieval claim.

## Cross-chat reconciliation (Dec 23, 2026)
Annealed prune selection was tested Dec 22 in a parallel chat and
REFUTED (REGISTRY #8): @25% lexical 0.600 vs greedy 0.800, paraphrase
0.333 vs 0.600; greedy remains ship path. Free-matrix annealer v2.3
REFUTED Dec 22 (REGISTRY #9, −6.017±0.146). Reconciled
REGISTRY/BACKLOG/STATUS plus CODON-OPT-EVAL.md and
RTPTPA-V22-DESIGN.md published Dec 23, 2026 on Igor's go-ahead
(commit 22a2542d); public registry matches local.
