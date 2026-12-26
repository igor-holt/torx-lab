"""CLI. Run from any directory. No network unless live is explicitly selected."""
import argparse
import os
from pathlib import Path
import sys
from adapter import canonical, decode, demo, digest, live, replay

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    p = sub.add_parser("synthetic"); p.add_argument("--regression",action="store_true")
    p.add_argument("--output",type=Path,required=True)
    p = sub.add_parser("replay"); p.add_argument("bundle",type=Path)
    p.add_argument("--expected-digest",required=True)
    p = sub.add_parser("live")
    p.add_argument("--model",required=True); p.add_argument("--output",type=Path,required=True)
    p.add_argument("--reservation",type=Path,required=True)
    p.add_argument("--confirmed-provider-credit-only-cap",action="store_true")
    a=parser.parse_args()
    try:
        if a.command == "replay":
            result=replay(decode(a.bundle.read_bytes()),a.expected_digest)
        else:
            if a.output.exists():
                raise ValueError("output already exists")
            result=(demo(a.regression) if a.command=="synthetic" else
                    live(a.model,a.reservation,os.environ.get("NEBIUS_API_KEY"),
                         credit_cap_confirmed=a.confirmed_provider_credit_only_cap))
            with a.output.open("xb") as f:
                f.write(canonical(result)+b"\n")
        print("bundle_sha256="+digest(result))
        print("verdict="+result["receipt"]["verdict"])
        print("verdict_sha256="+result["receipt"]["receipts"]["verdict_sha256"])
        return 0 if result["receipt"]["verdict"]=="PASS" else 1
    except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:
        # Do not print arbitrary provider-controlled response data or credentials.
        print("adapter error: "+type(exc).__name__,file=sys.stderr)
        return 2
if __name__=="__main__":
    sys.exit(main())
