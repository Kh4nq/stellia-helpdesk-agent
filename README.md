# Stellia Agent Playground

**Extended learning edition** · [Official Lab 1 submission](https://github.com/Kh4nq/stellia-helpdesk-agent/tree/main) · [Lab 1 v1.0 release](https://github.com/Kh4nq/stellia-helpdesk-agent/releases/tag/lab1-v1.0)

This optional Streamlit interface builds on the five-commit submission for HCMUS Agentic Engineering Lab 1. It uses the same Python agent and fictional concert business as the original lab. The event and ticket categories come from [Stellia](https://github.com/Kh4nq/stellia), a Flutter ticket booking project.

Ask a question, then compare the customer reply with the tool calls, observations and original agent answer. The screenshot below shows an **offline** run. The scripted model checked Star first and requested Lunar on a later turn after finding no Star tickets.

![Vietnamese customer reply beside the Inspector with two offline inventory turns](playground/screenshots/inspector.png)

## Run locally

Use Python 3.10 or later. From a fresh PowerShell session, run

```powershell
git clone --branch feature/agent-playground https://github.com/Kh4nq/stellia-helpdesk-agent.git
Set-Location stellia-helpdesk-agent
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r playground/requirements.txt
.\.venv\Scripts\python.exe -m streamlit run playground/app.py --server.address 127.0.0.1 --server.port 8502
```

Open `http://127.0.0.1:8502`. Choose **Conditional lookup** and **Run agent**. Set the step budget to 1 and repeat to see the harness stop an incomplete run. Use Ctrl+C to stop the server. Restart after editing the code or environment file.

## What to explore

| View | Try it |
| --- | --- |
| Playground | Check `DEMO-01` with phone `00001`. Switch between Auto, Vietnamese and English to rerender the same result. |
| Agent Inspector | Select an earlier run and compare classification attempts, loop turns, validated arguments, observations, elapsed time and stop reason. Expand the raw trace to compare the original answer. |
| Data Explorer | Inspect six synthetic bookings, inventory and the two read-only tool schemas. |
| Test Center | Run one or all 12 deterministic scenarios, including invalid calls, repetition, turn limits and conditional lookups. Run the original regression suite separately. |

<details>
<summary>More application screenshots</summary>

![English customer reply and original VIP observation at 1024 pixels](playground/screenshots/english.png)

![Data Explorer with six fictional orders and static inventory](playground/screenshots/data.png)

![Test Center with twelve scenarios and the regression suite](playground/screenshots/tests.png)

</details>

## Agent and harness

1. **Classify.** Pydantic validates `intent`, `order_id` and `phone`. Absent identifiers are null. Validation permits one correction.
2. **Decide.** The model receives the original question, classification and both tool definitions. It can answer or propose up to four calls in a turn.
3. **Execute and observe.** The Python harness checks arguments and identifier grounding, executes allowed lookups and returns observations with matching call IDs. A batch contains proposals from the same turn. The default limit is six loop turns, excluding classification. A third equivalent call is blocked before execution.
4. **Present.** The Playground renders stop reasons and verified observations in the selected language without a second model. It maps standing to Orbit, VIP to Lunar and standard to Star. Auto uses Vietnamese characters and common phrases, with English as the fallback. Changing the language leaves the raw trace untouched.

## Tests

From the project root after installation, run

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
.\.venv\Scripts\python.exe -m pytest -q tests playground/tests
```

Verified offline with **97 original tests and 51 additional checks (148 total)**. The 12 scenarios are included in this coverage. Streamlit AppTest exercises the interface with offline or mocked responses. The in-app pytest action runs only the original suite with a 90-second timeout.

## Optional live mode

Offline mode needs no credentials. For an authorized live run, copy `.env.example` to an ignored `.env` and set `LLM_BASE_URL` to `https://openrouter.ai/api/v1`, `LLM_MODEL` to `openai/gpt-4o-mini` and `LLM_API_KEY` privately. Process variables take precedence. Never put credentials in the UI, a screenshot or Git. Use synthetic prompts only.

Select **Real · OpenRouter** and confirm each run. A run can consume up to the turn budget plus two classification calls. The Inspector shows model invocations. Live HTTP counts and quota are unavailable. Errors never trigger automatic offline execution.

## Limits and evidence

- The [three official live traces](runs/buoi1.txt) cover a confirmed booking, inventory and an unsupported refund. In TC02 the live model requested Star and Lunar **in the same turn**, even after an instruction to wait. In a supplementary Lunar-first run it unnecessarily requested Star too. The offline example illustrates a sequence that the prompt cannot guarantee.
- The agent has no conversational memory. Previous runs stay in the UI session only. The fake model recognizes a limited set of English and Vietnamese patterns. Language overrides change presentation only.
- Counts are static. Matching a booking and phone provides no real authentication. Observation checks cannot guarantee the model chose the intended category. The demo cannot reserve seats, process refunds, reissue QR codes or answer general event questions.
