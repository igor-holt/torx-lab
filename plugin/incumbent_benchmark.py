#!/usr/bin/env python3
"""Incumbent benchmark: TORX semantic_cache_prune vs DCP automatic strategy.

Incumbent: @tarquinen/opencode-dcp v3.2.2 (npm, AGPL-3.0-or-later),
repo Tarquinen/opencode-dynamic-context-pruning. It hooks OpenCode and
cannot run standalone here: its headline `compress` tool is model-driven
(the LLM writes summaries), so that leg is bounded analytically, not
measured. Its automatic strategies are deterministic and reimplemented
faithfully from source (lib/strategies/deduplication.ts,
purge-errors.ts, lib/messages/prune.ts, lib/config.ts defaults):
  - deduplication enabled: identical tool+params -> keep most recent,
    older replaced by placeholder
    "[Output removed to save context - information superseded or no
    longer needed]" (19 est. tokens by chars/4).
  - purgeErrors enabled, turns=4: errored tool inputs pruned after
    4 turns. Fixture has no error chunks -> no-op, disclosed.
  - protected tools / pinned kept.
Fixture proxy: exact-duplicate chunk text stands in for identical
tool+params. DCP-auto has NO token-budget mechanism; to compare at
25%/50% budgets we also run dcp-auto+truncate-recent (host-side
fallback proxy, DERIVED, not DCP itself).

Fixture 2 (paraphrase): relevant chunks drawn only from paraphrase
pools avoiding query vocabulary; distractors keep query words.
Ground truth by construction, synthetic, seed 7.
"""
import hashlib, json, os, random, statistics, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import benchmark as B, server

PLACEHOLDER = ("[Output removed to save context - information "
               "superseded or no longer needed]")
PH_TOKENS = server.estimate_tokens(PLACEHOLDER)

def dcp_auto(chunks):
    """Return (kept_indices, tokens_used incl. placeholders)."""
    last = {}
    for c in chunks:
        if not c["pinned"]:
            last[c["sha256"]] = c["index"]
    kept, used = [], 0
    for c in chunks:
        if c["pinned"] or last.get(c["sha256"]) == c["index"]:
            kept.append(c["index"]); used += c["tokens"]
        else:
            used += PH_TOKENS  # placeholder replaces pruned content
    return sorted(kept), used

def metrics(chunks, kept, used_override=None):
    m = B.relevance_metrics(chunks, kept)
    if used_override is not None:
        m["tokens_used"] = used_override
        m["relevance_per_1k_tokens"] = m["relevance_retained_unique"] / (used_override/1000)
    total = sum(c["tokens"] for c in chunks)
    m["savings_pct"] = 100.0*(total-m["tokens_used"])/total
    return m

def run_fixture(name, chunks, query):
    total = sum(c["tokens"] for c in chunks)
    inputs = [{"id": c["id"], "text": c["text"], "pinned": c["pinned"]} for c in chunks]
    out = {"fixture": name, "total_tokens": total, "budgets": {}}
    # DCP-auto alone (no budget mechanism)
    kept, used = dcp_auto(chunks)
    out["dcp_auto_only"] = metrics(chunks, kept, used)
    for frac in (0.25, 0.50):
        budget = int(total*frac)
        torx = server.semantic_cache_prune({"query": query, "chunks": inputs, "token_budget": budget})
        torx2 = server.semantic_cache_prune({"query": query, "chunks": inputs, "token_budget": budget})
        det = server.canonical_json(torx) == server.canonical_json(torx2)
        # dcp-auto then truncate-recent among survivors to budget
        survivors = [chunks[i] for i in kept]
        # placeholder cost counts against budget
        ph_cost = used - sum(c["tokens"] for c in survivors)
        trunc_kept = B.truncate(survivors, budget - ph_cost, keep_recent=True) \
            if False else None
        # truncate() uses c["index"] into chunks; survivors retain index
        kept2, used2 = [], ph_cost
        for c in survivors:
            if c["pinned"]:
                kept2.append(c["index"]); used2 += c["tokens"]
        for c in reversed([c for c in survivors if not c["pinned"]]):
            if used2 + c["tokens"] <= budget:
                kept2.append(c["index"]); used2 += c["tokens"]
        methods = {
            "truncate-recent": metrics(chunks, B.truncate(chunks, budget, True)),
            "dcp-auto+truncate-recent(proxy)": metrics(chunks, sorted(kept2), used2),
            "semantic_cache_prune": metrics(chunks, [k["index"] for k in torx["kept"]]),
        }
        out["budgets"][str(frac)] = {"budget": budget, "deterministic": det, "methods": methods}
    # latency dcp_auto vs torx
    def timed(fn, reps=30):
        s=[]
        for _ in range(reps):
            t0=time.perf_counter(); fn(); s.append((time.perf_counter()-t0)*1000)
        return round(statistics.mean(s),3)
    out["latency_ms_mean"] = {
        "dcp_auto": timed(lambda: dcp_auto(chunks)),
        "torx_prune_50pct": timed(lambda: server.semantic_cache_prune(
            {"query": query, "chunks": inputs, "token_budget": int(total*0.5)})),
    }
    return out

