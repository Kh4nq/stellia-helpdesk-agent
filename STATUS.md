# Project checkpoint · 2026-12-14

**Phase 03 complete. Awaiting external review before Phase 04.**

- Finalized the README for requirement 1 with five customer requests and two planned lookups. Included setup documentation, ignore rules and the per-phase GitHub review process in the first assignment change.
- The screenshot requires five separate commits, three actual query outputs in `runs/buoi1.txt` and a public repository link. Deadline shown is 15 December 2026 at 00:00.
- Verified original Stellia at `dda6d0e` read-only. Orbit uses admission quantities, Lunar and Star use seats. Added six synthetic orders and a static three-category snapshot with Star sold out.
- Approved Python, Pydantic v2, CLI, pytest, one concert and two read-only JSON tools. Order lookup requires both ID and phone. Missing values become `None`. Preserve phone strings and never guess identifiers.
- Implemented the strict three-field classifier, exact identifier matching against the original input and one bounded correction. Token presence cannot establish intent accuracy or identifier ownership. Formatted phone numbers are outside the supported format.
- Implemented two read-only tools, function definitions and allowlisted dispatch with strict Pydantic argument checks. Order mismatches share one generic error. Category aliases normalize before lookup.
- Offline verification via `python -m pytest -q` passed all 60 tests, including 28 tool tests. Verified unchanged fixture bytes from another working directory. Manual dispatch for Star returned standard with zero remaining. No live model calls.
- The provider, endpoint, model and support for strict JSON Schema and function calling remain unverified. Real runs require explicit configuration and approval. Prefer approved live traces in Phase 05.
- Commit 3 of 5 targets private `origin/main` after approved Phase 02 commit `71582f4`. Public release requires separate approval.
- After explicit Phase 04 approval, implement the CLI and model-driven loop. Check both proposed order identifiers against the original question before execution. Use `normalize_category` for repeat detection, block the third identical call and enforce the six-turn default.
