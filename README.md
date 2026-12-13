# Stellia Helpdesk Agent

Stellia Helpdesk Agent is a standalone educational extension of [Stellia](https://github.com/Kh4nq/stellia), a Flutter concert ticket booking app. This individual project for Lab 1 of the HCMUS Agentic Engineering course explores how a Python agent can answer customer questions using two read-only tools.

Stellia is a fictional ticketing business. For its simulated concert *Hẹn giữa những vì sao* at Stellia Arena in Ho Chi Minh City, customers choose standing admission (Orbit) or numbered seats (Lunar VIP and Star standard), complete a simulated checkout and view digital tickets.

## Local Agent Playground

This optional Streamlit interface lives on `feature/agent-playground`. The [official Lab 1 submission](https://github.com/Kh4nq/stellia-helpdesk-agent/tree/main) stays on `main`. From the repository root, with Python 3.10+ and your preferred virtual environment active, run in PowerShell

```powershell
python -m pip install -r playground/requirements.txt
python -m streamlit run playground/app.py --server.address 127.0.0.1 --server.port 8501
```

Open [localhost](http://127.0.0.1:8501) and choose **Conditional lookup**, then **Run agent**. Stop the server with Ctrl+C. Restart after configuration or code changes. The project disables file watching and usage statistics.

Choose **Auto**, **Vietnamese** or **English** for customer replies. Auto uses Vietnamese characters and a few common unaccented phrases, defaulting to English for ambiguous text. Changing language rerenders existing results without a new model call. The deterministic renderer in `playground/responses.py` reads the stop reason, classification and verified observations. It maps categories to customer names and keeps the original agent answer and trace available in the Inspector.

- **Playground and Inspector** call `run_agent` once per submission through `playground/runtime.py`. The UI keeps previous results only in the current session. Pick a run to inspect its sanitized trace. Calls grouped under one model turn were proposed together. Separate turns alone cannot establish why a model made a decision.
- **Data Explorer** reads both JSON fixtures and the tool registry directly. No editing or reservations are available.
- **Test Center** runs one or all 12 deterministic cases in `playground/scenarios.py`. Scripted proposals exercise failure paths through the same harness. The real model batched the calls in TC02. **Run pytest** starts the original 97 tests in a separate process with a 90-second timeout. For full diagnostics and 51 additional checks run `python -m pytest -q tests playground/tests`.

Offline is the default. Use only synthetic data. For an authorized live run, configure the local environment as described below using `https://openrouter.ai/api/v1` and `openai/gpt-4o-mini`. Select **Real**, review the question and cost bound, then confirm once. Each run needs fresh confirmation. No automatic fallback or quota tracking is provided. The UI counts model invocations as classification attempts plus loop turns. The core does not expose live HTTP request counts. Measured time includes the agent run only.

## Common customer requests

| Request | Example | Handling |
| --- | --- | --- |
| Booking status | Has my booking DEMO-01 been confirmed? | Ask for the missing phone number, then check both identifiers against synthetic orders. |
| Ticket availability | Are there two Lunar VIP seats left? | Check the category count. |
| Refund | Can I get a refund for my Orbit ticket? | Explain that refunds are outside the demo. |
| Digital ticket or QR issue | Can you reissue my unreadable QR code? | Explain that the agent cannot access or replace tickets. |
| Event information | When does the concert start? | Explain that the agent has no event information service. |

## Run locally

Use Python 3.10+ from the repository root. Create a virtual environment with `python -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS/Linux. Then run

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m helpdesk.cli --trace "Check booking DEMO-01, phone 00001."
python -m helpdesk.cli --trace "Any Star or Lunar tickets left?"
python -m helpdesk.cli --budget 1 --trace "Any Orbit tickets left?"
```

The default offline model follows a deterministic script with limited English and Vietnamese patterns. It checks Lunar only if Star is sold out in the second example. The last command intentionally exhausts the budget and exits with code 1. Use `--help` for options.

The offline suite passed all 97 tests. See the [three live CLI traces](runs/buoi1.txt) for exact questions and results. To reproduce a case, pass its query to `python -m helpdesk.cli --real --trace` after configuring the provider below. Model decisions may vary.

Use only synthetic questions. Traces show the query, classification, attempts, loop turns, executed calls, observations, answer and stop reason. Masking is limited to common sensitive patterns and non-demo identifiers. Never put secrets or personal data in the CLI or shell history.

## How one run works

1. The classifier requests JSON with three required keys. Pydantic v2 checks the schema. Missing identifiers must be `null` (Python `None`). Invalid output gets one correction attempt.
2. The model receives the question, validated classification and both tool definitions. It can reply directly or request up to four calls per turn. Python validates the arguments, checks both booking identifiers against the original question and dispatches approved calls. Each observation goes back to the model with its call ID.
3. The loop allows six model turns by default, including the final answer. Classification is counted separately. The third identical call is blocked before execution, even within a batch. Aliases and reordered keys share a counter.
4. A reply without calls ends the loop. The harness checks lookup answer lines against observed facts and uses a concise factual summary if the wording differs. It uses fixed messages for clarification and unsupported requests. Clarification ends the run. Include all details in a new question.

## Read-only tools

The concert and ticket categories come from Stellia. Lab 1 adds six fictional bookings in [orders.json](data/orders.json) and a separate static snapshot in [inventory.json](data/inventory.json). All IDs, short phone strings, statuses and remaining counts are synthetic.

- `lookup_order(order_id, phone)` matches both strings exactly on one booking. It returns only the status on success. Unknown orders and incorrect phones both yield `no_match`. This is a demo lookup, not authentication.
- `lookup_inventory(category)` trims outer whitespace and ignores case. Orbit maps to `standing`, Lunar to `vip` and Star to `standard`. Zero means sold out. An unrecognized name yields `unknown_category`. Counts cannot establish adjacency or reserve seats.

Order IDs are case-sensitive. Phones must be contiguous ASCII digits including leading zeros. Exact token checks cannot prove ownership. Answer checks compare facts with observations. A model can still choose an irrelevant tool or the wrong category and accurately report that unrelated result. The demo has no connection to the Flutter app, live inventory, customer accounts or payments.

## Optional live capability check

OpenRouter accepted schema and tool requests with `openai/gpt-4o-mini`. Set `LLM_BASE_URL` (trusted HTTPS API root with version prefix), `LLM_MODEL` (exact provider model ID) and `LLM_API_KEY` in the process environment or copy `.env.example` to a private, ignored `.env` at the repository root. Never commit that file. Only `--real` loads it. Process settings take precedence. The client appends `/chat/completions`. Run only with permission to send synthetic data and use quota.

```sh
python -m helpdesk.cli --real --budget 2 --trace "Any Lunar tickets left?"
```

The example can consume up to four requests including classification. Errors never trigger an offline fallback. TC01 confirmed the booking. TC03 explained that refunds are unsupported without invoking a tool.

**Conditional lookup limitation.** In TC02 the model requested Star (0 left) and Lunar (3 left) in one turn. It did so again after an explicit instruction to wait for prerequisite observations. A supplementary query asked for Lunar first and Star only if Lunar had sold out. The model again requested both together. Lunar had three tickets, so the Star lookup was unnecessary. Prompt instructions cannot guarantee conditional ordering.