PARA_RELEVANT = [
    "Repeat-encoding the same passages gave identical vectors on every pass, zero ULP apart.",
    "Scores on the labeled query set dropped after the encoder change; compare with the frozen reference run.",
    "That research lane was closed in December after the confirmatory run came back negative.",
    "The checkpoint comparison flagged a quality drop beyond the allowed margin.",
    "Labeled-set quality is the only number that counts; unlabeled items stay out of the average.",
    "Earlier experiments already settled this question; repeating them burns compute for nothing.",
    "The frozen reference scores and content fingerprints are stored with the run record.",
    "A silent model swap would show up as a fingerprint mismatch in the run record.",
    "Identical inputs must map to identical outputs, or the audit trail means nothing.",
    "Only items with human labels belong in the denominator of the quality average.",
    "The December confirmatory experiment settled the alignment question in the negative.",
    "Content fingerprints recorded up front expose any silent substitution later.",
]

def build_fixture2():
    rng = random.Random(7)
    chunks = [{"id": "pinned-%d" % i, "text": t, "pinned": True,
               "relevant": True, "kind": "pinned"} for i, t in enumerate(B.PINNED)]
    body = []
    def make(pool, kind, rel, span, role):
        n = rng.randint(*span)
        sents = rng.sample(pool, n) if n <= len(pool) else rng.choices(pool, k=n)
        return {"text": "[%s] %s" % (role, " ".join(sents)), "pinned": False,
                "relevant": rel, "kind": kind}
    for i in range(28):
        body.append(make(PARA_RELEVANT, "relevant:paraphrase", True, (3,6),
                         rng.choice(["assistant","tool_result","user"])))
    for i in range(15):
        pool = list(B.DISTRACTOR.values())[i % 3]
        body.append(make(pool, "distractor", False, (3,8), rng.choice(["tool_result","assistant"])))
    for i in range(69):
        pool = list(B.IRRELEVANT.values())[i % len(B.IRRELEVANT)]
        role = rng.choice(["tool_result","tool_result","assistant","user"])
        body.append(make(pool, "irrelevant", False, (6,14) if role=="tool_result" else (2,6), role))
    rng.shuffle(body); chunks.extend(body)
    rel = [i for i,c in enumerate(chunks) if c["relevant"] and not c["pinned"]]
    irr = [i for i,c in enumerate(chunks) if not c["relevant"]]
    for src in [chunks[i] for i in rng.sample(rel,3)] + [chunks[i] for i in rng.sample(irr,3)]:
        chunks.insert(rng.randint(len(chunks)//2, len(chunks)),
                      {"text": src["text"], "pinned": False,
                       "relevant": src["relevant"], "kind": "duplicate"})
    for i, c in enumerate(chunks):
        c.setdefault("id", "chunk-%03d" % i); c["index"] = i
        c["tokens"] = server.estimate_tokens(c["text"])
        c["sha256"] = server.sha256_hex(c["text"])
    return chunks

if __name__ == "__main__":
    results = [run_fixture("fixture1-lexical", B.build_fixture(), B.QUERY),
               run_fixture("fixture2-paraphrase", build_fixture2(), B.QUERY)]
    print(json.dumps(results, indent=1))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
              "incumbent_results.json"), "w") as fh:
        json.dump(results, fh, indent=1)
