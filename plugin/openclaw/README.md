# TORX Lab — OpenClaw Skill Package (staged)

Staged Dec 21, 2026. **Local only: not published, posted, or submitted.**
Publishing/submitting this package (push to `igor-holt/openclaw-skills`, any
OpenClaw directory listing, or a challenge entry) needs Igor's explicit
per-item go-ahead. A blanket "go" does not cover it.

## Contents

- `SKILL.md` — the skill definition: frontmatter (`name`, `description`)
  plus when-to-use guidance for the three tools (`semantic_cache_prune`,
  `verification_gate`, `registry_query`), determinism/receipts discipline,
  and honest limits (orthogonality refuted; no retrieval claim without
  judged nDCG@10).
- The implementation is **not** duplicated here. Both this package and the
  Muse custom skill (`~/workspace/custom-skills/torx-lab/SKILL.md`) call the
  one local MCP server: `~/workspace/torx-lab/plugin/server.py` (stdio
  JSON-RPC, stdlib Python, no credential, no network). See
  [`../README.md`](../README.md) for the tools table and run instructions.

## Format status — read before submitting

- **Verified:** Igor's `igor-holt/openclaw-skills` repo carries skill
  directories with `SKILL.md` (10 dirs verified by direct read Dec 9, 2026,
  incl. `mcp-openclaw-bridge`, `thrml-poe-openclaw-integration`,
  `skills/openclaw-hermitian-thermo`); `igor-holt/rtptpa-openclaw-hermes` is
  the existing RTPTPA/OpenClaw repo. Source: `~/workspace/torx-lab/PLUGIN-PLAN.md` §3.
- **Unverified:** the exact current OpenClaw plugin manifest/API beyond the
  `SKILL.md` frontmatter convention was not confirmed from primary docs in
  this pass. This package therefore asserts only `name`/`description`
  frontmatter and invents no manifest fields, hooks, or APIs. Before any
  submit: read the live OpenClaw docs and/or a currently working skill in
  `openclaw-skills`, mirror its exact format, and adjust this package.
- **Challenge note:** DEV OpenClaw Challenge Round 2 closes Dec 23, 2026
  11:59 PM PST; the staged entry is "Only-Route Guard" (Fallback Watch),
  nothing entered, Igor's choice pending. TORX Lab is not that entry unless
  Igor says so.

## Install / use (staged instructions, local)

1. Confirm the server runs and answers a harmless read:

   ```sh
   python3 ~/workspace/torx-lab/plugin/server.py
   # then over stdin/stdout, one JSON object per line:
   # initialize -> tools/list -> tools/call registry_query ("orthogonality")
   ```

   `tools/list` schemas are the source of truth for argument names.
2. Point the OpenClaw skill loader at this directory (`SKILL.md`) per
   whatever mechanism the verified format check above establishes — do not
   assume a loader path or config key until verified.
3. First real use: `registry_query` before any TORX/ELF/RTPTPA work;
   `semantic_cache_prune` before resending large context;
   `verification_gate` at PR / agent-loop exit. Quote returned hashes as
   receipts; label numbers [MEASURED]/[DERIVED]/[CLAIMED].

## Publish gate

Three separate external steps, each Igor's tap, none pre-authorized:
(1) Muse connection publish, (2) OpenClaw submit (this package),
(3) x402 metering. Details in [`../README.md`](../README.md) § Next gates.
