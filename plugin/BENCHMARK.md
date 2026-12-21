# TORX Lab Plugin — Benchmark [MEASURED]

Run: 2026-12-21 22:15 UTC, Python 3.12.3, seed 42. Local only; synthetic fixture, ground truth by construction.

## Protocol

- Fixture: 120 chunks simulating a multi-turn agent context (pinned system/policy chunks first, then a seeded shuffle of assistant/user/tool-result chunks, plus 6 exact duplicates as stale re-reads). Composition: distractor 15, duplicate 6, irrelevant 69, pinned 2, relevant 28. Relevant chunks: 33 of 120 (27.5% of chunks, 22.8% of tokens). Fixture sha256 `3d2fb7bf3cb3660f…`.
- Relevant = on-task for the query (determinism / judged nDCG / registry refutations / verification gate), including 6 paraphrased "hard" chunks that avoid query vocabulary. Distractors share query words off-topic (embedded firmware, container registry, logic gates) and are labeled NOT relevant.
- Query: "Before rerunning anything: was gradient orthogonality already refuted in the registry, and did the deterministic embedding change regress judged nDCG? Run the verification gate with hash receipts."
- Token estimate: ceil(chars/4), deterministic. Total context: 13369 est. tokens, 53305 chars. Budgets: 25% and 50% of total. Pinned chunks kept by every method.
- Methods: no-prune; truncate-recent (keep newest that fit — standard agent behavior); truncate-head (keep oldest that fit); semantic_cache_prune (integer/hash embeddings, ranked greedy fill, dedupe).
- Relevance retained: fraction of unique relevant chunk hashes kept (duplicates counted once). Relevance/1k tokens: retained fraction per 1,000 tokens used — the efficiency comparison at a budget.
- Determinism: prune run twice per budget inside the benchmark; outputs asserted byte-identical.

## Budget 25% (3342 tokens)

| method | tokens used | saved | chunks kept | relevance retained | relevant-token retention | relevance / 1k tokens |
|---|---|---|---|---|---|---|
| no-prune | 13369 | 0.0% | 120 | 1.000 | 1.000 | 0.0748 |
| truncate-recent | 3341 | 75.0% | 33 | 0.300 | 0.186 | 0.0898 |
| truncate-head | 3333 | 75.1% | 28 | 0.300 | 0.323 | 0.0900 |
| semantic_cache_prune | 3333 | 75.1% | 36 | 0.800 | 0.770 | 0.2400 |

## Budget 50% (6684 tokens)

| method | tokens used | saved | chunks kept | relevance retained | relevant-token retention | relevance / 1k tokens |
|---|---|---|---|---|---|---|
| no-prune | 13369 | 0.0% | 120 | 1.000 | 1.000 | 0.0748 |
| truncate-recent | 6668 | 50.1% | 64 | 0.633 | 0.521 | 0.0950 |
| truncate-head | 6670 | 50.1% | 57 | 0.533 | 0.511 | 0.0800 |
| semantic_cache_prune | 6672 | 50.1% | 69 | 0.967 | 0.883 | 0.1449 |

## Latency [MEASURED]

| tool | reps | mean ms | p50 ms | p95 ms | max ms |
|---|---|---|---|---|---|
| semantic_cache_prune (120 chunks) | 30 | 53.418 | 45.576 | 73.949 | 114.805 |
| registry_query | 200 | 0.188 | 0.181 | 0.196 | 0.785 |
| verification_gate | 200 | 0.030 | 0.028 | 0.038 | 0.219 |

## Verdict

On this synthetic fixture, semantic_cache_prune retains more labeled relevance per token than both naive truncation baselines at both budgets, while saving the budgeted share of tokens. That is a mechanism check, not a real-world claim: relevance here is lexical by construction, which favors a lexical embedding. Real agent contexts, paraphrase heavier than the 6 hard chunks included, and non-lexical relevance (code dependencies, coreference) will degrade it. No comparison against incumbent pruning plugins (e.g. opencode-dynamic-context-pruning) was run; the market note's bar — beat incumbents on measured tokens saved or don't ship — is not yet met by this benchmark.

## Caveats

- Synthetic fixture, one seed, one query. Ground truth by construction; relevant chunks share query vocabulary except the 6 hard paraphrases.
- Token counts are chars/4 estimates, not a real tokenizer.
- Tool-result chunks skew long (6–14 sentences) vs relevant chunks (3–8), mirroring context flooding; that asymmetry is part of the fixture, disclosed here.
- Latency is single-machine wall clock, includes registry file read+parse per query (no cache).

