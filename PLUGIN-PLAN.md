# TORX Lab — Plugin Plan

Igor addendum Dec 21, 2026 1:41 PM ET: TORX Lab should become a plugin —
over to OpenClaw and on as a Muse connection as well, once we have use
cases. **Plan only.** Nothing created, connected, published, or posted;
every external step needs Igor's explicit per-item go-ahead.

## 1. Use cases first

Six concrete use cases; the tool surface is whatever these need, no more.

1. **Gradient-orthogonality probe** — given two gradient sources (e.g.
   parameter-shift vs TORX), compute cos² distribution, asymmetry, and
   permutation-null comparison; return verdict vs pre-registered thresholds.
   (Registry entries 1–2 are the reference implementation shape.)
2. **TORX rerank feature scoring** — score a query/document set with the
   TORX feature for a dev-frozen fusion stack; includes shuffled-feature
   ablation in the same call so the ELF-6 failure mode is always visible.
3. **Determinism/exactness check** — repeat-encode bit-identity, hash-repeat,
   integer-exact parity probe for a named model/arm; pass/fail + diffs.
4. **Experiment registry query** — search REGISTRY.md by verdict, date, or
   lane ("what's refuted?", "RTPTPA results?") returning entries with
   artifact paths/hashes. Read-only.
5. **Pre-registration + verdict logging** — create a frozen pre-registration
   from `experiments/TEMPLATE.md`; on completion append the verdict entry to
   REGISTRY.md with hashes. Write access scoped to `~/workspace/torx-lab/`.
6. **Biomed corpus gradient plot** — extract TORX gradients over the Biomed
   corpus and render the plot + summary stats (BACKLOG #1). Output is a
   file + numbers, labeled [MEASURED]; no retrieval claim attached.

## 2. Muse connection route (staged plan)

Mechanism per `/opt/muse/skills/custom-connector-setup/SKILL.md` (read
Dec 21, 2026):

- **Local-first shape (no credential):** TORX Lab is Igor's own local code,
  so the first Muse surface is a custom skill
  (`~/workspace/custom-skills/torx-lab/SKILL.md`, from the skill template)
  wrapping local helper scripts by full path — same pattern as the existing
  crosswalk skill. No API key exists to connect; none should be invented.
- **If/when hosted:** if the lab later runs as a hosted MCP server or API
  (e.g. on diamondnode/Cloudflare), it becomes a custom connector:
  `credentials.request_api_access` collects the key/OAuth through the secure
  flow (never chat, never files), hosts/scheme/placement fixed at setup,
  then `scaffold-connector-docs --provider torx-lab` creates
  `~/workspace/custom-connectors/custom.torx-lab/` with helper(s) using the
  surrogate-credential pattern; MCP access via the skill's MCP-backed CLI
  template (`list-tools` / `call-tool`). First real call is the credential
  proof; verify with a harmless read (registry query) before any write.
- **Not staged now:** no credentials created, no connector scaffolded, no
  skill written. This section is the route, not the act.

## 3. OpenClaw plugin route

What exists in Igor's record (verified Dec 9–19, 2026):

- `igor-holt/openclaw-skills` — skill directories carrying `SKILL.md`
  (10 dirs verified by direct read Dec 9, incl. `mcp-openclaw-bridge`,
  `thrml-poe-openclaw-integration`, `skills/openclaw-hermitian-thermo`);
  `igor-holt/rtptpa-openclaw-hermes` is the existing RTPTPA/OpenClaw repo.
- DEV OpenClaw Challenge Round 2 closes **Dec 23, 2026 11:59 PM PST**;
  staged entry is "Only-Route Guard" (Fallback Watch), nothing entered,
  Igor's choice pending. TORX Lab is **not** that entry unless Igor says so.

**Unverified:** the exact current OpenClaw plugin manifest/API beyond the
`SKILL.md` directory convention was not confirmed from primary docs in this
pass — do not invent APIs. Before building, read the live OpenClaw docs /
an existing working skill in `openclaw-skills` and mirror its format.
Likely shape [INFERRED]: a `torx-lab` skill directory (SKILL.md + helper
scripts) in `openclaw-skills`, reusing the same local tool surface as the
Muse skill so both front-ends call one implementation.

## 4. Sequencing (each external step gated)

1. **Use cases** — this file; Igor confirms/edits the six.
2. **Local tool surface** — helper scripts under `~/workspace/torx-lab/`
   implementing use cases 3–5 first (no GPU), then 1, 2, 6. Local only.
3. **Muse connection** — custom skill wrapping the helpers; hosted MCP +
   custom connector only if a hosted deployment is approved. Go-ahead gate
   before any credential setup.
4. **OpenClaw plugin** — verify format from primary docs, package the same
   surface as an OpenClaw skill, Igor go-ahead before any push/publish or
   challenge entry.
