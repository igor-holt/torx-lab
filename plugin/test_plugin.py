#!/usr/bin/env python3
"""Tests for TORX Lab plugin. Stdlib only. Run: python3 test_plugin.py
(also works under: python3 -m unittest test_plugin -v)"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER_PY = os.path.join(HERE, "server.py")


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


PRUNE_ARGS = {
    "query": "deterministic embedding verification gate ndcg regression",
    "token_budget": 120,
    "chunks": [
        {"id": "sys", "pinned": True,
         "text": "You are a coding agent. Follow the verification protocol."},
        {"id": "relevant",
         "text": ("The deterministic embedding change regressed judged "
                  "nDCG@10 from 0.8520 to 0.8287. The verification gate "
                  "must FAIL this candidate and record hash receipts.")},
        {"id": "weather",
         "text": ("Tomorrow's forecast: sunny with a high of 72 degrees, "
                  "light winds from the northwest, no precipitation "
                  "expected until late evening showers arrive.")},
        {"id": "recipe",
         "text": ("Preheat the oven to 350 degrees. Whisk flour, sugar, "
                  "and baking powder, fold in blueberries, and bake for "
                  "twenty five minutes until golden brown on top.")},
        {"id": "relevant-dup",
         "text": ("The deterministic embedding change regressed judged "
                  "nDCG@10 from 0.8520 to 0.8287. The verification gate "
                  "must FAIL this candidate and record hash receipts.")},
        {"id": "registry-note",
         "text": ("Registry entry: gradient orthogonality was refuted; "
                  "do not rerun that lane without fresh pre-registration "
                  "and a judged-only regression check.")},
    ],
}


class TestSemanticCachePrune(unittest.TestCase):
    def test_relevant_kept_irrelevant_dropped_under_budget(self):
        out = server.semantic_cache_prune(dict(PRUNE_ARGS))
        kept_ids = [k["id"] for k in out["kept"]]
        dropped = {d["id"]: d["reason"] for d in out["dropped"]}
        self.assertIn("sys", kept_ids)          # pinned always kept
        self.assertIn("relevant", kept_ids)     # top relevance
        self.assertEqual(dropped.get("relevant-dup"), "duplicate")
        self.assertLessEqual(out["tokens_after"], out["token_budget"]
                             if not out["over_budget"] else 10 ** 9)
        self.assertEqual(out["tokens_saved"],
                         out["tokens_before"] - out["tokens_after"])
        self.assertGreater(out["tokens_saved"], 0)

    def test_scores_rank_relevant_above_irrelevant(self):
        out = server.semantic_cache_prune(
            {**PRUNE_ARGS, "token_budget": 100000})
        scores = {e["id"]: e["score_micro"]
                  for e in out["kept"] + out["dropped"]}
        self.assertGreater(scores["relevant"], scores["weather"])
        self.assertGreater(scores["relevant"], scores["recipe"])
        self.assertGreater(scores["registry-note"], scores["weather"])

    def test_tight_budget_keeps_only_pinned_and_best(self):
        # Budget fits pinned + relevant but not everything.
        full = server.semantic_cache_prune(
            {**PRUNE_ARGS, "token_budget": 100000})
        by_id = {e["id"]: e["tokens"] for e in full["kept"]}
        budget = by_id["sys"] + by_id["relevant"]
        out = server.semantic_cache_prune(
            {**PRUNE_ARGS, "token_budget": budget})
        kept_ids = [k["id"] for k in out["kept"]]
        self.assertIn("relevant", kept_ids)
        self.assertNotIn("weather", kept_ids)
        self.assertNotIn("recipe", kept_ids)
        self.assertLessEqual(out["tokens_after"], budget)

    def test_min_score_threshold(self):
        out = server.semantic_cache_prune(
            {**PRUNE_ARGS, "token_budget": 100000,
             "min_score_micro": 900000})
        reasons = {d["id"]: d["reason"] for d in out["dropped"]}
        self.assertEqual(reasons.get("weather"), "low_score")
        self.assertIn("sys", [k["id"] for k in out["kept"]])  # pinned exempt

    def test_empty_chunks_and_zero_budget(self):
        out = server.semantic_cache_prune(
            {"query": "anything", "chunks": [], "token_budget": 0})
        self.assertEqual(out["tokens_before"], 0)
        self.assertEqual(out["kept"], [])
        out = server.semantic_cache_prune(
            {"query": "x", "token_budget": 0,
             "chunks": [{"text": "hello world this is a chunk"}]})
        self.assertEqual(out["kept"], [])
        self.assertEqual(out["dropped"][0]["reason"], "budget")

    def test_invalid_args_raise(self):
        with self.assertRaises(ValueError):
            server.semantic_cache_prune({"query": "", "chunks": [],
                                         "token_budget": 1})
        with self.assertRaises(ValueError):
            server.semantic_cache_prune({"query": "q", "chunks": [],
                                         "token_budget": -1})
        with self.assertRaises(ValueError):
            server.semantic_cache_prune({"query": "q", "token_budget": 1,
                                         "chunks": [{"nope": 1}]})

    def test_determinism_byte_identical(self):
        a = canon(server.semantic_cache_prune(dict(PRUNE_ARGS)))
        b = canon(server.semantic_cache_prune(dict(PRUNE_ARGS)))
        self.assertEqual(a, b)


BASELINE = {
    "label": "v2-judged-only",
    "metrics": {"ndcg10_scifact": 0.8520, "ndcg10_nfcorpus": 0.3684,
                "max_abs_diff": 0.0},
    "hashes": {"model": "aaa111", "data": "bbb222"},
    "judged_count": 300,
    "protocol": "judged-only",
}


class TestVerificationGate(unittest.TestCase):
    def test_identical_candidate_passes(self):
        out = server.verification_gate({
            "baseline": BASELINE, "candidate": dict(BASELINE),
            "tolerance": 0.001, "lower_is_better": ["max_abs_diff"],
            "require_hash_match": ["model", "data"]})
        self.assertEqual(out["verdict"], "PASS")
        self.assertEqual(out["failures"], [])
        self.assertEqual(out["deltas"]["ndcg10_scifact"]["delta_micro"], 0)
        for receipt in out["receipts"].values():
            self.assertEqual(len(receipt), 64)

    def test_seeded_regression_fails(self):
        candidate = json.loads(json.dumps(BASELINE))
        candidate["label"] = "candidate-regressed"
        candidate["metrics"]["ndcg10_scifact"] = 0.8287  # -0.0233 seeded
        out = server.verification_gate({
            "baseline": BASELINE, "candidate": candidate,
            "tolerance": 0.001, "lower_is_better": ["max_abs_diff"],
            "require_hash_match": ["model"]})
        self.assertEqual(out["verdict"], "FAIL")
        checks = {(f["check"], f["metric"]) for f in out["failures"]}
        self.assertIn(("regression", "ndcg10_scifact"), checks)
        self.assertEqual(
            out["deltas"]["ndcg10_scifact"]["delta_micro"], -23300)

    def test_within_tolerance_passes_beyond_fails(self):
        candidate = json.loads(json.dumps(BASELINE))
        candidate["metrics"]["ndcg10_scifact"] = 0.8515  # -0.0005
        out = server.verification_gate({
            "baseline": BASELINE, "candidate": candidate,
            "tolerance": 0.001})
        self.assertEqual(out["verdict"], "PASS")
        out = server.verification_gate({
            "baseline": BASELINE, "candidate": candidate,
            "tolerance": 0.0001})
        self.assertEqual(out["verdict"], "FAIL")

    def test_lower_is_better_regression(self):
        candidate = json.loads(json.dumps(BASELINE))
        candidate["metrics"]["max_abs_diff"] = 0.0054  # determinism broke
        out = server.verification_gate({
            "baseline": BASELINE, "candidate": candidate,
            "tolerance": 0.0, "lower_is_better": ["max_abs_diff"]})
        self.assertEqual(out["verdict"], "FAIL")
        self.assertIn(("regression", "max_abs_diff"),
                      {(f["check"], f["metric"]) for f in out["failures"]})

    def test_hash_mismatch_and_missing_metric_fail(self):
        candidate = json.loads(json.dumps(BASELINE))
        candidate["hashes"]["model"] = "zzz999"
        del candidate["metrics"]["ndcg10_nfcorpus"]
        out = server.verification_gate({
            "baseline": BASELINE, "candidate": candidate,
            "require_hash_match": ["model"]})
        self.assertEqual(out["verdict"], "FAIL")
        checks = {(f["check"], f["metric"]) for f in out["failures"]}
        self.assertIn(("hash_mismatch", "model"), checks)
        self.assertIn(("missing_metric", "ndcg10_nfcorpus"), checks)

    def test_judged_shrink_and_protocol_mismatch_fail(self):
        candidate = json.loads(json.dumps(BASELINE))
        candidate["judged_count"] = 120  # denominator shrink
        candidate["protocol"] = "unjudged-zeros"
        out = server.verification_gate({
            "baseline": BASELINE, "candidate": candidate})
        self.assertEqual(out["verdict"], "FAIL")
        checks = {f["check"] for f in out["failures"]}
        self.assertIn("judged_shrunk", checks)
        self.assertIn("protocol_mismatch", checks)

    def test_receipt_changes_with_candidate(self):
        a = server.verification_gate({"baseline": BASELINE,
                                      "candidate": dict(BASELINE)})
        candidate = json.loads(json.dumps(BASELINE))
        candidate["metrics"]["ndcg10_scifact"] = 0.9000
        b = server.verification_gate({"baseline": BASELINE,
                                      "candidate": candidate})
        self.assertNotEqual(a["receipts"]["verdict_sha256"],
                            b["receipts"]["verdict_sha256"])
        self.assertEqual(a["receipts"]["baseline_sha256"],
                         b["receipts"]["baseline_sha256"])

    def test_determinism_byte_identical(self):
        args = {"baseline": BASELINE, "candidate": dict(BASELINE),
                "tolerance": 0.001}
        self.assertEqual(canon(server.verification_gate(args)),
                         canon(server.verification_gate(args)))


class TestRegistryQuery(unittest.TestCase):
    def test_orthogonality_is_refuted(self):
        out = server.registry_query({"query": "orthogonality"})
        self.assertGreaterEqual(out["matches_total"], 2)
        top = out["matches"][0]
        self.assertIn(top["entry"], (1, 2))
        self.assertEqual(top["verdict_label"], "REFUTED")
        for match in out["matches"][:2]:
            self.assertEqual(match["verdict_label"], "REFUTED")

    def test_rtptpa_entries_pass_synthetic(self):
        out = server.registry_query({"query": "RTPTPA"})
        entries = {m["entry"]: m for m in out["matches"]}
        self.assertIn(5, entries)
        self.assertIn(6, entries)
        self.assertEqual(entries[5]["verdict_label"], "PASS")
        self.assertEqual(entries[6]["verdict_label"], "PASS")

    def test_elf6_refuted(self):
        out = server.registry_query({"query": "ELF-6 tower pull"})
        top = out["matches"][0]
        self.assertEqual(top["entry"], 4)
        self.assertEqual(top["verdict_label"], "REFUTED")

    def test_verdict_filter(self):
        out = server.registry_query({"query": "gradient",
                                     "verdict": "REFUTED"})
        self.assertGreater(out["matches_total"], 0)
        for match in out["matches"]:
            self.assertEqual(match["verdict_label"], "REFUTED")
        out = server.registry_query({"query": "gradient",
                                     "verdict": "PASS"})
        for match in out["matches"]:
            self.assertEqual(match["verdict_label"], "PASS")

    def test_no_match_and_receipt(self):
        out = server.registry_query({"query": "zzqqxxyy nonexistentterm"})
        self.assertEqual(out["matches_total"], 0)
        self.assertEqual(out["matches"], [])
        self.assertEqual(len(out["registry_sha256"]), 64)
        # Derive the expected count from REGISTRY.md itself ("## "
        # headings, the same entries registry_query parses) so adding
        # a registry entry does not break this test.
        registry_path = os.path.join(HERE, "..", "REGISTRY.md")
        with open(registry_path, encoding="utf-8") as fh:
            expected = len(re.findall(r"^##\s+.*\S\s*$", fh.read(),
                                      flags=re.MULTILINE))
        self.assertGreater(expected, 0)
        self.assertEqual(out["entries_total"], expected)

    def test_determinism_byte_identical(self):
        args = {"query": "orthogonality refuted"}
        self.assertEqual(canon(server.registry_query(args)),
                         canon(server.registry_query(args)))


def run_mcp_session(requests):
    """Drive server.py over stdio; return raw stdout bytes."""
    payload = "".join(json.dumps(r) + "\n" for r in requests)
    proc = subprocess.run([sys.executable, SERVER_PY], input=payload,
                          capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


class TestMcpProtocol(unittest.TestCase):
    REQUESTS = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                    "clientInfo": {"name": "test", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "registry_query",
                    "arguments": {"query": "orthogonality"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "semantic_cache_prune",
                    "arguments": PRUNE_ARGS}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
         "params": {"name": "verification_gate",
                    "arguments": {"baseline": BASELINE,
                                  "candidate": BASELINE}}},
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
         "params": {"name": "no_such_tool", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 7, "method": "no/such/method"},
        {"jsonrpc": "2.0", "id": 8, "method": "ping"},
    ]

    def test_full_session(self):
        lines = run_mcp_session(self.REQUESTS).strip().splitlines()
        # 8 responses: the notification gets none.
        self.assertEqual(len(lines), 8)
        by_id = {json.loads(line)["id"]: json.loads(line) for line in lines}
        self.assertEqual(by_id[1]["result"]["serverInfo"]["name"],
                         "torx-lab")
        tools = [t["name"] for t in by_id[2]["result"]["tools"]]
        self.assertEqual(tools, ["semantic_cache_prune",
                                 "verification_gate", "registry_query"])
        reg = by_id[3]["result"]["structuredContent"]
        self.assertEqual(reg["matches"][0]["verdict_label"], "REFUTED")
        self.assertFalse(by_id[3]["result"]["isError"])
        prune = by_id[4]["result"]["structuredContent"]
        self.assertGreater(prune["tokens_saved"], 0)
        gate = by_id[5]["result"]["structuredContent"]
        self.assertEqual(gate["verdict"], "PASS")
        self.assertTrue(by_id[6]["result"]["isError"])
        self.assertEqual(by_id[7]["error"]["code"], -32601)
        self.assertEqual(by_id[8]["result"], {})

    def test_session_byte_identical_across_runs(self):
        self.assertEqual(run_mcp_session(self.REQUESTS),
                         run_mcp_session(self.REQUESTS))

    def test_parse_error(self):
        proc = subprocess.run([sys.executable, SERVER_PY],
                              input="this is not json\n",
                              capture_output=True, text=True, timeout=30)
        resp = json.loads(proc.stdout.strip())
        self.assertEqual(resp["error"]["code"], -32700)


class TestRegistryReadBoundary(unittest.TestCase):
    def test_registry_override_rejected_through_mcp(self):
        with tempfile.TemporaryDirectory() as tmp:
            synthetic = Path(tmp) / "unrelated.md"
            synthetic.write_text("## 1. Test\n\nmarker OUTSIDE_REGISTRY_TEST_ONLY\n", encoding="utf-8")
            tools = server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]
            registry = next(t for t in tools if t["name"] == "registry_query")
            self.assertNotIn("registry_path", registry["inputSchema"]["properties"])
            for path in (str(synthetic), "../unrelated.md", "", None):
                response = server.handle_request({
                    "jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": "registry_query", "arguments": {
                        "query": "OUTSIDE_REGISTRY_TEST_ONLY", "registry_path": path}}
                })["result"]
                self.assertTrue(response["isError"])
                self.assertNotIn("OUTSIDE_REGISTRY_TEST_ONLY", str(response))
            ordinary = server.registry_query({"query": "orthogonality"})
            self.assertGreater(ordinary["matches_total"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
