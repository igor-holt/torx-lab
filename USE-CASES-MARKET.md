# TORX Lab — Use Cases vs Market (Dec 21, 2026)

Market research for the TORX Lab plugin (MCP surface → Muse connection +
OpenClaw via mcp-openclaw-bridge). Analysis only. Labels: [MEASURED] read
from a live/counting source, [DERIVED] arithmetic/inference from measured,
[CLAIMED] vendor/third-party assertion unverified here.

## 1. What agents actually use (Dec 2026)

**Usage is brutally concentrated.** Official MCP registry lists ~86k entries,
Glama auto-indexes ~74k repos, Smithery ~14–21k [MEASURED, Major Labs scan
2026-12-19, majorlabs.co/data]. Tracked monthly downloads ~94M across
14,194 packaged servers, but the top is a handful: @playwright/mcp 28–43M/mo,
chrome-devtools-mcp ~8–10M, Context7 ~3.7–4.7M, filesystem ~5.3M,
desktop-commander ~4.6M [MEASURED, npm/PyPI counters via Major Labs +
mcp-hunter Nov 2026]. Categories that win: **browser control, current docs,
filesystem/terminal, search (Exa/Brave), SaaS connectors (Gmail/Sheets/
Slack/GitHub)**. Smithery hosted usage leaders are the same shape: search,
Gmail, Sheets, PubMed [MEASURED, hedwigai registry comparison Nov 2026].

**Plugin installs mirror that.** Claude Code official marketplace: 653
plugins listed Dec 10, 2026, 8.6M installs, top 10 = 55%, median plugin
~1,644 installs (96 in the July snapshot) [MEASURED, marketplace counts via
vibecoding.app Dec 10 + quinton.me Jul 24]. Top: frontend-design 1.13M,
superpowers 1.01M, code-review 439k, context7 418k, playwright 320k.
Two demand buckets matter for TORX: **checking the agent's work ≈14% of
installs** (code-review, code-simplifier, security-guidance, pr-review) and
**configuring the agent itself ≈14.7%** [DERIVED, quinton.me grouping].
Verification/audit is a proven, paid-attention category; novel science is not.

**Distribution reality [DERIVED]:** a niche research plugin with no
browser/docs/SaaS surface lands in the median tail (hundreds–low thousands
of installs) unless it rides a checking-work workflow agents already run
(CI gate, PR review, pre-deploy check) or a registry agents search at
call time. Publish once to the official MCP registry; Smithery/Glama/
MCP.so downstream-copy it [CLAIMED, elems.ai Q3 2026].

**Monetization:** MCP has no native payment layer; x402 (HTTP 402, USDC,
Base/Solana) is the default per-call rail — Cloudflare Agents SDK
`paidTool`, Zuplo policy, Stripe x402, Coinbase CDP facilitator (first
1,000 tx/mo free, then $0.001) [MEASURED from vendor docs via andrew.ooo
Dec 17, 2026]. Scale signals: ~607k x402 settlements/mo run-rate sampled
on-chain Dec 19 [MEASURED, Major Labs]; Coinbase-reported ~165M tx /
69k active agents / **median $0.028/call** [CLAIMED, Coinbase via
systemprompt.io]. Human-at-keyboard callers monetize via OAuth +
subscription instead [CLAIMED, hypawave]. Lesson: per-call prices must
price the work — search/scrape clears at ~$0.01, a report that runs real
compute needs dollars [DERIVED].

## 2. Demand: embedding / retrieval / eval tooling

- **RAG eval is a real, consolidating market — do not build a platform.**
  DeepEval (OSS, CI gating) + Confident AI hosted $200–2,000/mo/org;
  Braintrust Pro $249/mo; Galileo $100/mo (Cisco/Splunk); Langfuse $29+;
  Ragas free but maintenance uneven in 2026; OpenAI Evals shut Nov 30,
  2026, pointing to Promptfoo (acquired ~$86M) [MEASURED prices,
  ecorpit/softforja checked Nov–Dec 2026]. Judge-model cost dominates
  platform cost. Incumbents are **LLM-judge-based, generation-focused**.
- **The gap [DERIVED]:** nobody in that set sells (a) judged-only,
  contamination-disclosed retrieval scoring with bootstrap CIs as a
  callable tool, or (b) bit-exact determinism/reproducibility auditing of
  embedding pipelines. Determinism demand is real but diffuse: enterprise
  writing in 2026 frames it as auditability/regression/compliance pain
  ("determinism gap", irreproducible incidents, silent FP32→BF16 drift)
  [CLAIMED, trade press Dec 2026] — buyers pay for audits and CI gates,
  not for a determinism *metric* alone.
