---
name: torx-lab
description: Deterministic semantic cache/context pruning, verification/regression gate, and refutation-registry query for agent sessions. Cuts context-resend tokens, LLM-judge verification, and re-derivation of refuted work. Local MCP server, stdlib Python, no credential.
---

# TORX Lab

> **Staging note (Dec 21, 2026):** packaged locally for Igor's
> `igor-holt/openclaw-skills` convention (skill directory carrying
> `SKILL.md`, verified by direct read Dec 9, 2026 — see
> `~/workspace/torx-lab/PLUGIN-PLAN.md` §3). The exact current OpenClaw
> plugin manifest/API beyond the `SKILL.md` frontmatter convention is
> **unverified** from primary docs; no manifest fields or APIs beyond
> `name`/`description` frontmatter are asserted here. Verify against the
> live OpenClaw docs or a working skill in `openclaw-skills` before
> submitting. Publish/submit needs Igor's explicit per-item go-ahead.

Sell spend displacement, not science: ~85% of an agent session's cost is
context resend [CLAIMED]; checking the agent's work is ~14% of plugin
installs [DERIVED]. Background and market ranking:
`~/workspace/torx-lab/USE-CASES-MARKET.md`; verified experiment history:
`~/workspace/torx-lab/REGISTRY.md`.

## Server

One implementation serves every front-end: the stdio JSON-RPC MCP server at
`~/workspace/torx-lab/plugin/server.py` (stdlib Python, no dependencies, no
credential, no network).

```sh
python3 ~/workspace/torx-lab/plugin/server.py
```

Speak MCP-style JSON-RPC on stdin/stdout, one JSON object per line:
`initialize`, then `tools/list`, then `tools/call`. Always call `tools/list`
first and use the returned input schemas verbatim — do not guess argument
names from this file. Smoke-test with a harmless read (`registry_query` for
"orthogonality" must return the refuted entries) before relying on results.
If the server is missing or fails to start, report that; never fabricate
tool output.

## When to use each tool

Ranked by spend displaced × frequency:

1. **`semantic_cache_prune`** — every turn / long session. Deterministic
   semantic cache and context pruning: skip re-reads of unchanged
   files/chunks, prune stale tool results by semantic relevance, retrieve
   only the memory a turn needs. Use before resending large context and
   when parallel agents would each reload the same repo context. Report
   kept-vs-pruned counts from the tool result only.
2. **`verification_gate`** — per PR / agent-loop exit / before declaring
   work done. Deterministic pass/fail (determinism/exactness check +
   judged-only regression delta vs a frozen threshold) replacing an
   LLM-judge call or human re-verification, and a stop rule that breaks
   quadratic retry loops. FAIL is a result: report it; never loosen the
   threshold to pass — a moved threshold is a new pre-registered experiment.
3. **`registry_query`** — before starting any TORX / deterministic-embedding
   / ELF / RTPTPA work, and whenever asked "what's refuted?" Read-only
   search of the experiment registry by verdict, date, or lane, with
   artifact paths/hashes. A REFUTED lane stays closed; revival needs fresh
   pre-registration plus Igor's gate.

Not in v1, do not promise: judged-only eval harness (planned) and TORX
rerank feature scoring (research-only, free, only with shuffled ablation).

## Determinism, receipts, honest limits

- Same inputs → bit-identical outputs. Quote tool-returned hashes
  (input/run/verdict) so any call can be replayed.
- Label every number [MEASURED] / [DERIVED] / [CLAIMED / UNVERIFIED].
  Controls (shuffled, random, identity, collapsed-centroid) where offered;
  not beating controls is a null, reported as a null.
- **Gradient orthogonality is REFUTED** (Dec 20, 2026): TORX and CUDA-Q
  gradients are positively aligned (mean cos² 0.15855 vs null 0.125,
  bar 0.0625 [MEASURED]). Never present TORX gradients as independent signal.
- **No retrieval claim without judged-only nDCG@10** under a stated
  protocol. No TORX variant has a measured retrieval gain. Cache/gate
  receipts are engineering numbers, not retrieval evidence.
