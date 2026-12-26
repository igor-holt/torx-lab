"""TORX Token Factory adapter. Offline by default; no external dependencies."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

UPSTREAM_COMMIT = "b8ef09e57d8ed4174aba32c8319cda56b5144fdc"
ROOT = Path(__file__).resolve().parents[2]
SERVER = ROOT / "plugin/server.py"
CLI = ROOT / "verification-gate/github-action/gate_cli.py"
HOST = "api.tokenfactory.nebius.com"
ENDPOINT = "/v1/chat/completions"
MAX_RESPONSE = 65536
MAX_TOKENS = 64
CASES = (
    ("a", "Return the letter A.", "A"),
    ("b", "Return the letter B.", "B"),
)
PROTOCOL = {
    "name": "torx-nebius-exact-match-v1",
    "scoring": "exact string equality, all cases, invalid response aborts",
    "system": 'Return only a JSON object with one string field named "answer".',
    "temperature": 0, "max_tokens": MAX_TOKENS, "stream": False,
    "tolerance": 0, "required_hashes": ["protocol_descriptor", "qrels"],
}
SYNTHETIC = "synthetic-reference"
PINNED = {
    SERVER: "d42a649acf6e4efb3915215477f19f8c99707a1c46781a69c223286e8a653475",
    CLI: "6abc8e493af21adccf41657214dda8a04341abffb2935b31f2e991ad94c1edc0",
}

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out

def reject_constant(value):
    raise ValueError("nonfinite JSON constant")

def decode(raw):
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=reject_constant)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def request(model, case):
    require(isinstance(model, str) and 0 < len(model) <= 128 and
            all(c.isascii() and (c.isalnum() or c in "/-_.:") for c in model),
            "invalid model")
    return {"model": model, "messages": [
        {"role": "system", "content": PROTOCOL["system"]},
        {"role": "user", "content": case[1]}],
        "temperature": 0, "max_tokens": MAX_TOKENS, "stream": False}

def fixture(model, answer):
    return {"model": model, "choices": [{"finish_reason": "stop",
        "message": {"role": "assistant", "content": canonical({"answer": answer}).decode()}}]}

def capture(mode, model, responses):
    require(mode in ("synthetic", "live-request"), "invalid capture mode")
    require(type(responses) is list and len(responses) == len(CASES), "incomplete responses")
    require(mode != "live-request" or model != SYNTHETIC, "synthetic model in live capture")
    return {"schema": "torx-nebius-capture-v1", "mode": mode,
            "model": model, "requests": [request(model, c) for c in CASES],
            "responses": responses}

def extract(response, model):
    require(isinstance(response, dict) and response.get("model") == model,
            "response model mismatch")
    choices = response.get("choices")
    require(type(choices) is list and len(choices) == 1, "expected exactly one choice")
    choice = choices[0]
    require(isinstance(choice, dict) and choice.get("finish_reason") == "stop", "incomplete response")
    msg = choice.get("message")
    require(isinstance(msg, dict) and msg.get("role") == "assistant"
            and not msg.get("tool_calls") and not msg.get("function_call")
            and not msg.get("refusal"), "unexpected assistant message")
    content = msg.get("content")
    require(isinstance(content, str) and len(content.encode("utf-8")) <= 16384, "invalid content")
    ans = decode(content)
    require(type(ans) is dict and set(ans) == {"answer"} and
            isinstance(ans["answer"], str), "invalid answer schema")
    return ans["answer"]

def validate_usage(response):
    usage = response.get("usage")
    require(type(usage) is dict and all(type(usage.get(k)) is int and usage[k] >= 0
            for k in ("prompt_tokens","completion_tokens","total_tokens")) and
            usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"]
            and usage["completion_tokens"] <= MAX_TOKENS, "missing or inconsistent provider usage")

def evaluate(evidence):
    require(type(evidence) is dict and set(evidence) ==
            {"schema","mode","model","requests","responses"}, "invalid capture schema")
    rebuilt = capture(evidence["mode"], evidence["model"], evidence["responses"])
    require(canonical(rebuilt) == canonical(evidence), "capture request mismatch")
    if evidence["mode"] == "live-request":
        for response in evidence["responses"]:
            require(isinstance(response, dict), "invalid provider response")
            validate_usage(response)
    score = sum(extract(r, evidence["model"]) == c[2]
                for c, r in zip(CASES, evidence["responses"]))
    return {"metrics": {"exact_match": score / len(CASES)},
            "judged_count": len(CASES), "protocol": PROTOCOL["name"],
            "hashes": {"protocol_descriptor": digest(PROTOCOL),
                       "qrels": digest(CASES), "evidence": digest(evidence)}}

def verify_pins():
    for path, expected in PINNED.items():
        require(hashlib.sha256(path.read_bytes()).hexdigest() == expected,
                "upstream source pin mismatch: " + path.name)

def gate(baseline, candidate):
    verify_pins()
    with tempfile.TemporaryDirectory() as temp:
        b, c = Path(temp)/"baseline.json", Path(temp)/"candidate.json"
        b.write_bytes(canonical(baseline)); c.write_bytes(canonical(candidate))
        result = subprocess.run([sys.executable, "-I", str(CLI),
            "--server", str(SERVER), "--baseline", str(b), "--candidate", str(c),
            "--tolerance", "0", "--require-hash-match", "protocol_descriptor,qrels"],
            capture_output=True, timeout=10, check=False)
        require(result.returncode in (0,1), "upstream gate error")
        receipt = decode(result.stdout)
        require(receipt["verdict"] == ("PASS" if result.returncode == 0 else "FAIL"),
                "inconsistent gate exit")
        return receipt

def bundle(baseline_evidence, candidate_evidence):
    baseline, candidate = evaluate(baseline_evidence), evaluate(candidate_evidence)
    return {"schema":"torx-nebius-bundle-v1", "upstream_commit":UPSTREAM_COMMIT,
            "baseline_evidence":baseline_evidence, "candidate_evidence":candidate_evidence,
            "baseline":baseline, "candidate":candidate,
            "receipt":gate(baseline,candidate)}

def replay(saved, expected_digest=None):
    require(type(saved) is dict, "invalid bundle")
    if expected_digest is not None:
        require(digest(saved) == expected_digest, "trusted digest mismatch")
    rebuilt = bundle(saved["baseline_evidence"], saved["candidate_evidence"])
    require(canonical(saved) == canonical(rebuilt), "bundle replay mismatch")
    return rebuilt

def demo(regression=False):
    b = capture("synthetic", SYNTHETIC, [fixture(SYNTHETIC,c[2]) for c in CASES])
    c = capture("synthetic", SYNTHETIC, [fixture(SYNTHETIC,"X" if regression and i == 1 else case[2])
                                          for i,case in enumerate(CASES)])
    return bundle(b,c)

def direct_call(model, case, api_key, connection_factory=http.client.HTTPSConnection):
    """One fixed request. No redirect, retry, tool, proxy or arbitrary URL."""
    require(isinstance(api_key,str) and bool(api_key) and "\r" not in api_key and "\n" not in api_key,
            "missing/invalid API key")
    conn = connection_factory(HOST, timeout=20)
    try:
        conn.request("POST", ENDPOINT, body=canonical(request(model,case)),
                     headers={"Authorization": "Bearer " + api_key,
                              "Content-Type":"application/json","Accept":"application/json"})
        response = conn.getresponse()
        require(response.status == 200, "provider returned non-200 status")
        body = response.read(MAX_RESPONSE+1)
        require(len(body) <= MAX_RESPONSE, "provider response too large")
        parsed = decode(body)
        extract(parsed,model)
        validate_usage(parsed)
        return parsed
    finally:
        conn.close()

def live(model, reservation_file, api_key, *, credit_cap_confirmed=False, call=direct_call):
    """Operator must first confirm a provider-side <= $1 credit-only cap.

    One-shot reservation prevents accidental retries with this path. It is not
    an account-wide spending limit. No live call without explicit confirmation.
    """
    verify_pins()
    require(credit_cap_confirmed is True, "provider credit-only cap not confirmed")
    require(api_key, "missing NEBIUS_API_KEY")
    require(model != SYNTHETIC, "synthetic model not permitted in live mode")
    # Validate before creating the one-shot reservation. No reopening or retries.
    for c in CASES:
        request(model,c)
    with open(reservation_file, "x", encoding="utf-8") as f:
        f.write("Reserved for at most two requests. Never retry automatically.\n")
    baseline = capture("synthetic", SYNTHETIC, [fixture(SYNTHETIC,c[2]) for c in CASES])
    responses=[]
    for c in CASES:
        responses.append(call(model,c,api_key))
    return bundle(baseline,capture("live-request",model,responses))
