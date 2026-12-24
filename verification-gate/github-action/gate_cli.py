#!/usr/bin/env python3
"""CLI wrapper around TORX verification_gate (plugin/server.py).

Baseline/candidate can each be supplied three ways:
  --baseline PATH            JSON file: full run object
                             {"label","metrics","hashes","judged_count",
                              "protocol"} or {"metrics": {...}} or a bare
                             metrics object {"ndcg10": 0.8520}
  --baseline-json JSON       same shapes, inline
  --baseline-metrics JSON    bare metrics object, inline
(and --candidate / --candidate-json / --candidate-metrics likewise)

Options:
  --tolerance FLOAT          allowed regression per metric (default 0)
  --lower-is-better a,b      metrics where an increase is a regression
  --require-hash-match a,b   hash names that must match in both runs
  --no-require-judged-not-shrunk
                             disable the judged_count denominator guard
  --output PATH              also write the receipt JSON to PATH
  --server PATH              path to plugin/server.py (default: searched
                             relative to this file: ./server.py,
                             ../plugin/server.py, ../../plugin/server.py;
                             or $TORX_SERVER_PY)

Output: receipt JSON on stdout (verdict, integer micro deltas, failures,
SHA-256 receipts). Exit codes: 0 = PASS, 1 = FAIL, 2 = usage/input error.
Stdlib only. Deterministic: same inputs -> byte-identical stdout.
"""

import argparse
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def find_server(explicit):
    candidates = []
    if explicit:
        candidates.append(explicit)
    if os.environ.get("TORX_SERVER_PY"):
        candidates.append(os.environ["TORX_SERVER_PY"])
    candidates += [
        os.path.join(HERE, "server.py"),
        os.path.normpath(os.path.join(HERE, "..", "plugin", "server.py")),
        os.path.normpath(os.path.join(HERE, "..", "..", "plugin",
                                      "server.py")),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    raise SystemExit(
        "error: plugin/server.py not found (searched: %s); pass --server "
        "or set TORX_SERVER_PY" % ", ".join(candidates))


def load_gate(server_path):
    spec = importlib.util.spec_from_file_location("torx_server",
                                                  server_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.verification_gate


def as_run(obj, what):
    """Normalize full run / {"metrics": ...} / bare metrics to a run."""
    if not isinstance(obj, dict):
        raise ValueError("%s must be a JSON object" % what)
    if "metrics" in obj:
        return obj
    if obj and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                   for v in obj.values()):
        return {"metrics": obj}
    raise ValueError(
        "%s: expected a run object with 'metrics' or a bare metrics "
        "object of numbers" % what)


def load_run(path, inline_json, inline_metrics, what):
    given = [x for x in (path, inline_json, inline_metrics) if x]
    if len(given) != 1:
        raise ValueError(
            "%s: supply exactly one of --%s PATH, --%s-json JSON, "
            "--%s-metrics JSON" % (what, what, what, what))
    if path:
        with open(path, "r", encoding="utf-8") as fh:
            return as_run(json.load(fh), what)
    if inline_json:
        return as_run(json.loads(inline_json), what)
    return {"metrics": json.loads(inline_metrics)}


def split_csv(value):
    return [item.strip() for item in (value or "").split(",")
            if item.strip()]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="TORX verification gate: deterministic PASS/FAIL "
                    "regression check (exit 1 on FAIL).")
    for side in ("baseline", "candidate"):
        parser.add_argument("--%s" % side, metavar="PATH",
                            help="%s JSON file" % side)
        parser.add_argument("--%s-json" % side, metavar="JSON",
                            help="%s run/metrics object, inline" % side)
        parser.add_argument("--%s-metrics" % side, metavar="JSON",
                            help="%s bare metrics object, inline" % side)
    parser.add_argument("--tolerance", type=float, default=0.0,
                        help="allowed regression per metric (default 0)")
    parser.add_argument("--lower-is-better", default="",
                        help="comma-separated metric names")
    parser.add_argument("--require-hash-match", default="",
                        help="comma-separated hash names")
    parser.add_argument("--no-require-judged-not-shrunk",
                        action="store_true",
                        help="disable judged_count denominator guard")
    parser.add_argument("--output", metavar="PATH",
                        help="also write receipt JSON to PATH")
    parser.add_argument("--server", metavar="PATH",
                        help="path to plugin/server.py")
    args = parser.parse_args(argv)

    try:
        baseline = load_run(args.baseline, args.baseline_json,
                            args.baseline_metrics, "baseline")
        candidate = load_run(args.candidate, args.candidate_json,
                             args.candidate_metrics, "candidate")
        gate = load_gate(find_server(args.server))
        result = gate({
            "baseline": baseline,
            "candidate": candidate,
            "tolerance": args.tolerance,
            "lower_is_better": split_csv(args.lower_is_better),
            "require_hash_match": split_csv(args.require_hash_match),
            "require_judged_not_shrunk":
                not args.no_require_judged_not_shrunk,
        })
    except (ValueError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    text = json.dumps(result, indent=2, sort_keys=True)
    print(text)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    sys.stdout.flush()
    print("verdict: %s" % result["verdict"], file=sys.stderr)
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
