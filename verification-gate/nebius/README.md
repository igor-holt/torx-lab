# TORX Verification Gate × Nebius Token Factory

**Hackathon integration preview — synthetic verification only until live testing is recorded.**

The direct Token Factory chat-completions adapter supplies deterministic exact-match metrics to the existing TORX verification gate. It does not ask the model to score itself, interpret the receipt as permission to execute actions, or treat hashes as provider signatures. Existing TORX code/receipt format is unchanged. The fixture is a deliberately small integration smoke test, not an accuracy benchmark.

## Run without network or credentials

Python 3.10+; standard library only. From a checkout containing this directory and the unchanged upstream gate:

```sh
cd verification-gate/nebius
python3 -m unittest -v
python3 demo.py synthetic --output pass.json
python3 demo.py synthetic --regression --output fail.json  # intentional exit 1
python3 demo.py replay pass.json --expected-digest 03551de315b7e8c62c9ce3bb99a3add02257dbdf3d9e4108b8b358bedb2a94d0
python3 demo.py replay fail.json --expected-digest a3df8c0d275597a331dfab21a1aa6056db449c4335b96844aaea2da675896e45  # intentional exit 1
```

| Case | Exact match | Verdict SHA-256 |
|---|---:|---|
| PASS | 2/2 | `9ab9aedc3241adfd92dc636753c5c48d7fc5190a7257808606c121e2e469e65c` |
| FAIL | 1/2 | `f7bf5e5875bff12a72af33f8ba84372e3117aa61b5baec32bed947cedc491f94` |

Each bundle contains baseline/candidate requests, responses, computed runs and the upstream receipt. Gate source files are SHA-256 checked against the bytes fetched at commit `b8ef09e57d8ed4174aba32c8319cda56b5144fdc`. The upstream CLI is called with zero tolerance and mandatory protocol_descriptor,qrels hash matches. The evidence digest is bound into each run, not required to equal the other run’s evidence digest. Replay regenerates both runs and the actual gate receipt; compare against an independently retained expected bundle digest. The digest does not authenticate the provider or prevent someone from replacing both artifact and trust anchor.

## Live test (operator-controlled; not run in this preview)

The official [Token Factory quickstart](https://docs.tokenfactory.nebius.com/quickstart) specifies the direct HTTPS API at `api.tokenfactory.nebius.com/v1/chat/completions`. Confirm an available model, price, sufficient existing credits, no paid auto-top-up, and a provider-side credit-only cap of at most USD 1 before using the live command. **Do not pass the confirmation flag absent those verified conditions.** The CLI cannot enforce a provider-account spending cap.

Set NEBIUS_API_KEY securely in the process environment (never in source, shell history, screenshots, or bundle). With the verified model ID in NEBIUS_MODEL, run:

```sh
python3 demo.py live --model "$NEBIUS_MODEL" --output live.json \
  --reservation live-attempt.lock --confirmed-provider-credit-only-cap
```

Two fixed public synthetic prompts, maximum 64 completion tokens per request, no streaming, no tools, no retries or redirects. The one-shot reservation is created before the first call and remains even on error. It only prevents reuse of that path; do not create another reservation to bypass the credit bound. A network failure may still have been billed. Verify actual usage from the provider dashboard before any follow-up. Capture labels distinguish simulated inputs from a direct-request execution path, but are not cryptographic provenance. Model responses may vary despite temperature zero; deterministic replay is for *fixed captured evidence*.

No live endpoint is needed for offline replay. The test suite injects a fake connection; the demo cannot accept arbitrary model-generated shell commands. Public judge access should use the local CLI, or a static read-only hosted replay of validated captures. Never expose a metered credential to public callers.

## Competition deliverables

The [official rules](https://nebiusaibuilderhackathon.devpost.com/rules) require actual direct runtime use of Nebius Token Factory and a significant update during the submission period. A public code repository with open-source license, run instructions, demo access, short description, and public YouTube demo (up to three minutes) are required. A local CLI can be judge-accessible via public repository and clear run instructions. Do not label synthetic capture as live. Finalize only after actual provider validation and evidence review. Deadline: March 11, 2027, noon PT / 3pm ET. Existing license remains MIT OR Apache-2.0.

## Limits

This is a regression verification receipt, not a general agent authorization mechanism, signed attestation or statistical significance test. The small synthetic benchmark is intentionally controlled. Independent architecture/runtime reproducibility beyond the tested Python environment is not established.