- **Who pays:** platform/ML teams shipping RAG (eval platforms $100–249/mo
  prove willingness), regulated/federal-adjacent teams (audit trail),
  agent builders needing a pre-deploy retrieval gate. Igor's $495 GEM
  audit is the human-priced version of exactly this.

## 3. Candidate use cases vs demand — brutal mapping

| PLUGIN-PLAN candidate | Verdict | Why |
|---|---|---|
| 1. Gradient-orthogonality probe | **Kill as product; keep internal** | Refuted science, zero agent-usage category, no caller. Nobody's workflow calls cos² vs permutation null. Registry entry, not a tool. |
| 2. TORX rerank feature scoring | **Demote to #5, research-only** | Reranking is a real category, but TORX feature has no measured gain (ELF-6 refutations). Selling an unproven feature = reputation risk. Only with shuffled ablation + dev-frozen protocol, free. |
| 3. Determinism/exactness check | **Promote to #1** | Fits checking-work bucket (14% installs), audit/compliance demand, Igor has measured assets (bit-identical probes, integer-exact engine, DOIs). Callable, repeatable, CI-shaped. |
| 4. Experiment registry query | **Keep, internal/free** | No external market; high value inside Igor's mesh (agents asking "what's refuted?"). Retention glue, not revenue. |
| 5. Pre-registration + verdict logging | **Keep, bundle with #4** | Same: internal discipline tool; externally it's a feature of an eval harness, not a product. |
| 6. Biomed corpus gradient plot | **Kill as tool; one-off service** | Single-corpus, single-customer shape. Do it as a backlog experiment / audit deliverable, not a plugin surface. |

