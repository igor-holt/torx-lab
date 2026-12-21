# TORX Lab

Skill wrapping the TORX Lab plugin MCP server at
`plugin/server.py` (repo-relative; on Igor's machine: `~/workspace/torx-lab/plugin/server.py`) (stdio JSON-RPC, stdlib Python, no
credential, no network). Published Dec 21, 2026 on Igor's go-ahead: Muse
connection installed locally, source at https://github.com/igor-holt/torx-lab
(repo copy of this skill under `muse/SKILL.md`). Background: `README.md`, `PLUGIN-PLAN.md`, `USE-CASES-MARKET.md`,
`REGISTRY.md` in this repo.

The pitch is spend displacement, not science: ~85% of an agent session's cost
is context resend [CLAIMED, USE-CASES-MARKET.md §6], and checking the agent's
work is ~14% of plugin installs [DERIVED, §1]. These tools cut tokens,
retries, and re-verification. They do not sell TORX gradient claims.

## Invoke the server

- Run it by full path over stdio: `python3 plugin/server.py` from the repo root (local variant: `python3 ~/workspace/torx-lab/plugin/server.py`)
  and speak MCP-style JSON-RPC (`initialize`, then `tools/list`, then
  `tools/call`) on stdin/stdout, one JSON object per line.
- Always call `tools/list` first and use the returned input schemas verbatim.
  Do not guess argument names from this skill; the server is the source of
  truth for its own interface.
- Prove the surface works with a harmless read first (`registry_query` for a
  known term, e.g. "orthogonality") before relying on any result.
- If `server.py` is missing or fails to start, report that plainly. Do not
  fabricate tool output, and do not reimplement the tools inline as a
  substitute without saying so.

## When to use each tool

Ranked by spend displaced × frequency (USE-CASES-MARKET.md §6):

1. **`semantic_cache_prune`** — every turn / long session. Deterministic
   semantic cache and context-pruning: skip re-reads of unchanged
   files/chunks, prune stale tool results by semantic relevance, retrieve
   only the memory a turn needs. Use before resending large context, after
   long tool-result histories, and when parallel agents would each reload
   the same repo context. Report tokens/chunks kept vs pruned from the tool
   result; never claim a savings number the tool did not return.
2. **`verification_gate`** — per PR, per agent-loop exit, before declaring
   work done. Deterministic pass/fail verdict (determinism/exactness check +
   judged-only regression delta vs a frozen threshold) in place of an
   LLM-judge call or human re-verification, and as a stop rule that breaks
   quadratic retry loops. A FAIL is a result: report it, do not rerun until
   it passes or loosen the threshold to make it pass — a moved threshold is
   a new, pre-registered experiment.
3. **`registry_query`** — before starting any TORX / deterministic-embedding
   / ELF / RTPTPA work, and whenever asked "what's refuted?" Read-only search
   of `REGISTRY.md` (repo root; local: `~/workspace/torx-lab/REGISTRY.md`) by verdict, date, or lane, returning
   entries with artifact paths/hashes. If the registry says a lane is
   REFUTED, do not re-run it: revival needs fresh pre-registration
   (`experiments/TEMPLATE.md`) plus Igor's gate.

Not in the v1 surface, do not promise them: judged-only eval harness
(rank 4, planned) and TORX rerank feature scoring (rank 5, research-only,
free, only ever with shuffled-feature ablation in the same call).

## Determinism and receipts

- Same inputs must produce bit-identical outputs; that reproducibility is the
  product. Quote the hashes/receipts the tools return (input hash, run hash,
  verdict) in your report so Igor or another agent can replay the call.
- Label every number: [MEASURED] read from a tool result or run artifact,
  [DERIVED] arithmetic from measured inputs, [CLAIMED / UNVERIFIED] another
  agent's or vendor's assertion. Verify other agents' claims against source
  before repeating them as fact.
- Controls are not optional where the tool offers them (shuffled, random,
  identity/G=1, collapsed-centroid arms). A result that does not beat its
  controls is a null; report it as a null.

## Honest limits — do not overclaim

- **Gradient orthogonality is REFUTED** (Dec 20, 2026, REGISTRY.md entries
  1–2): TORX and CUDA-Q gradients are positively aligned (mean cos² 0.15855
  vs random null 0.125, orthogonality bar 0.0625 [MEASURED]), not orthogonal.
  Never present TORX gradients as an independent signal source.
- **No retrieval claim without judged nDCG.** Synthetic-field fitness,
  gradient geometry, and fidelity numbers are not retrieval results. A
  retrieval claim requires judged-only nDCG@10 under a stated protocol, with
  judged count and contamination disclosure. No TORX variant has yet
  produced a measured retrieval gain; ELF-6 tower/pull and antiderivative
  scoring are refuted and closed.
- Cache/prune and gate outputs are engineering receipts (tokens pruned,
  pass/fail vs frozen threshold), not evidence that TORX science improves
  retrieval. Keep those two claims separate in every report.

## Gates

- Muse connection and GitHub repo published Dec 21, 2026 on Igor's
  go-ahead. Submitting to OpenClaw and enabling x402 metering remain
  separate external steps, each needing Igor's explicit per-item go-ahead.
  A blanket "go" covers neither.
- No credential exists for this local server; do not invent one. If a hosted
  deployment is ever approved, it becomes a custom connector via
  `/opt/muse/skills/custom-connector-setup/SKILL.md` (secure credential flow,
  never chat, never files).
