# Lab 1 implementation plan

The official assignment screenshot and Session 1 slide 80 agree on five deliverables. The screenshot also requires a separate commit per item and a public GitHub link at submission.

## GitHub review process

1. Work on `main` and keep the repository private until public release is explicitly approved. Track the four project documents (README.md, AGENTS.md, PLAN.md, STATUS.md), .gitignore, source, synthetic datasets, tests and sanitized execution evidence.
2. Update STATUS.md before each phase commit. Inspect staged content and metadata for public disclosure. Never commit reference materials, secrets, API credentials, real personal information or private paths. Later deletion leaves earlier commits intact.
3. Commit and push each completed approved phase separately, preserving five assignment commits. Before each push, verify the destination and inspect remote refs. Create `main` only on an empty remote. Otherwise fetch and verify that remote `main` is an ancestor of HEAD for a fast-forward. Stop on divergence. Never force-push, squash or rewrite history without explicit approval.
4. Verify remote `main` matches HEAD. Report the SHA, files, verification results and push status. Stop for external review until the next phase is explicitly approved.

## Domain and data

The original [Stellia](https://github.com/Kh4nq/stellia) checkout at `dda6d0e` provides the following evidence under `lib/features/`.

- `event/stellia_event.dart` defines fictional event `stellia-20261219`, *Hẹn giữa những vì sao*, at Stellia Arena, Ho Chi Minh City, 19 December 2026 at 19:00 local time.
- `seating/data/venue.dart` defines standing Orbit, VIP Lunar and standard Star. `booking/booking.dart` distinguishes quantity-based admission from numbered seats. A booking has an ID, timestamp and tickets, with a computed total. `booking/booking_repository.dart` saves bookings locally.
- For Lab 1, map booking ID to `order_id`. Invent demo IDs, phone strings, order statuses and remaining category counts. Keep one event and static counts. Availability cannot establish seat adjacency or reserve tickets.

## Approved design

Use a small Python package `helpdesk/` with `schemas.py`, `classifier.py`, `llm.py`, `fake.py`, `tools.py`, `agent.py` and `cli.py`. Keep fixtures in `data/orders.json` and `data/inventory.json`, tests in `tests/`, dependencies in `requirements.txt` and submission output in `runs/buoi1.txt`.

1. The CLI passes one question to the classifier. Request structured JSON and validate with Pydantic v2. Always include `order_id` and `phone`. Use JSON `null` (Python `None`) for each identifier absent from the question. Never fabricate identifiers. Preserve phone numbers as strings, including leading zeros. Allow one correction after invalid output, then report failure. Count preprocessing separately from the loop budget.
2. Provide the original question and validated fields as context. The LLM generates one reply per turn. The agent combines that model with a Python harness that manages history, tools and stopping. The model chooses the next action from observations. A fixed intent-to-tool switch would remove that choice.
3. Inject `chat(messages, json_schema=...)` for classification and `chat(messages, tools=...)` for loop turns. Use scripted replies offline. Explicit live mode uses an OpenAI-compatible HTTPS endpoint configured through `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`. Verify strict JSON Schema and Function Calling support separately. Never silently switch modes.
4. Reject empty replies and batches over four calls. Preserve the assistant's calls in history. Validate each decoded call, execute it and append the result with its call ID. Give observations back to the model as data within this query. When the model finishes, allow only lookup lines supported by observations, summarizing the actual facts if needed. Use fixed clarification and limitation messages.
5. Count each loop model turn as one step, including the final reply. The default budget is six turns. Count calls by name and sorted JSON arguments across the run. Apply `normalize_category` before counting inventory calls so aliases share the same limit. Preserve exact order identifiers and verify both against the original question before dispatch. Block the third identical call before execution, even if its ID changes. Report budget, repetition or provider failure explicitly. Never claim success on an incomplete run.

### Tool contracts and boundaries

- Ask the model to wait for prerequisite observations while permitting independent calls in one turn. This instruction cannot guarantee ordering. Verify conditional behavior from actual tool turns and history.
- `lookup_order(order_id, phone)` requires both synthetic strings for a match. Ask for missing values. Return minimal status or a generic no-match result. This pairing is a demo convention, without real authentication.
- `lookup_inventory(category)` accepts `standing`, `vip` or `standard` for the single event. Map display names to these categories. Ask which category if unclear. Return the remaining count, distinguishing zero from an unknown category.
- Only execute these two functions. Reject invalid arguments, unknown tools and guessed identifiers. Ground factual lookup answers in observations. For refunds, ticket or QR issues, event questions and unrelated requests, state limitations without inventing policies, facts or completed actions.

## Five implementation commits

Demo paths below are relative to `.references/demo_agentic_engineering/`. Check each phase against the corresponding screenshot item and update STATUS.md in the same commit.

### 01 · Describe the business

Review the Phase 00 README draft against Stellia's event, venue and booking models. Finalize the five examples and scope. Check the link, count five distinct requests and verify that only two promise lookups. Include reviewed setup files with this first requirement to preserve five commits.

`docs: describe Stellia and five customer request types`

### 02 · Classify requests

Use `session1/s1_01_structured_output.py` and `common/llm.py` for the schema, minimal model interface and validation tests. Define `intent` as one of `order_status`, `availability`, `refund`, `ticket_issue`, `event_info`, `other`. Require keys `order_id` and `phone`, allowing null. Verify with offline pytest that valid labels and leading zeros survive, missing keys and unknown labels fail, and retries terminate.

`feat: validate helpdesk intent and identifiers with Pydantic`

### 03 · Read synthetic orders and inventory

Follow `session1/s1_02_function_calling.py` for tool schemas and dispatch. Create the two JSON files and lookup functions above. Run pytest for matches, mismatches, unknown categories, sold-out inventory and invalid inputs. Verify fixture bytes remain unchanged.

`feat: add read-only JSON order and inventory lookups`

### 04 · Run the agent

Use `session1/s1_03_agent_loop.py`, `session1/s1_04_stop_conditions.py` and `common/llm.py`. Connect CLI, model modes, history, validation and stop checks. Trace mode, steps, actions, safe observations and stop reason. Test final answers with and without calls, observation-dependent choices, clarification, unsupported requests, unknown tools, reordered duplicate arguments and budget exhaustion. Run offline pytest and a CLI smoke test. Verify the real adapter with stubbed responses and report live verification separately.

`feat: implement model-driven CLI loop with step and repeat limits`

### 05 · Capture three executions

Follow screenshot item 5 and the trace examples in s1_03 and s1_04. Run the CLI for a booking match, category availability and an unsupported refund. Capture actual output in `runs/buoi1.txt` using synthetic inputs only. Document setup and reproduction in README. Run the full offline suite, check all three traces against fixture values and stop reasons, inspect for leaks and review the five-commit history before submission.

`docs: record three Lab 1 helpdesk runs and reproduction steps`

## Review decisions

The approved live runs used OpenRouter with `openai/gpt-4o-mini`. Keep three official traces in `runs/buoi1.txt`. The reviewer accepted TC02 batching as an experimental limitation. The supplementary reverse-order check is documented in README. Retain parallel call support and require approval for further paid runs or external transfers.

Excluded from Lab 1 are Flutter integration, writes, payment or refund processing, QR issuance, databases, persistent memory, web UI, retrieval, MCP, agent frameworks and multi-agent orchestration. The group project is separate.