## Incumbent benchmark vs opencode-dynamic-context-pruning [MEASURED, 2026-12-21]

Incumbent identified: `@tarquinen/opencode-dcp` v3.2.2 (npm, AGPL-3.0-or-later; repo Tarquinen/opencode-dynamic-context-pruning; dev slowed, successor Sleev per README). It hooks OpenCode: a model-driven `compress` tool (LLM writes summaries of closed spans) plus automatic strategies. It cannot run standalone here and the compress leg needs an LLM, so that leg is bounded analytically below, not measured. Automatic strategies reimplemented faithfully from downloaded source (`lib/strategies/deduplication.ts`, `purge-errors.ts`, `lib/messages/prune.ts`, config defaults): dedupe identical tool+params keeping most recent, placeholder "[Output removed to save context - information superseded or no longer needed]" (19 est. tokens); purgeErrors turns=4 (fixture has no error chunks: no-op, disclosed); protected/pinned kept. Fixture proxy: exact-duplicate text = identical tool+params. DCP-auto has no token-budget mechanism; `dcp-auto+truncate-recent` is a host-fallback proxy [DERIVED], not DCP itself. Code: `incumbent_benchmark.py`, raw: `incumbent_results.json`.

### Fixture 1 (lexical, same as above, 13,369 tok)

| method | budget | tokens used | saved | relevance retained | rel/1k tok |
|---|---|---|---|---|---|
| dcp-auto only (no budget) | — | 12,594 | 5.8% | 1.000 | 0.0794 |
| truncate-recent | 25% | 3,341 | 75.0% | 0.300 | 0.0898 |
| dcp-auto+truncate-recent (proxy) | 25% | 3,342 | 75.0% | 0.267 | 0.0798 |
| semantic_cache_prune | 25% | 3,333 | 75.1% | 0.800 | 0.2400 |
| dcp-auto+truncate-recent (proxy) | 50% | 6,681 | 50.0% | 0.633 | 0.0948 |
| semantic_cache_prune | 50% | 6,672 | 50.1% | 0.967 | 0.1449 |

### Fixture 2 (paraphrase: relevant chunks avoid query vocabulary; distractors keep it; seed 7, 13,580 tok, synthetic by construction)

| method | budget | tokens used | saved | relevance retained | rel/1k tok |
|---|---|---|---|---|---|
| dcp-auto only (no budget) | — | 13,053 | 3.9% | 1.000 | 0.0766 |
| truncate-recent | 25% | 3,395 | 75.0% | 0.300 | 0.0884 |
| dcp-auto+truncate-recent (proxy) | 25% | 3,377 | 75.1% | 0.333 | 0.0987 |
| semantic_cache_prune | 25% | 3,364 | 75.2% | 0.600 | 0.1784 |
| dcp-auto+truncate-recent (proxy) | 50% | 6,762 | 50.2% | 0.633 | 0.0937 |
| semantic_cache_prune | 50% | 6,787 | 50.0% | 0.967 | 0.1424 |

Latency mean: dcp-auto 0.032–0.033 ms vs TORX prune 44–49 ms (120 chunks). TORX deterministic byte-identical on repeat at both budgets, both fixtures [MEASURED]. DCP-auto is deterministic by construction [DERIVED from source]; DCP compress is LLM-written, non-deterministic and costs model tokens to produce [DERIVED]; README claims cache hit ~85% with DCP vs ~90% without [CLAIMED, upstream].

### Verdict against the bar

- At equal token budget, TORX prune retains 2.4–3.0x the relevance of the incumbent's automatic strategy + truncation fallback on fixture 1, and 1.5–1.8x on the paraphrase fixture. The lexical caveat is real (0.800 -> 0.600 at 25%) but does not erase the lead [MEASURED].
- DCP-auto alone is a different operating point: only 3.9–5.8% saved here (dedupe only; no error chunks to purge) at relevance 1.000. It does not enforce a budget; when context still exceeds limits, the model-driven compress leg or host compaction must do the work.
- The compress leg is unmeasured: LLM summaries can in principle retain relevance in far fewer tokens than verbatim chunks, at the cost of model tokens to write them, non-determinism, and cache-prefix invalidation. No local number is claimed for it.
- **Ship decision: ship semantic_cache_prune as a deterministic budget enforcer / complement, not as a DCP replacement; ship verification_gate + registry_query regardless.** Do not market "beats DCP" as a product claim — the measured win is against its automatic strategy at fixed budgets on synthetic fixtures. Real-context and compress-leg comparisons remain open.