**Better use cases the market supports (new):**
- **Judged-only retrieval eval harness** — nDCG@10 on judged queries only,
  bootstrap CI + Holm, contamination/training-data disclosure block,
  hash-stamped run record. Directly productizes the published package
  (Zenodo/HF DOIs, MTEB PR #943 merged). Incumbents don't do this shape.
- **Retrieval regression gate** — diff two models/runs on a frozen judged
  set, pass/fail vs pre-registered delta; the CI/PR-review shape agents
  already install. This is use case 3+eval fused into a workflow.

## 4. Ranked final use-case list (top 5)

1. **Embedding determinism audit** — Caller: coding/CI agents + ML platform
   humans. Frequency: per model/version change, weekly in CI. Surface:
   `audit_determinism(model, texts?, repeats)` → bit-identity verdict,
   max-abs-diff, hash set, precision/hardware disclosure, signed record.
   Money: free basic check (funnel) → x402 ~$0.99/full audit report;
   upsell $495 GEM audit. Build: low (probe exists; packaging + hosted
   endpoint on existing Cloudflare x402 stack).
2. **Judged-only retrieval eval** — Caller: RAG/agent builders, benchmark
   submitters. Frequency: per model candidate. Surface:
   `eval_retrieval(model, dataset)` → judged-only nDCG@10, CI95, judged
   count, protocol + contamination disclosure, run hash. Money: x402
   $1–5/run (GPU cost real; price the work), free SciFact demo cell.
   Build: medium (harness exists from Dec 20 runs; needs hosted GPU path
   or bring-your-own-endpoint mode first).
3. **Retrieval regression gate** — Caller: CI agents on PRs touching
   embedding/chunking config. Frequency: per PR. Surface:
   `regression_gate(baseline_run, candidate_run, threshold)` → delta,
   paired-test p, pass/fail. Money: free OSS gate → hosted history/
   attestation x402 or subscription. Build: low-medium (diff + stats on
   stored runs; rides #2's records).
4. **Registry + pre-registration (mesh-internal)** — Caller: Igor's agents
   (Muse/Codex/OpenCode via Crosswalk-adjacent surface). Frequency: daily.
   Surface: `registry_query`, `preregister`, `log_verdict`. Money: free;
   value is preventing repeated refuted work across the mesh. Build: low.
5. **TORX rerank feature w/ ablation (research)** — Caller: Igor + curious
   researchers. Frequency: episodic. Surface: feature scores + shuffled
   ablation in one call, verdict vs frozen threshold. Money: free;
   reputation/research only until a measured gain exists. Build: medium.

## 5. Caveats

- Install/download counts include CI/bots and stale snapshots [MEASURED
  caveat in sources]; treat as upper bounds and rank signals, not users.
- x402 volume/median-price figures are partly vendor-reported [CLAIMED];
  the rail is real and shipped by Cloudflare/Stripe/Coinbase, the revenue
  at niche scale is unproven — funnel-to-$495-audit is the safer primary
  monetization, x402 the metered secondary.
- ChatGPT seat input via Crosswalk #gxej3p pending in parallel: it could
  change ranking if it surfaces (a) ChatGPT-app-directory demand for
  eval/audit tools, or (b) Codex plugin-directory specifics. It does not
  change the kill verdicts (1, 6) — those fail on caller absence, not
  channel.

## 6. Sharpened scope (Igor correction Dec 21, 1:46 PM ET): OpenCode + agent spend

### What OpenCode users actually install [MEASURED, opencode.im rankings + npm, Dec 2026]
oh-my-opencode (orchestration/skills) 332k downloads/30d, 71.6k stars;
claude-code-safety-net (tool-call guard) 226k/30d; opencode-dynamic-context-pruning
90–94k/30d; oh-my-opencode-slim 48k; opencode-mem (persistent memory) 53k;
plus supermemory, opencode-quota (usage visibility), exa-search, Context7.
Reading: OpenCode demand = **orchestration, context/token reduction, memory,
safety/verification gates, quota visibility, search/docs**. Not novel science.

### Where agent money actually goes [MEASURED/CLAIMED, Dec 2026 sources]
- Input/context resend dominates: ~85% of session cost, 62% tied to resent
  context, input:output ~25:1 (AlterSquare/Vantage example); one trace study:
  87.8% of spend is context handling, 97% of billed tokens are cache reads
  (722 sessions, 34.6B tokens) [CLAIMED, fromthematrix.dev].
- Cost scales ~C^2.5 with context size; doubling context ≈6x cost
  (LangWatch 2,451 sessions) [CLAIMED]. Retry/debug loops are quadratic:
  50 steps ≈26–29x naive estimate, 200 steps ≈100x [DERIVED, bex.co].
- Tool/MCP schemas alone: 10k–60k tokens/turn in multi-server setups;
  filtering schemas removes 21k–57k tokens/typical turn (Chen & Shi,
  arXiv:2609.22114) [CLAIMED]. 40–60% of history tokens are tool results
  adding no performance gain [CLAIMED, AlterSquare].
- Parallel agents multiply: naive 5-agent run $12–30 vs $5–12 tightened;
  each agent reloads prompts/tools/repo context [CLAIMED].
- Verification is the real bill: human review ≈99% of cost-per-correct-answer
  in worked models ($14.43 vs $0.03 price-sheet) [DERIVED, tylerrwall.com];
  LLM-judge eval spend dominates eval-platform cost (RAG section above).
- Paid tool calls (x402 median ~$0.028 [CLAIMED]) are rounding error next
  to token/context spend. **Agents don't overspend on tools; they overspend
  re-reading, retrying, and re-verifying.**

### TORX fit, re-ranked by (spend displaced/captured × frequency)
This supersedes the §4 ranking for build order.

1. **Deterministic semantic cache / context-pruning retrieval layer** —
   every turn, every OpenCode session. Exact/hash-stable embeddings make
   cache keys and dedupe decisions reproducible: skip re-reads of unchanged
   files/chunks, prune stale tool results by semantic relevance, retrieve
   only needed memory. Displaces the #1 spend (context resend). Caller:
   OpenCode/oh-my-opencode hooks + Muse. Money: free plugin (adoption,
   matches dynamic-context-pruning's 90k+/mo demand) → hosted metered
   cache/attestation x402. Build: medium; must beat incumbent pruning
   plugins on measured tokens-saved, or don't ship.
2. **Verification/regression gate** — per PR / per agent-loop exit.
   Determinism check + judged-only regression delta as a cheap deterministic
   verdict replacing LLM-judge calls and human re-verification, and a stop
   rule that breaks quadratic retry loops. Displaces judge spend + retry
   burn. Money: free gate → x402 ~$0.99/attested report → $495 GEM audit.
   Build: low-medium (assets exist).
3. **Refutation/registry memory** — daily, mesh-internal first. Persistent
   searchable memory is proven OpenCode demand (opencode-mem 53k/30d,
   supermemory, Hindsight); ours is the verified-verdict flavor: agents
   query before re-running refuted lanes (ELF-6, orthogonality) instead of
   re-deriving them at frontier-token prices. Money: free/internal;
   external = memory-plugin niche. Build: low.
4. **Judged-only retrieval eval harness** — per model candidate. Replaces
   LLM-judge eval spend with deterministic judged scoring + CI. Money:
   x402 $1–5/run. Build: medium. (Was #2 in §4; demoted only because
   frequency is lower than per-turn/per-PR spend.)
5. **TORX rerank feature w/ ablation** — episodic, research-only, free.
   Unchanged. Orthogonality probe and Biomed plot remain killed as
   products: zero spend displaced, zero caller frequency.

**Bottom line:** sell spend displacement, not science. The plugin that
wins in OpenCode is the one that visibly cuts tokens/retries/verification
per session; TORX's deterministic-embedding assets map onto exactly that,
while the TORX gradient science itself maps onto nothing agents pay for.
