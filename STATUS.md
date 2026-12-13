# Project checkpoint · 2026-12-14

**Phase 01 complete. Awaiting external review before Phase 02.**

- Finalized the README for requirement 1 with five customer requests and two planned lookups. Included setup documentation, ignore rules and the per-phase GitHub review process in the first assignment change.
- The screenshot requires five separate commits, three actual query outputs in `runs/buoi1.txt` and a public repository link. Deadline shown is 15 December 2026 at 00:00.
- Verified original Stellia at `dda6d0e` read-only. Orbit uses admission quantities, Lunar and Star use seats. Phone, status and remaining counts will be synthetic.
- Approved Python, Pydantic v2, CLI, pytest, one concert and two read-only JSON tools. Order lookup requires both ID and phone. Missing values become `None`. Preserve phone strings and never guess identifiers.
- The model chooses actions. Python executes validated calls, limits the loop to six model turns by default and blocks the third identical call before execution. Use a deterministic offline fake and OpenRouter for real runs.
- Commit 1 of 5 targets `main` on private GitHub repository `Kh4nq/stellia-helpdesk-agent`. Push each approved phase for review. Public release requires separate approval.
- Verified ignore behavior for references, environment files and caches. A sanitized environment example and the run artifact remain trackable. No application tests, datasets, sample runs or paid requests yet.
- No current blocker. After explicit Phase 02 approval, implement the intent schema and offline validation tests. For Phase 05, prefer real traces subject to model selection, API availability and approval.
