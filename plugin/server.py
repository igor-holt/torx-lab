#!/usr/bin/env python3
"""TORX Lab plugin — MCP tool surface (stdio JSON-RPC, stdlib only).

Local only. Three deterministic tools:

  1. semantic_cache_prune — context pruning by integer/hash embeddings.
     No floats in the scoring path: feature hashing via SHA-256, integer
     IDF weights, integer dot product, integer-sqrt norms, scores reported
     as integer micro-cosine. Same input -> byte-identical output.
  2. verification_gate — deterministic regression verdict (PASS/FAIL) from
     baseline vs candidate metrics/hashes. Hash receipts, judged-only
     denominator guard, no LLM judge.
  3. registry_query — lookup over ../REGISTRY.md (refutations/verdicts) so
     agents stop re-deriving refuted lanes.

Transport: MCP over stdio, newline-delimited JSON-RPC 2.0.
Methods: initialize, ping, tools/list, tools/call. Notifications
(no "id") get no response.

Run:  python3 server.py
The tool functions are also importable (semantic_cache_prune,
verification_gate, registry_query) for tests/benchmarks.
"""

import functools
import hashlib
import json
import math
import os
import re
import sys

SERVER_NAME = "torx-lab"
SERVER_VERSION = "0.1.0"
DEFAULT_PROTOCOL_VERSION = "2024-11-05"

# --------------------------------------------------------------------------
# Deterministic primitives
# --------------------------------------------------------------------------

_TOKEN_RE = re.compile(r"[a-z0-9]+")
EMBED_DIM = 2048
MICRO = 1_000_000


