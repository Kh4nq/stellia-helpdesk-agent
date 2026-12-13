# Project checkpoint · 2026-12-14

**Phase 04 complete. Awaiting external review before Phase 05.**

- Finalized the README for requirement 1 with five customer requests and two planned lookups. Included setup documentation, ignore rules and the per-phase GitHub review process in the first assignment change.
- The screenshot requires five separate commits, three actual query outputs in `runs/buoi1.txt` and a public repository link. Deadline shown is 15 December 2026 at 00:00.
- Verified original Stellia at `dda6d0e` read-only. Orbit uses admission quantities, Lunar and Star use seats. Added six synthetic orders and a static three-category snapshot with Star sold out.
- Approved Python, Pydantic v2, CLI, pytest, one concert and two read-only JSON tools. Order lookup requires both ID and phone. Missing values become `None`. Preserve phone strings and never guess identifiers.
- Implemented the strict three-field classifier, exact identifier matching against the original input and one bounded correction. Token presence cannot establish intent accuracy or identifier ownership. Formatted phone numbers are outside the supported format.
- Implemented two read-only tools, function definitions and allowlisted dispatch with strict Pydantic argument checks. Order mismatches share one generic error. Category aliases normalize before lookup.
- Added a model-driven loop, offline demo, explicit real adapter, CLI and safe observation summaries. Six turns by default exclude classification. Allow four calls per turn and block the third identical valid call before execution, including normalized aliases within a batch.
- Offline verification via `python -m pytest -q` passed 94 tests including the prior 60. Mocked HTTPS verified classification, multiple function calls and correlated observations. CLI confirmed DEMO-01 in two turns, checked Star then Lunar in three, and exited 1 with `budget_exhausted` after one Orbit turn. No live model calls.
- The provider, endpoint, model and support for strict JSON Schema and function calling remain unverified. Real runs require explicit configuration and approval. Prefer approved live traces in Phase 05.
- Commit 4 of 5 targets private `origin/main` after approved Phase 03 commit `33f6308`. Public release requires separate approval.
- No submission file created. After Phase 05 approval, confirm execution mode and permission for live calls before capturing three synthetic queries. Review traces for disclosure before committing.
