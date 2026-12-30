# Baseline validation

Environment: Linux, Python 3.12.16, FastAPI 0.141.1, Uvicorn 0.52.1, SQLite from Python standard library, Node 24.24.0.

Passed: 11 unittest cases (synthetic repeatability, mapping, repeat runs, rollback on injected failure, stale detection, invalid input, duplicate/sign checking, CSV roundtrip, effective-date projection, pagination, HTTP API). JavaScript syntax checked with Node. No full dependency installation from a fresh machine was performed.

10,000-policy benchmark with seed 2026 in a temporary directory:
- 10,000 policies, 14,932 amendments, 19,569 transactions.
- Generation and validation/import: 0.956 s.
- Snapshot migration including summary: 0.922 s.
- All four count / net-amount controls agree; source and target net amounts 482,339,000 minor units.
This is one wall-clock measurement in this environment, not a hardware-independent performance guarantee or a semantic verification.

Browser smoke test: **blocked**. Playwright is present but the installed /usr/bin/chromium wrapper references a missing Chromium executable. The UI was not visually inspected or exercised end-to-end. The smoke script is included for a machine with working Chromium. Runtime HTTP/API tests passed. No assertion of visual or full browser correctness.

An independent equivalence prover is intentionally NOT implemented. A ledger sum and identical counts are insufficient evidence of semantic correctness. Use no real insurance data in this prototype.