def canonical_json(obj):
    """Byte-stable JSON: sorted keys, fixed separators, ASCII only."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True)


def sha256_hex(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def estimate_tokens(text):
    """Deterministic token estimate: ceil(chars / 4), min 1 if non-empty."""
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def tokenize(text):
    return _TOKEN_RE.findall(text.lower())


@functools.lru_cache(maxsize=65536)
def _feature_bucket_sign(feature):
    """SHA-256 feature hashing: (bucket, sign). No PYTHONHASHSEED use.
    Memoized pure function; caching does not affect determinism."""
    digest = hashlib.sha256(feature.encode("utf-8")).digest()
    bucket = int.from_bytes(digest[:8], "big") % EMBED_DIM
    sign = 1 if (digest[8] & 1) == 0 else -1
    return bucket, sign


def _char_trigrams(token):
    padded = "^" + token + "$"
    return [padded[i:i + 3] for i in range(len(padded) - 2)]


def _idf_weights(chunk_token_sets):
    """Integer IDF-ish weights in [1024, 2048]: rarer token -> heavier."""
    n = len(chunk_token_sets)
    df = {}
    for token_set in chunk_token_sets:
        for tok in token_set:
            df[tok] = df.get(tok, 0) + 1

    def weight(tok):
        d = df.get(tok, 0)
        return 1024 + ((n - d) * 1024) // (n + 1)

    return weight


def embed_integer(text, weight_fn):
    """Integer embedding: unigrams at full IDF weight, char trigrams at
    weight//3 (morphological robustness: deterministic ~ determinism).
    Returns sparse dict {bucket: int} over EMBED_DIM buckets. Pure
    integer arithmetic; sums are order-independent, so dict iteration
    order cannot affect results."""
    vec = {}
    for tok in tokenize(text):
        w = weight_fn(tok)
        bucket, sign = _feature_bucket_sign("w:" + tok)
        vec[bucket] = vec.get(bucket, 0) + sign * w
        tri_w = w // 3
        if tri_w:
            for tri in _char_trigrams(tok):
                bucket, sign = _feature_bucket_sign("t:" + tri)
                vec[bucket] = vec.get(bucket, 0) + sign * tri_w
    return {b: v for b, v in vec.items() if v != 0}


def micro_cosine(vec_a, vec_b):
    """Integer micro-cosine in [-1_000_000, 1_000_000]. No floats.
    Inputs are sparse {bucket: int} dicts from embed_integer."""
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    dot = 0
    for bucket, a in vec_a.items():
        b = vec_b.get(bucket)
        if b is not None:
            dot += a * b
    norm_a_sq = sum(v * v for v in vec_a.values())
    norm_b_sq = sum(v * v for v in vec_b.values())
    if norm_a_sq == 0 or norm_b_sq == 0:
        return 0
    denom = math.isqrt(norm_a_sq) * math.isqrt(norm_b_sq)
    if denom == 0:
        return 0
    score = (dot * MICRO) // denom
    if score > MICRO:
        score = MICRO
    elif score < -MICRO:
        score = -MICRO
    return score


# --------------------------------------------------------------------------
# Tool 1: semantic_cache_prune
# --------------------------------------------------------------------------

def semantic_cache_prune(args):
    """Prune context chunks to a token budget by deterministic relevance.

    Args:
      query (str, required): current task/question the context must serve.
      chunks (list, required): [{"id": str?, "text": str,
                                 "pinned": bool?}, ...] in context order.
      token_budget (int, required): max estimated tokens to keep.
      min_score_micro (int, optional): drop non-pinned chunks scoring below
        this integer micro-cosine, even if budget remains.
      include_text (bool, optional, default False): include kept text.

    Pinned chunks are always kept (system prompt etc.), even over budget;
    overage is reported. Exact-duplicate chunks (same SHA-256) are dropped
    after the first occurrence. Remaining chunks are ranked by integer
    micro-cosine to the query (ties: earlier index first) and greedily
    kept while they fit the remaining budget.
    """
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    query = args.get("query")
    chunks = args.get("chunks")
    budget = args.get("token_budget")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string")
    if not isinstance(chunks, list):
        raise ValueError("chunks must be a list")
    if not isinstance(budget, int) or isinstance(budget, bool) or budget < 0:
        raise ValueError("token_budget must be a non-negative integer")
    min_score = args.get("min_score_micro")
    if min_score is not None and (not isinstance(min_score, int)
                                  or isinstance(min_score, bool)):
        raise ValueError("min_score_micro must be an integer")
    include_text = bool(args.get("include_text", False))

    items = []
    for idx, chunk in enumerate(chunks):
        if not isinstance(chunk, dict) or not isinstance(
                chunk.get("text"), str):
            raise ValueError("chunks[%d] must be an object with text" % idx)
        text = chunk["text"]
        items.append({
            "index": idx,
            "id": chunk.get("id") if isinstance(chunk.get("id"), str)
                  else "chunk-%d" % idx,
            "text": text,
            "pinned": bool(chunk.get("pinned", False)),
            "tokens": estimate_tokens(text),
            "sha256": sha256_hex(text),
        })

    weight_fn = _idf_weights([set(tokenize(it["text"])) for it in items])
    query_vec = embed_integer(query, weight_fn)
    for it in items:
        it["score_micro"] = micro_cosine(
            query_vec, embed_integer(it["text"], weight_fn))

    kept, dropped = [], []
    seen_hashes = set()
    used = 0

    # Pass 1: pinned chunks, in order. Duplicates of pinned still dedupe.
    deferred = []
    for it in items:
        if it["sha256"] in seen_hashes:
            dropped.append((it, "duplicate"))
            continue
        seen_hashes.add(it["sha256"])
        if it["pinned"]:
            kept.append(it)
            used += it["tokens"]
        else:
            deferred.append(it)

    # Pass 2: ranked greedy fill.
    deferred.sort(key=lambda it: (-it["score_micro"], it["index"]))
    for it in deferred:
        if min_score is not None and it["score_micro"] < min_score:
            dropped.append((it, "low_score"))
        elif used + it["tokens"] <= budget:
            kept.append(it)
            used += it["tokens"]
        else:
            dropped.append((it, "budget"))

    kept.sort(key=lambda it: it["index"])
    dropped.sort(key=lambda pair: pair[0]["index"])

    tokens_before = sum(it["tokens"] for it in items)
    tokens_after = used
    tokens_saved = tokens_before - tokens_after

    def entry(it, reason=None):
        e = {"index": it["index"], "id": it["id"],
             "score_micro": it["score_micro"], "tokens": it["tokens"],
             "sha256": it["sha256"], "pinned": it["pinned"]}
        if reason is not None:
            e["reason"] = reason
        if include_text and reason is None:
            e["text"] = it["text"]
        return e

    result = {
        "tool": "semantic_cache_prune",
        "query_sha256": sha256_hex(query),
        "token_budget": budget,
        "chunks_in": len(items),
        "chunks_kept": len(kept),
        "chunks_dropped": len(dropped),
        "tokens_before": tokens_before,
        "tokens_after": tokens_after,
        "tokens_saved": tokens_saved,
        "savings_basis_points": (tokens_saved * 10000 // tokens_before
                                 if tokens_before else 0),
        "over_budget": tokens_after > budget,
        "kept": [entry(it) for it in kept],
        "dropped": [entry(it, reason) for it, reason in dropped],
    }
    result["receipt_sha256"] = sha256_hex(canonical_json({
        "query_sha256": result["query_sha256"],
        "token_budget": budget,
        "min_score_micro": min_score,
        "kept_sha256": [it["sha256"] for it in kept],
        "tokens_before": tokens_before,
        "tokens_after": tokens_after,
    }))
    return result


# --------------------------------------------------------------------------
# Tool 2: verification_gate
# --------------------------------------------------------------------------

def _to_micro(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("%s must be a number" % what)
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("%s must be finite" % what)
    return int(round(value * MICRO))


def _validate_run(run, name):
    if not isinstance(run, dict):
        raise ValueError("%s must be an object" % name)
    metrics = run.get("metrics", {})
    hashes = run.get("hashes", {})
    if not isinstance(metrics, dict):
        raise ValueError("%s.metrics must be an object" % name)
    if not isinstance(hashes, dict):
        raise ValueError("%s.hashes must be an object" % name)
    for key, val in hashes.items():
        if not isinstance(val, str):
            raise ValueError("%s.hashes.%s must be a string" % (name, key))
    judged = run.get("judged_count")
    if judged is not None and (not isinstance(judged, int)
                               or isinstance(judged, bool) or judged < 0):
        raise ValueError("%s.judged_count must be a non-negative integer"
                         % name)
    return metrics, hashes, judged


def verification_gate(args):
    """Deterministic regression verdict: baseline vs candidate.

    Args:
      baseline / candidate (object, required):
        {"label": str?, "metrics": {name: number},
         "hashes": {name: str}?, "judged_count": int?,
         "protocol": str?}
      tolerance (number, optional, default 0): allowed regression per
        metric (higher-is-better unless listed in lower_is_better).
      metric_tolerances (object, optional): per-metric tolerance override.
      lower_is_better (list[str], optional): metrics where up = regression.
      require_hash_match (list[str], optional): hash names that must be
        present and identical in both runs (e.g. model/data hashes).
      require_judged_not_shrunk (bool, optional, default True): candidate
        judged_count must be >= baseline's and > 0 when baseline has one
        (judged-only denominator guard).

    Scores are converted to integer micro-units; all comparisons integer.
    Verdict PASS iff no failures. Receipts are SHA-256 over canonical JSON.
    """
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    baseline = args.get("baseline")
    candidate = args.get("candidate")
    base_metrics, base_hashes, base_judged = _validate_run(
        baseline, "baseline")
    cand_metrics, cand_hashes, cand_judged = _validate_run(
        candidate, "candidate")

    tolerance_micro = _to_micro(args.get("tolerance", 0), "tolerance")
    if tolerance_micro < 0:
        raise ValueError("tolerance must be >= 0")
    metric_tol = {}
    raw_mt = args.get("metric_tolerances", {})
    if not isinstance(raw_mt, dict):
        raise ValueError("metric_tolerances must be an object")
    for key, val in raw_mt.items():
        metric_tol[key] = _to_micro(val, "metric_tolerances." + str(key))
        if metric_tol[key] < 0:
            raise ValueError("metric_tolerances values must be >= 0")
    lower_is_better = set(args.get("lower_is_better", []))
    require_hash_match = list(args.get("require_hash_match", []))
    require_judged = bool(args.get("require_judged_not_shrunk", True))

    failures = []
    deltas = {}

    for name in sorted(base_metrics):
        base_micro = _to_micro(base_metrics[name], "baseline.metrics." + name)
        if name not in cand_metrics:
            failures.append({"check": "missing_metric", "metric": name,
                             "detail": "candidate is missing metric"})
            continue
        cand_micro = _to_micro(cand_metrics[name],
                               "candidate.metrics." + name)
        delta = cand_micro - base_micro
        tol = metric_tol.get(name, tolerance_micro)
        deltas[name] = {
            "baseline_micro": base_micro,
            "candidate_micro": cand_micro,
            "delta_micro": delta,
            "tolerance_micro": tol,
            "lower_is_better": name in lower_is_better,
        }
        regressed = delta > tol if name in lower_is_better else delta < -tol
        if regressed:
            failures.append({
                "check": "regression", "metric": name,
                "detail": "delta_micro %d exceeds tolerance_micro %d"
                          % (delta, tol)})

    for name in sorted(set(require_hash_match)):
        if name not in base_hashes or name not in cand_hashes:
            failures.append({"check": "hash_missing", "metric": name,
                             "detail": "required hash absent in a run"})
        elif base_hashes[name] != cand_hashes[name]:
            failures.append({"check": "hash_mismatch", "metric": name,
                             "detail": "hashes differ between runs"})

    if require_judged and base_judged is not None:
        if cand_judged is None:
            failures.append({"check": "judged_missing", "metric": None,
                             "detail": "candidate has no judged_count"})
        elif cand_judged == 0:
            failures.append({"check": "judged_zero", "metric": None,
                             "detail": "candidate judged_count is 0"})
        elif cand_judged < base_judged:
            failures.append({
                "check": "judged_shrunk", "metric": None,
                "detail": "candidate judged_count %d < baseline %d"
                          % (cand_judged, base_judged)})

    base_protocol = baseline.get("protocol")
    cand_protocol = candidate.get("protocol")
    if (isinstance(base_protocol, str) and isinstance(cand_protocol, str)
            and base_protocol != cand_protocol):
        failures.append({"check": "protocol_mismatch", "metric": None,
                         "detail": "protocols differ: %r vs %r"
                                   % (base_protocol, cand_protocol)})

    failures.sort(key=lambda f: (f["check"], f["metric"] or ""))
    verdict = "PASS" if not failures else "FAIL"

    result = {
        "tool": "verification_gate",
        "verdict": verdict,
        "baseline_label": baseline.get("label"),
        "candidate_label": candidate.get("label"),
        "deltas": deltas,
        "failures": failures,
        "judged_count": {"baseline": base_judged, "candidate": cand_judged},
        "receipts": {
            "baseline_sha256": sha256_hex(canonical_json(baseline)),
            "candidate_sha256": sha256_hex(canonical_json(candidate)),
        },
    }
    result["receipts"]["verdict_sha256"] = sha256_hex(canonical_json({
        "verdict": verdict,
        "deltas": deltas,
        "failures": failures,
        "baseline_sha256": result["receipts"]["baseline_sha256"],
        "candidate_sha256": result["receipts"]["candidate_sha256"],
        "tolerance_micro": tolerance_micro,
        "metric_tolerances_micro": metric_tol,
        "lower_is_better": sorted(lower_is_better),
        "require_hash_match": sorted(set(require_hash_match)),
        "require_judged_not_shrunk": require_judged,
    }))
    return result


# --------------------------------------------------------------------------
# Tool 3: registry_query
# --------------------------------------------------------------------------

_DEFAULT_REGISTRY = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "REGISTRY.md")
_HEADING_RE = re.compile(r"^##\s+(.*\S)\s*$", re.MULTILINE)
_VERDICT_RE = re.compile(r"\*\*Verdict:\*\*\s*([^\n]+)")
_ENTRY_NUM_RE = re.compile(r"^(\d+)\.\s+(.*)$")
_DATE_RE = re.compile(r"\(([^()]*)\)\s*$")


def _parse_registry(text):
    entries = []
    headings = list(_HEADING_RE.finditer(text))
    for i, match in enumerate(headings):
        title = match.group(1).strip()
        start = match.end()
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        body = text[start:end].strip()
        num_match = _ENTRY_NUM_RE.match(title)
        number = int(num_match.group(1)) if num_match else None
        date_match = _DATE_RE.search(title)
        date = date_match.group(1) if date_match else None
        verdict = None
        verdict_match = _VERDICT_RE.search(body)
        if verdict_match:
            verdict = verdict_match.group(1).strip()
        elif "REFUTED" in title:
            verdict = "REFUTED"
        elif "PASS" in title:
            verdict = "PASS"
        verdict_label = None
        if verdict:
            first = re.split(r"[\s,;—-]+", verdict.strip())[0]
            first = first.strip(".*:").upper()
            if first in ("REFUTED", "PASS", "FAIL", "CONFIRMED", "NULL"):
                verdict_label = first
            elif "REFUTED" in title:
                verdict_label = "REFUTED"
            elif "PASS" in title:
                verdict_label = "PASS"
            else:
                verdict_label = first or None
        entries.append({
            "entry": number,
            "title": title,
            "date": date,
            "verdict": verdict,
            "verdict_label": verdict_label,
            "body": body,
        })
    return entries


def registry_query(args):
    """Search REGISTRY.md entries by query terms.

    Args:
      query (str, required): space-separated terms (substring match,
        case-insensitive; title hits weigh 3x body hits).
      verdict (str, optional): keep only entries whose verdict label
        equals this (e.g. "REFUTED", "PASS").
      limit (int, optional, default 10).
      registry_path (str, optional): override path (default ../REGISTRY.md
        relative to this file).
    """
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    query = args.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be a non-empty string")
    verdict_filter = args.get("verdict")
    if verdict_filter is not None:
        if not isinstance(verdict_filter, str):
            raise ValueError("verdict must be a string")
        verdict_filter = verdict_filter.strip().upper() or None
    limit = args.get("limit", 10)
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("limit must be a positive integer")
    path = args.get("registry_path") or _DEFAULT_REGISTRY
    if not isinstance(path, str):
        raise ValueError("registry_path must be a string")
    with open(path, "rb") as fh:
        raw = fh.read()
    text = raw.decode("utf-8")
    entries = _parse_registry(text)

    terms = [t.strip(".,;:!?()[]{}\"'").lower()
             for t in query.split()]
    terms = [t for t in terms if len(t) >= 2]
    if not terms:
        raise ValueError("query has no usable terms (min length 2)")

    matches = []
    for entry in entries:
        if (verdict_filter
                and entry["verdict_label"] != verdict_filter):
            continue
        title_l = entry["title"].lower()
        body_l = entry["body"].lower()
        score = 0
        for term in terms:
            score += 3 * title_l.count(term) + body_l.count(term)
        if score == 0:
            continue
        snippet = None
        for line in entry["body"].splitlines():
            line_l = line.lower()
            if any(term in line_l for term in terms):
                snippet = line.strip().lstrip("- ").strip()[:240]
                break
        matches.append({
            "entry": entry["entry"],
            "title": entry["title"],
            "date": entry["date"],
            "verdict": entry["verdict"],
            "verdict_label": entry["verdict_label"],
            "score": score,
            "snippet": snippet,
        })
    matches.sort(key=lambda m: (-m["score"],
                                m["entry"] if m["entry"] is not None
                                else 1 << 30))
    return {
        "tool": "registry_query",
        "query": query,
        "terms": terms,
        "verdict_filter": verdict_filter,
        "registry_sha256": hashlib.sha256(raw).hexdigest(),
        "entries_total": len(entries),
        "matches": matches[:limit],
        "matches_total": len(matches),
    }


# --------------------------------------------------------------------------
# MCP surface
# --------------------------------------------------------------------------

TOOLS = [
    {
        "name": "semantic_cache_prune",
        "description": (
            "Prune agent context chunks to a token budget by deterministic "
            "integer/hash-embedding relevance to a query. No floats in "
            "scoring; same input gives byte-identical output. Pinned "
            "chunks always kept; exact duplicates dropped."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "chunks": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "text": {"type": "string"},
                            "pinned": {"type": "boolean"},
                        },
                        "required": ["text"],
                    },
                },
                "token_budget": {"type": "integer", "minimum": 0},
                "min_score_micro": {"type": "integer"},
                "include_text": {"type": "boolean"},
            },
            "required": ["query", "chunks", "token_budget"],
        },
    },
    {
        "name": "verification_gate",
        "description": (
            "Deterministic PASS/FAIL regression verdict comparing baseline "
            "vs candidate metrics/hashes. Integer micro-unit deltas, hash "
            "receipts, judged-count denominator guard. No LLM judge."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "baseline": {"type": "object"},
                "candidate": {"type": "object"},
                "tolerance": {"type": "number", "minimum": 0},
                "metric_tolerances": {"type": "object"},
                "lower_is_better": {"type": "array",
                                    "items": {"type": "string"}},
                "require_hash_match": {"type": "array",
                                       "items": {"type": "string"}},
                "require_judged_not_shrunk": {"type": "boolean"},
            },
            "required": ["baseline", "candidate"],
        },
    },
    {
        "name": "registry_query",
        "description": (
            "Search the TORX Lab experiment registry (REGISTRY.md) by "
            "terms, optionally filtered by verdict label (REFUTED/PASS). "
            "Check before re-running a lane: refutations are recorded."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "verdict": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1},
                "registry_path": {"type": "string"},
            },
            "required": ["query"],
        },
    },
]

_TOOL_FUNCS = {
    "semantic_cache_prune": semantic_cache_prune,
    "verification_gate": verification_gate,
    "registry_query": registry_query,
}


def handle_request(req):
    """Handle one JSON-RPC request dict. Returns response dict or None
    for notifications."""
    if not isinstance(req, dict):
        return {"jsonrpc": "2.0", "id": None,
                "error": {"code": -32600, "message": "invalid request"}}
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}
    is_notification = "id" not in req

    def result(payload):
        if is_notification:
            return None
        return {"jsonrpc": "2.0", "id": req_id, "result": payload}

    def error(code, message):
        if is_notification:
            return None
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": code, "message": message}}

    if method == "initialize":
        client_version = params.get("protocolVersion")
        return result({
            "protocolVersion": client_version
                if isinstance(client_version, str)
                else DEFAULT_PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
    if method == "ping":
        return result({})
    if method == "tools/list":
        return result({"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        func = _TOOL_FUNCS.get(name)
        if func is None:
            return result({
                "content": [{"type": "text",
                             "text": "unknown tool: %r" % (name,)}],
                "isError": True,
            })
        try:
            output = func(arguments)
        except Exception as exc:  # tool errors are results, per MCP
            return result({
                "content": [{"type": "text",
                             "text": "%s: %s" % (type(exc).__name__, exc)}],
                "isError": True,
            })
        return result({
            "content": [{"type": "text", "text": canonical_json(output)}],
            "structuredContent": output,
            "isError": False,
        })
    if is_notification:
        return None  # e.g. notifications/initialized, notifications/cancelled
    return error(-32601, "method not found: %r" % (method,))


def main():
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            out.write(canonical_json({
                "jsonrpc": "2.0", "id": None,
                "error": {"code": -32700, "message": "parse error"}}) + "\n")
            out.flush()
            continue
        if isinstance(req, list):
            responses = [r for r in (handle_request(item) for item in req)
                         if r is not None]
            if responses:
                out.write(canonical_json(responses) + "\n")
                out.flush()
            continue
        response = handle_request(req)
        if response is not None:
            out.write(canonical_json(response) + "\n")
            out.flush()


if __name__ == "__main__":
    main()
