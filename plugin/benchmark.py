#!/usr/bin/env python3
"""TORX Lab plugin benchmark. Stdlib only.

Builds a deterministic synthetic multi-turn agent-context fixture with
labeled ground-truth relevance, then measures semantic_cache_prune vs
no-prune vs naive truncation (recency + head) at 25% / 50% token budgets:
tokens saved and relevance retained. Also measures registry_query and
prune latency. Writes BENCHMARK.md next to this file.

Run: python3 benchmark.py
"""

import datetime
import hashlib
import json
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server  # noqa: E402

SEED = 42
QUERY = ("Before rerunning anything: was gradient orthogonality already "
         "refuted in the registry, and did the deterministic embedding "
         "change regress judged nDCG? Run the verification gate with "
         "hash receipts.")

# --- Sentence pools. Relevant pools share vocabulary with the query the way
# real on-task context does; "hard" relevant paraphrases avoid query terms;
# distractors share query words off-topic (embedded firmware, container
# registry, logic gates). Ground truth is by construction (synthetic).
RELEVANT = {
    "determinism": [
        "The deterministic embedding encoder produced bit-identical vectors across repeat runs.",
        "Integer-exact embedding arithmetic removes float nondeterminism from the scoring path.",
        "Hash receipts for the embedding model and corpus were recorded before the run.",
        "Repeat-encode checks showed zero difference between the two deterministic passes.",
        "The exact_embed witness parity held for all judged queries in the batch.",
        "Determinism audit: same input text, same embedding hash, every time.",
        "Floating point drift is excluded because the embedding path is integer only.",
        "We pinned the model hash so the verification gate can detect silent swaps.",
    ],
    "ndcg": [
        "Judged-only nDCG@10 on SciFact measured 0.8520 over 300 judged queries.",
        "The candidate regressed judged nDCG on NFCorpus by 0.017 against baseline.",
        "Unjudged zeros must not enter the nDCG denominator; judged-only scoring only.",
        "Regression delta on the judged set exceeded the pre-registered tolerance.",
        "FiQA judged nDCG came in at 0.3174, below the fusion system score.",
        "Bootstrap confidence intervals on judged nDCG include zero for this delta.",
        "The regression check compares baseline and candidate on identical judged queries.",
        "nDCG gains claimed without judged denominators are not evidence.",
    ],
    "registry": [
        "Registry entry 1: gradient orthogonality was refuted on Dec 20; gradients are positively aligned.",
        "Do not rerun the orthogonality lane without fresh pre-registration; the registry marks it refuted.",
        "ELF-6 tower and pull variants are refuted and closed in the registry.",
        "The unified Colab run reproduced the orthogonality refutation, mean cos squared 0.15855.",
        "Antiderivative-as-score was refuted against permutation nulls on both corpora.",
        "Check the registry before proposing a rerun of any refuted gradient lane.",
        "Registry verdicts cite artifact hashes so agents can verify instead of re-deriving.",
        "RTPTPA passes are synthetic only per the registry; no retrieval claim attaches.",
    ],
    "gate": [
        "The verification gate returned FAIL because the nDCG delta breached tolerance.",
        "Gate receipts hash the baseline, candidate, and verdict for tamper evidence.",
        "A shrunk judged count fails the verification gate even if scores look better.",
        "Pass requires hash match on model and data plus no metric regression.",
        "The gate is deterministic: no LLM judge, integer micro-unit deltas only.",
        "Baseline and candidate protocols must match or the gate fails the comparison.",
        "Seeded regression test confirms the gate catches a 0.023 nDCG drop.",
        "Verification receipts let CI reproduce the verdict byte for byte.",
    ],
}
HARD_RELEVANT = [
    "Repeat-encoding the same passages gave identical vectors on every pass, zero ULP apart.",
    "Scores on the labeled query set dropped after the encoder change; compare with the frozen reference run.",
    "That research lane was closed in December after the confirmatory run came back negative.",
    "The checkpoint comparison flagged a quality drop beyond the allowed margin.",
    "Labeled-set quality is the only number that counts; unlabeled items stay out of the average.",
    "Earlier experiments already settled this question; repeating them burns compute for nothing.",
    "The frozen reference scores and content fingerprints are stored with the run record.",
    "A silent model swap would show up as a fingerprint mismatch in the run record.",
]
IRRELEVANT = {
    "css": [
        "The flexbox container needs align-items center and a gap of one rem.",
        "Dark mode variables live under the data-theme attribute selector.",
        "The grid template columns collapse to a single column below 720 pixels.",
        "Button hover states should not shift layout; reserve the border width.",
        "Use clamp for fluid type between the mobile and desktop breakpoints.",
    ],
    "weather": [
        "Tomorrow brings sunny skies with a high near 72 and light northwest winds.",
        "A cold front arrives Thursday with rain showers and falling temperatures.",
        "Humidity climbs over the weekend ahead of the next storm system.",
        "Frost advisory in effect for inland valleys until sunrise.",
        "Coastal fog burns off by mid-morning, giving way to clear afternoon skies.",
    ],
    "recipe": [
        "Preheat the oven to 350 degrees and grease the muffin tin.",
        "Whisk flour, sugar, and baking powder before folding in the blueberries.",
        "Simmer the sauce for twenty minutes, stirring occasionally.",
        "Season the chicken with paprika, garlic powder, and a pinch of salt.",
        "Let the dough rise for one hour in a warm, draft-free spot.",
    ],
    "sql": [
        "Add a composite index on user_id and created_at to speed the timeline query.",
        "The migration backfills the new column in batches of ten thousand rows.",
        "Explain analyze shows a sequential scan where an index scan was expected.",
        "Foreign key constraints prevent orphaned rows in the orders table.",
        "Vacuum analyze after the bulk delete to reclaim dead tuples.",
    ],
    "docker": [
        "The compose file mounts the config directory as a read-only volume.",
        "Multi-stage builds keep the final image free of build tooling.",
        "Container networking uses a bridge driver with published ports.",
        "Pin base image digests so rebuilds stay reproducible across machines.",
        "Health checks poll the readiness endpoint every ten seconds.",
    ],
    "marketing": [
        "Our spring campaign lifts conversion with a limited-time bundle offer.",
        "Segment the mailing list by engagement before sending the newsletter.",
        "Landing page copy should lead with the customer outcome, not features.",
        "Retargeting pixels follow visitors who abandoned the checkout flow.",
        "A/B test the subject line against last quarter's winning variant.",
    ],
    "git": [
        "Rebase the feature branch onto main before opening the pull request.",
        "Interactive rebase squashes the fixup commits into one clean change.",
        "The bisect narrowed the regression to a single commit from Tuesday.",
        "Cherry-pick the hotfix onto the release branch and tag it.",
        "Force-with-lease protects teammates from overwritten remote history.",
    ],
    "travel": [
        "The train from the airport takes forty minutes to the city center.",
        "Book the museum tickets online to skip the weekend queue.",
        "Carry-on limits vary by airline; check the weight allowance first.",
        "The hotel offers late checkout for loyalty members on Sundays.",
        "Local transit passes cover the metro, trams, and harbor ferries.",
    ],
}
DISTRACTOR = {
    "embedded": [
        "The embedded firmware updates over the air with signed images.",
        "Embedding the microcontroller bootloader in flash saves board space.",
        "Deterministic scheduling matters for the embedded control loop timing.",
        "The gate driver circuit switches the MOSFET with minimal ringing.",
        "Hash verification of firmware images happens before flashing.",
    ],
    "container-registry": [
        "Push the image to the container registry with the release tag.",
        "The Windows registry key controls the startup program list.",
        "Registry retention policies prune untagged manifests after thirty days.",
        "Verification of registry credentials failed with an expired token.",
        "Mirror the upstream registry to reduce pull latency in CI.",
    ],
    "logic-gates": [
        "The NAND gate truth table shows output low only when both inputs are high.",
        "Email verification gates account creation behind a confirmation link.",
        "The garden gate latch rusted shut after the winter rains.",
        "Gradient descent on the loss surface stalls at the saddle point.",
        "Airport gate changes are announced thirty minutes before boarding.",
    ],
}
PINNED = [
    "You are a coding agent operating in a local workspace. Verify claims "
    "against source artifacts, label measured versus inferred numbers, and "
    "never publish or send anything without explicit per-item approval.",
    "Tool policy: prefer deterministic checks over model judgment; record "
    "hashes for every run artifact; keep context within the token budget "
    "by pruning stale tool results first.",
]


