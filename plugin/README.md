# TORX Lab Plugin

Local MCP server packaging the TORX Lab tool surface for Muse (custom
skill) and OpenClaw (skill package). **Staging only** — nothing here is
published, posted, or submitted. Every external step (Muse connection
publish, OpenClaw submit, x402 metering) needs Igor's explicit per-item
go-ahead. Staged Dec 21, 2026.

Background: [`../README.md`](../README.md) (lab principles),
[`../PLUGIN-PLAN.md`](../PLUGIN-PLAN.md) (routes),
[`../USE-CASES-MARKET.md`](../USE-CASES-MARKET.md) (market ranking),
[`../REGISTRY.md`](../REGISTRY.md) (verified experiment history).

## Why this exists

Sell spend displacement, not science. ~85% of an agent session's cost is
context resend [CLAIMED, USE-CASES-MARKET.md §6]; verification/checking-work
is ~14% of plugin installs [DERIVED, §1]. The deterministic-embedding assets
(bit-identical probes, integer-exact engine, judged-only results package with
DOIs) map onto exactly that spend. The TORX gradient science itself maps
onto nothing agents pay for — orthogonality is refuted (see below) and is
not part of the product claim.

## Tools

Ranked by spend displaced × frequency (USE-CASES-MARKET.md §6):

| # | Tool | When | Displaces |
|---|------|------|-----------|
| 1 | `semantic_cache_prune` | Every turn / long session: deterministic semantic cache + context pruning — skip re-reads of unchanged chunks, prune stale tool results, retrieve only needed memory | Context-resend tokens, the #1 session cost |
| 2 | `verification_gate` | Per PR / agent-loop exit: deterministic pass/fail (determinism check + judged-only regression delta vs frozen threshold), stop rule for retry loops | LLM-judge calls, human re-verification, quadratic retry burn |
| 3 | `registry_query` | Before re-running any TORX/ELF/RTPTPA lane: read-only search of `REGISTRY.md` by verdict/date/lane with artifact paths/hashes | Frontier-token re-derivation of refuted work |

Planned, not in v1: judged-only retrieval eval harness (rank 4, x402
$1–5/run shape) and TORX rerank feature with shuffled ablation (rank 5,
research-only, free). Killed as products: gradient-orthogonality probe,
Biomed corpus gradient plot (zero caller frequency).

## Run

Stdio JSON-RPC MCP server, stdlib Python only — no dependencies, no
credential, no network:

```sh
python3 ~/workspace/torx-lab/plugin/server.py
```

Speak MCP-style JSON-RPC on stdin/stdout, one JSON object per line:
`initialize`, then `tools/list` (the returned schemas are the source of
truth for argument names — do not guess them from docs), then `tools/call`.
Smoke-test with a harmless read first, e.g. `registry_query` for
"orthogonality", which must return the refuted entries 1–2.

Front-ends, both calling this one implementation:

- **Muse:** custom skill at `~/workspace/custom-skills/torx-lab/SKILL.md`.
- **OpenClaw:** skill package in [`openclaw/`](openclaw/) (staged; see its
  README for the unverified-manifest note).

## Measured-claims discipline

- Label every number: [MEASURED] (read from a run artifact/tool result),
  [DERIVED] (arithmetic from measured inputs), [CLAIMED / UNVERIFIED]
  (vendor/other-agent assertion). Verify other agents' claims against
  source before recording them as fact.
- **Orthogonality is REFUTED** (Dec 20, 2026, REGISTRY.md entries 1–2):
  TORX and CUDA-Q gradients are positively aligned — mean cos² 0.15855
  CI90 [0.14193, 0.17535] vs random null 0.125 and orthogonality bar 0.0625
  [MEASURED]. Never market TORX gradients as an independent signal.
- **No retrieval claim without judged nDCG@10** under a stated protocol
  (judged count + contamination disclosure). Synthetic fitness, gradient
  geometry, and fidelity are not retrieval results. No TORX variant has a
  measured retrieval gain; ELF-6 and antiderivative scoring are refuted.
- Pre-register before running (`../experiments/TEMPLATE.md`); thresholds do
  not move after results. Controls (shuffled, random, identity/G=1,
  collapsed-centroid) always; not beating controls = null, reported as null.
- Receipts: quote tool-returned hashes (input/run/verdict) so any call can
  be replayed bit-identically. Same inputs → same outputs is the product.
- Colab runs go to GitHub with notebook + outputs + hashes (Igor, Dec 20,
  2026).

## Next gates — each is Igor's tap, none pre-authorized

1. **Muse connection publish** — promote the local custom skill to a
   published connection; hosted MCP + custom connector (secure credential
   flow per `/opt/muse/skills/custom-connector-setup/SKILL.md`) only if a
   hosted deployment is approved. No credential exists today; none invented.
2. **OpenClaw submit** — verify the live OpenClaw skill/plugin format from
   primary docs or a working skill in `igor-holt/openclaw-skills`, then push
   the `openclaw/` package there. Note: DEV OpenClaw Challenge Round 2
   closes Dec 23, 2026; the staged entry is "Only-Route Guard" — TORX Lab
   is not that entry unless Igor says so.
3. **x402 metering** — per-call pricing on the existing Cloudflare x402
   stack (shape from USE-CASES-MARKET.md: free basic check → ~$0.99
   attested report → $495 GEM audit upsell). Rail is real; niche revenue is
   unproven [CLAIMED figures in §5]. Funnel-to-audit is the primary
   monetization; x402 is the metered secondary.

## Tests + benchmark (this build)

```sh
python3 ~/workspace/torx-lab/plugin/test_plugin.py   # 24 tests, stdlib unittest
python3 ~/workspace/torx-lab/plugin/benchmark.py     # regenerates BENCHMARK.md
```

Measured [MEASURED, BENCHMARK.md]: synthetic 120-chunk labeled fixture
(13,369 est. tokens), prune vs naive truncation — relevance retained
0.800 vs 0.300 at 25% budget, 0.967 vs 0.633/0.533 at 50%; relevance per
1k tokens 0.2400 vs ~0.090 and 0.1449 vs 0.095/0.080. Synthetic/lexical
caveats in BENCHMARK.md; no incumbent-plugin comparison run yet.
Determinism contract: no `hash()` builtin, no floats in scoring, no
time/randomness in `server.py`; tests assert byte-identical outputs
across repeat calls and separate MCP server processes.
