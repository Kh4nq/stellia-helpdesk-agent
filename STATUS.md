# Project checkpoint · 2026-12-14

**Phase 06B complete on `feature/agent-playground`. Extended edition for external review.**

- Official public baseline is `9dbd036` on `main` with annotated tag `lab1-v1.0`. Preserve the five Lab 1 commits. Keep the optional extension separate.
- Optional Streamlit entry point is `playground/app.py`. See README for setup. All interactive runs and scenario checks use the existing agent. No core, fixture or submission trace edits.
- The bilingual renderer uses structured observations and stop reasons. Inspector retains the original answer, tool batches and raw trace. Auto defaults to English when uncertain. UI history is session-only.
- Passed 12 deterministic scenarios and 148 offline tests (97 Lab 1 and 51 extension checks). AppTest covered language overrides, unchanged traces, mocked live confirmation and error states. Local Chrome verified desktop layouts at 1440 and 1024 pixels.
- No live inference was used during this refinement. Remaining quota is unknown. Live HTTP counts are unavailable in the UI.

## Lab 1 baseline

- Finalized the README for requirement 1 with five customer requests and two planned lookups. Included setup documentation, ignore rules and the per-phase GitHub review process in the first assignment change.
- The screenshot requires five separate commits, three actual query outputs in `runs/buoi1.txt` and a public repository link. Deadline shown is 15 December 2026 at 00:00.
- Verified original Stellia at `dda6d0e` read-only. Orbit uses admission quantities, Lunar and Star use seats. Added six synthetic orders and a static three-category snapshot with Star sold out.
- Approved Python, Pydantic v2, CLI, pytest, one concert and two read-only JSON tools. Order lookup requires both ID and phone. Missing values become `None`. Preserve phone strings and never guess identifiers.
- Implemented the strict three-field classifier, exact identifier matching against the original input and one bounded correction. Token presence cannot establish intent accuracy or identifier ownership. Formatted phone numbers are outside the supported format.
- Implemented two read-only tools, function definitions and allowlisted dispatch with strict Pydantic argument checks. Order mismatches share one generic error. Category aliases normalize before lookup.
- Added a model-driven loop, offline demo, explicit real adapter, CLI and safe observation summaries. Six turns by default exclude classification. Allow four calls per turn and block the third identical valid call before execution, including normalized aliases within a batch.
- OpenRouter accepted schema requests and tool round trips. Phase 05 used 18 of 24 requests across both providers (4 earlier failures and 14 OpenRouter requests including reruns and the supplementary check).
- Three official real traces are in `runs/buoi1.txt`. TC01 confirmed DEMO-01. TC02 returned Star 0 and Lunar 3 in one batch. TC03 reported unsupported refunds without a tool call.
- The TC02 rerun and supplementary Lunar-first run both batched the lookups. Star was unnecessary in the latter. The reviewer accepted the TC02 limitation. Answer checks cannot ensure tool relevance, conditional ordering or provider-side schema enforcement.
- All 97 offline tests passed. Earlier runs remain in ignored local backups. Review the five commits and three traces before approving publication. Keep the repository private until explicit approval.