def build_fixture():
    rng = random.Random(SEED)
    chunks = []  # dicts: id, text, pinned, relevant, kind

    for i, text in enumerate(PINNED):
        chunks.append({"id": "pinned-%d" % i, "text": text, "pinned": True,
                       "relevant": True, "kind": "pinned"})

    def make(pool, kind, relevant, n_sent_range, role):
        n = rng.randint(*n_sent_range)
        if n <= len(pool):
            sents = rng.sample(pool, n)
        else:
            sents = rng.choices(pool, k=n)
        return {"text": "[%s] %s" % (role, " ".join(sents)),
                "pinned": False, "relevant": relevant, "kind": kind}

    body = []
    rel_pools = list(RELEVANT.items())
    for i in range(22):  # relevant, on-vocabulary
        kind, pool = rel_pools[i % len(rel_pools)]
        role = rng.choice(["assistant", "tool_result", "user"])
        body.append(make(pool, "relevant:" + kind, True, (3, 8), role))
    for i in range(6):  # hard relevant, paraphrased
        role = rng.choice(["assistant", "tool_result"])
        body.append(make(HARD_RELEVANT, "relevant:hard", True, (3, 6), role))
    distractor_pools = list(DISTRACTOR.items())
    for i in range(15):
        kind, pool = distractor_pools[i % len(distractor_pools)]
        role = rng.choice(["tool_result", "assistant"])
        body.append(make(pool, "distractor:" + kind, False, (3, 8), role))
    irrel_pools = list(IRRELEVANT.items())
    for i in range(69):
        kind, pool = irrel_pools[i % len(irrel_pools)]
        role = rng.choice(["tool_result", "tool_result", "assistant",
                           "user"])
        # Tool results skew long: the realistic context-flooding shape.
        span = (6, 14) if role == "tool_result" else (2, 6)
        body.append(make(pool, "irrelevant:" + kind, False, span, role))

    rng.shuffle(body)
    chunks.extend(body)

    # Exact duplicates (stale re-reads): copy 3 relevant + 3 irrelevant
    # chunks verbatim into later positions.
    rel_idx = [i for i, c in enumerate(chunks)
               if c["relevant"] and not c["pinned"]]
    irrel_idx = [i for i, c in enumerate(chunks) if not c["relevant"]]
    dup_sources = ([chunks[i] for i in rng.sample(rel_idx, 3)]
                   + [chunks[i] for i in rng.sample(irrel_idx, 3)])
    for src in dup_sources:
        pos = rng.randint(len(chunks) // 2, len(chunks))
        chunks.insert(pos, {"text": src["text"], "pinned": False,
                            "relevant": src["relevant"],
                            "kind": "duplicate:" + src["kind"]})
    for i, c in enumerate(chunks):
        c.setdefault("id", "chunk-%03d" % i)
        c["index"] = i
        c["tokens"] = server.estimate_tokens(c["text"])
        c["sha256"] = server.sha256_hex(c["text"])
    return chunks


def relevance_metrics(chunks, kept_indices):
    kept = [chunks[i] for i in kept_indices]
    rel_unique_total = {c["sha256"] for c in chunks if c["relevant"]}
    rel_unique_kept = {c["sha256"] for c in kept if c["relevant"]}
    rel_tokens_total = sum(c["tokens"] for c in chunks if c["relevant"])
    rel_tokens_kept = sum(c["tokens"] for c in kept if c["relevant"])
    tokens_used = sum(c["tokens"] for c in kept)
    retained = (len(rel_unique_kept) / len(rel_unique_total)
                if rel_unique_total else 0.0)
    return {
        "tokens_used": tokens_used,
        "relevance_retained_unique": retained,
        "relevant_token_retention": (rel_tokens_kept / rel_tokens_total
                                     if rel_tokens_total else 0.0),
        "relevance_per_1k_tokens": (retained / (tokens_used / 1000.0)
                                    if tokens_used else 0.0),
        "chunks_kept": len(kept),
    }


def truncate(chunks, budget, keep_recent):
    """Naive truncation: pinned always kept, then newest (or oldest)
    chunks until the budget fills. No relevance signal."""
    kept, used = [], 0
    for c in chunks:
        if c["pinned"]:
            kept.append(c["index"])
            used += c["tokens"]
    rest = [c for c in chunks if not c["pinned"]]
    if keep_recent:
        rest = list(reversed(rest))
    for c in rest:
        if used + c["tokens"] <= budget:
            kept.append(c["index"])
            used += c["tokens"]
    return sorted(kept)


def run():
    chunks = build_fixture()
    total_tokens = sum(c["tokens"] for c in chunks)
    fixture_hash = hashlib.sha256(server.canonical_json(
        [{"id": c["id"], "sha256": c["sha256"], "relevant": c["relevant"],
          "kind": c["kind"]} for c in chunks]).encode()).hexdigest()

    kinds = {}
    for c in chunks:
        kinds[c["kind"].split(":")[0]] = kinds.get(
            c["kind"].split(":")[0], 0) + 1
    rel_chunks = [c for c in chunks if c["relevant"]]
    results = {}
    prune_inputs = [{"id": c["id"], "text": c["text"],
                     "pinned": c["pinned"]} for c in chunks]

    for frac in (0.25, 0.50):
        budget = int(total_tokens * frac)
        prune_out = server.semantic_cache_prune({
            "query": QUERY, "chunks": prune_inputs, "token_budget": budget})
        # Determinism check inside the benchmark.
        prune_out2 = server.semantic_cache_prune({
            "query": QUERY, "chunks": prune_inputs, "token_budget": budget})
        assert server.canonical_json(prune_out) == \
            server.canonical_json(prune_out2), "prune not deterministic"
        methods = {
            "no-prune": [c["index"] for c in chunks],
            "truncate-recent": truncate(chunks, budget, keep_recent=True),
            "truncate-head": truncate(chunks, budget, keep_recent=False),
            "semantic_cache_prune": [k["index"] for k in prune_out["kept"]],
        }
        results[frac] = {"budget": budget, "methods": {}}
        for name, kept_idx in methods.items():
            m = relevance_metrics(chunks, kept_idx)
            m["tokens_saved"] = total_tokens - m["tokens_used"]
            m["savings_pct"] = 100.0 * m["tokens_saved"] / total_tokens
            results[frac]["methods"][name] = m

    # Latency.
    def timed(fn, reps):
        samples = []
        for _ in range(reps):
            t0 = time.perf_counter()
            fn()
            samples.append((time.perf_counter() - t0) * 1000.0)
        samples.sort()
        return {"mean_ms": statistics.mean(samples),
                "p50_ms": samples[len(samples) // 2],
                "p95_ms": samples[int(len(samples) * 0.95)],
                "max_ms": samples[-1], "reps": reps}

    budget50 = results[0.50]["budget"]
    prune_latency = timed(lambda: server.semantic_cache_prune({
        "query": QUERY, "chunks": prune_inputs,
        "token_budget": budget50}), 30)
    registry_latency = timed(lambda: server.registry_query(
        {"query": "orthogonality refuted"}), 200)
    gate_latency = timed(lambda: server.verification_gate({
        "baseline": {"metrics": {"ndcg10": 0.8520},
                     "hashes": {"model": "a"}, "judged_count": 300,
                     "protocol": "judged-only"},
        "candidate": {"metrics": {"ndcg10": 0.8515},
                      "hashes": {"model": "a"}, "judged_count": 300,
                      "protocol": "judged-only"},
        "tolerance": 0.001, "require_hash_match": ["model"]}), 200)

    return {
        "chunks": chunks, "total_tokens": total_tokens,
        "fixture_hash": fixture_hash, "kinds": kinds,
        "rel_chunks": rel_chunks, "results": results,
        "prune_latency": prune_latency,
        "registry_latency": registry_latency,
        "gate_latency": gate_latency,
    }


def write_report(data):
    chunks = data["chunks"]
    total = data["total_tokens"]
    lines = []
    lines.append("# TORX Lab Plugin — Benchmark [MEASURED]")
    lines.append("")
    lines.append("Run: %s UTC, Python %s, seed %d. Local only; synthetic "
                 "fixture, ground truth by construction."
                 % (datetime.datetime.now(datetime.timezone.utc)
                    .strftime("%Y-%m-%d %H:%M"), sys.version.split()[0],
                    SEED))
    lines.append("")
    lines.append("## Protocol")
    lines.append("")
    lines.append("- Fixture: %d chunks simulating a multi-turn agent "
                 "context (pinned system/policy chunks first, then a "
                 "seeded shuffle of assistant/user/tool-result chunks, "
                 "plus 6 exact duplicates as stale re-reads). "
                 "Composition: %s. Relevant chunks: %d of %d (%.1f%% of "
                 "chunks, %.1f%% of tokens). Fixture sha256 `%s`."
                 % (len(chunks),
                    ", ".join("%s %d" % kv for kv in
                              sorted(data["kinds"].items())),
                    len(data["rel_chunks"]), len(chunks),
                    100.0 * len(data["rel_chunks"]) / len(chunks),
                    100.0 * sum(c["tokens"] for c in data["rel_chunks"])
                    / total,
                    data["fixture_hash"][:16] + "…"))
    lines.append("- Relevant = on-task for the query (determinism / judged "
                 "nDCG / registry refutations / verification gate), "
                 "including 6 paraphrased \"hard\" chunks that avoid query "
                 "vocabulary. Distractors share query words off-topic "
                 "(embedded firmware, container registry, logic gates) "
                 "and are labeled NOT relevant.")
    lines.append("- Query: \"%s\"" % QUERY)
    lines.append("- Token estimate: ceil(chars/4), deterministic. Total "
                 "context: %d est. tokens, %d chars. Budgets: 25%% and "
                 "50%% of total. Pinned chunks kept by every method."
                 % (total, sum(len(c["text"]) for c in chunks)))
    lines.append("- Methods: no-prune; truncate-recent (keep newest that "
                 "fit — standard agent behavior); truncate-head (keep "
                 "oldest that fit); semantic_cache_prune (integer/hash "
                 "embeddings, ranked greedy fill, dedupe).")
    lines.append("- Relevance retained: fraction of unique relevant "
                 "chunk hashes kept (duplicates counted once). "
                 "Relevance/1k tokens: retained fraction per 1,000 "
                 "tokens used — the efficiency comparison at a budget.")
    lines.append("- Determinism: prune run twice per budget inside the "
                 "benchmark; outputs asserted byte-identical.")
    lines.append("")

    prune_wins = True
    for frac in (0.25, 0.50):
        res = data["results"][frac]
        lines.append("## Budget %d%% (%d tokens)" % (int(frac * 100),
                                                     res["budget"]))
        lines.append("")
        lines.append("| method | tokens used | saved | chunks kept | "
                     "relevance retained | relevant-token retention | "
                     "relevance / 1k tokens |")
        lines.append("|---|---|---|---|---|---|---|")
        for name in ("no-prune", "truncate-recent", "truncate-head",
                     "semantic_cache_prune"):
            m = res["methods"][name]
            lines.append(
                "| %s | %d | %.1f%% | %d | %.3f | %.3f | %.4f |"
                % (name, m["tokens_used"], m["savings_pct"],
                   m["chunks_kept"], m["relevance_retained_unique"],
                   m["relevant_token_retention"],
                   m["relevance_per_1k_tokens"]))
        lines.append("")
        prune = res["methods"]["semantic_cache_prune"]
        for rival in ("truncate-recent", "truncate-head"):
            if prune["relevance_per_1k_tokens"] <= \
                    res["methods"][rival]["relevance_per_1k_tokens"]:
                prune_wins = False

    lines.append("## Latency [MEASURED]")
    lines.append("")
    lines.append("| tool | reps | mean ms | p50 ms | p95 ms | max ms |")
    lines.append("|---|---|---|---|---|---|")
    for name, lat in (("semantic_cache_prune (120 chunks)",
                       data["prune_latency"]),
                      ("registry_query", data["registry_latency"]),
                      ("verification_gate", data["gate_latency"])):
        lines.append("| %s | %d | %.3f | %.3f | %.3f | %.3f |"
                     % (name, lat["reps"], lat["mean_ms"], lat["p50_ms"],
                        lat["p95_ms"], lat["max_ms"]))
    lines.append("")
    lines.append("## Verdict")
    lines.append("")
    if prune_wins:
        lines.append("On this synthetic fixture, semantic_cache_prune "
                     "retains more labeled relevance per token than both "
                     "naive truncation baselines at both budgets, while "
                     "saving the budgeted share of tokens. That is a "
                     "mechanism check, not a real-world claim: relevance "
                     "here is lexical by construction, which favors a "
                     "lexical embedding. Real agent contexts, paraphrase "
                     "heavier than the 6 hard chunks included, and "
                     "non-lexical relevance (code dependencies, "
                     "coreference) will degrade it. No comparison against "
                     "incumbent pruning plugins (e.g. "
                     "opencode-dynamic-context-pruning) was run; the "
                     "market note's bar — beat incumbents on measured "
                     "tokens saved or don't ship — is not yet met by "
                     "this benchmark.")
    else:
        lines.append("Plainly: semantic_cache_prune does NOT beat both "
                     "naive truncation baselines on relevance retained "
                     "per token at both budgets on this fixture. See "
                     "tables above. Do not ship on this evidence; the "
                     "embedding or ranking needs work first.")
    lines.append("")
    lines.append("## Caveats")
    lines.append("")
    lines.append("- Synthetic fixture, one seed, one query. Ground truth "
                 "by construction; relevant chunks share query vocabulary "
                 "except the 6 hard paraphrases.")
    lines.append("- Token counts are chars/4 estimates, not a real "
                 "tokenizer.")
    lines.append("- Tool-result chunks skew long (6–14 sentences) vs "
                 "relevant chunks (3–8), mirroring context flooding; "
                 "that asymmetry is part of the fixture, disclosed here.")
    lines.append("- Latency is single-machine wall clock, includes "
                 "registry file read+parse per query (no cache).")
    lines.append("")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "BENCHMARK.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return path


def main():
    data = run()
    path = write_report(data)
    print("fixture: %d chunks, %d est tokens, kinds=%s"
          % (len(data["chunks"]), data["total_tokens"], data["kinds"]))
    for frac in (0.25, 0.50):
        res = data["results"][frac]
        print("budget %d%% (%d tok):" % (int(frac * 100), res["budget"]))
        for name, m in res["methods"].items():
            print("  %-22s used=%5d saved=%5.1f%% relevance=%.3f "
                  "rel_tok=%.3f rel/1k=%.4f"
                  % (name, m["tokens_used"], m["savings_pct"],
                     m["relevance_retained_unique"],
                     m["relevant_token_retention"],
                     m["relevance_per_1k_tokens"]))
    for name, lat in (("prune", data["prune_latency"]),
                      ("registry", data["registry_latency"]),
                      ("gate", data["gate_latency"])):
        print("%s latency: mean %.3f ms p95 %.3f ms (n=%d)"
              % (name, lat["mean_ms"], lat["p95_ms"], lat["reps"]))
    print("wrote", path)


if __name__ == "__main__":
    main()
