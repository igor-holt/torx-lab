"""Synthetic responses and fake HTTP transport; never contacts provider."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from adapter import (CASES, HOST, ENDPOINT, MAX_RESPONSE, SYNTHETIC,
                     canonical, capture, demo, digest, evaluate, fixture,
                     direct_call, gate, live, replay, verify_pins)

MODEL="test-model"
def responses():
    return [fixture(MODEL,c[2]) for c in CASES]

class FakeResponse:
    status=200
    def __init__(self, body): self.body=body
    def read(self,n): return self.body[:n]
class FakeConnection:
    def __init__(self, host, timeout):
        self.host=host; self.timeout=timeout; self.closed=False
        self.response=fixture(MODEL,"A")
        self.response["usage"]={"prompt_tokens":15,"completion_tokens":5,"total_tokens":20}
    def request(self, method, endpoint, body, headers):
        self.method=method; self.endpoint=endpoint; self.body=body; self.headers=headers
    def getresponse(self): return FakeResponse(canonical(self.response))
    def close(self): self.closed=True

class Tests(unittest.TestCase):
    def test_pin(self): verify_pins()
    def test_pass(self):
        self.assertEqual(demo()["receipt"]["verdict"],"PASS")
    def test_fail(self):
        r=demo(True)["receipt"]
        self.assertEqual(r["verdict"],"FAIL")
        self.assertEqual(r["deltas"]["exact_match"]["delta_micro"],-500000)
    def test_repeat(self):
        for flag in (True,False): self.assertEqual(canonical(demo(flag)),canonical(demo(flag)))
    def test_replay_pass(self):
        b=demo(); self.assertEqual(canonical(replay(b,digest(b))),canonical(b))
    def test_replay_fail(self):
        b=demo(True); self.assertEqual(canonical(replay(b,digest(b))),canonical(b))
    def test_tamper_capture(self):
        b=demo(); b["candidate_evidence"]["responses"][0]=fixture(SYNTHETIC,"X")
        with self.assertRaises(ValueError): replay(b)
    def test_tamper_receipt(self):
        b=demo(); b["receipt"]["verdict"]="FAIL"
        with self.assertRaises(ValueError): replay(b)
    def test_trusted_digest(self):
        with self.assertRaises(ValueError): replay(demo(True),digest(demo()))
    def test_denominator(self):
        b=demo()["baseline"]; c=deepcopy(b); c["judged_count"]=1
        self.assertIn("judged_shrunk",[x["check"] for x in gate(b,c)["failures"]])
    def test_hash_pin(self):
        b=demo()["baseline"]; c=deepcopy(b); c["hashes"]["qrels"]="0"*64
        self.assertIn("hash_mismatch",[x["check"] for x in gate(b,c)["failures"]])
    def test_protocol(self):
        b=demo()["baseline"]; c=deepcopy(b); c["protocol"]="other"
        self.assertIn("protocol_mismatch",[x["check"] for x in gate(b,c)["failures"]])
    def test_missing_response(self):
        with self.assertRaises(ValueError): capture("synthetic",MODEL,responses()[:1])
    def test_invalid_response(self):
        for content in ('{"answer":"A","answer":"X"}','{"answer":"A","allow":true}',
                        '{"answer":NaN}','not-json','["A"]'):
            with self.subTest(content=content):
                rs=responses(); rs[0]["choices"][0]["message"]["content"]=content
                with self.assertRaises(ValueError): evaluate(capture("synthetic",MODEL,rs))
    def test_wrong_model(self):
        rs=responses(); rs[0]["model"]="other"
        with self.assertRaises(ValueError): evaluate(capture("synthetic",MODEL,rs))
    def test_incomplete(self):
        rs=responses(); rs[0]["choices"][0]["finish_reason"]="length"
        with self.assertRaises(ValueError): evaluate(capture("synthetic",MODEL,rs))
    def test_tools(self):
        rs=responses(); rs[0]["choices"][0]["message"]["tool_calls"]=[{"id":"not-allowed"}]
        with self.assertRaises(ValueError): evaluate(capture("synthetic",MODEL,rs))
    def test_request_tamper(self):
        b=capture("synthetic",MODEL,responses()); b["requests"][0]["temperature"]=1
        with self.assertRaises(ValueError): evaluate(b)
    def test_direct_call(self):
        conn=FakeConnection(HOST,20)
        r=direct_call(MODEL,CASES[0],"fake-key",connection_factory=lambda host,timeout:conn)
        self.assertEqual(conn.method,"POST"); self.assertEqual(conn.endpoint,ENDPOINT)
        self.assertEqual(conn.headers["Authorization"],"Bearer fake-key")
        self.assertEqual(json.loads(conn.body)["max_tokens"],64)
        self.assertTrue(conn.closed); self.assertEqual(r["usage"]["total_tokens"],20)
    def test_direct_call_non200(self):
        conn=FakeConnection(HOST,20); response=FakeResponse(b"not JSON"); response.status=302
        conn.getresponse=lambda:response
        with self.assertRaises(ValueError): direct_call(MODEL,CASES[0],"fake-key",lambda *a,**k:conn)
        self.assertTrue(conn.closed)
    def test_direct_call_oversize(self):
        conn=FakeConnection(HOST,20); conn.getresponse=lambda:FakeResponse(b"x"*(MAX_RESPONSE+1))
        with self.assertRaises(ValueError): direct_call(MODEL,CASES[0],"fake-key",lambda *a,**k:conn)
    def test_live_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker=Path(tmp)/"reservation"
            with self.assertRaises(ValueError): live(MODEL,marker,"fake")
            self.assertFalse(marker.exists())
    def test_one_shot(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker=Path(tmp)/"reservation"; calls=[]
            def fake(model,c,key):
                calls.append(c[0]); r=fixture(model,c[2])
                r["usage"]={"prompt_tokens":15,"completion_tokens":5,"total_tokens":20}
                return r
            r=live(MODEL,marker,"fake",credit_cap_confirmed=True,call=fake)
            self.assertEqual(r["receipt"]["verdict"],"PASS")
            self.assertEqual(len(calls),2)
            with self.assertRaises(FileExistsError):
                live(MODEL,marker,"fake",credit_cap_confirmed=True,call=fake)
            self.assertEqual(len(calls),2)
    def test_live_usage_required(self):
        with self.assertRaises(ValueError): evaluate(capture("live-request",MODEL,responses()))
    def test_live_synthetic_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker=Path(tmp)/"reservation"
            with self.assertRaises(ValueError): live(SYNTHETIC,marker,"fake",credit_cap_confirmed=True)
            self.assertFalse(marker.exists())
    def test_abort_no_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls=[]
            def fake(*args): calls.append(1); raise OSError("network")
            marker=Path(tmp)/"reservation"
            with self.assertRaises(OSError): live(MODEL,marker,"fake",credit_cap_confirmed=True,call=fake)
            self.assertEqual(len(calls),1); self.assertTrue(marker.exists())

if __name__=="__main__": unittest.main()
