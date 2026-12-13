# Stellia Helpdesk Agent

Stellia Helpdesk Agent is a standalone educational extension of [Stellia](https://github.com/Kh4nq/stellia), a Flutter concert ticket booking app. This individual project for Lab 1 of the HCMUS Agentic Engineering course explores how a Python agent can answer customer questions using two read-only tools.

Stellia is a fictional ticketing business. For its simulated concert *Hẹn giữa những vì sao* at Stellia Arena in Ho Chi Minh City, customers choose standing admission (Orbit) or numbered seats (Lunar VIP and Star standard), complete a simulated checkout and view digital tickets.

## Common customer requests

| Request | Example | Planned handling |
| --- | --- | --- |
| Booking status | Has my booking DEMO-01 been confirmed? | Ask for the missing phone number, then check both identifiers against synthetic orders. |
| Ticket availability | Are there two Lunar VIP seats left? | Check the category count. |
| Refund | Can I get a refund for my Orbit ticket? | Explain that refunds are outside the demo. |
| Digital ticket or QR issue | Can you reissue my unreadable QR code? | Explain that the agent cannot access or replace tickets. |
| Event information | When does the concert start? | Explain that the agent has no event information service. |

## Scope and design

**Current status** — The Python classifier requests structured JSON and validates it with Pydantic v2. Offline tests use scripted replies. Live model compatibility is unverified. The lookup tools, agent loop and CLI are still planned.

**Planned for Lab 1:** Only booking status and ticket availability will have lookup tools. Both will read local synthetic JSON for one concert. The demo will have no connection to the Flutter app, live inventory, customer accounts or payments.

The model will choose whether to answer, ask for details or request a tool. Python will validate calls, return observations and enforce turn and repetition limits.

## Intent classification

With Python 3.10+ in a virtual environment, run `python -m pip install -r requirements.txt` and `python -m pytest -q`. Tests require no API key or network access.

`classify(question, chat)` requires all three keys. Missing identifiers are JSON `null` (Python `None`). The classifier checks exact, case-sensitive tokens in the original question. Order IDs allow ASCII letters and digits with internal hyphens. Phones must be contiguous ASCII digits. No trimming, regrouping or country-code conversion is applied. A token match cannot prove what the token means. Invalid output gets one correction attempt before `ClassificationError`.

For an approved live run, pass `helpdesk.llm.chat` explicitly. Set `LLM_BASE_URL` (HTTPS API root including any version prefix), `LLM_API_KEY` and `LLM_MODEL` in the process environment. The adapter appends `/chat/completions` and requests strict JSON Schema output. Confirm provider support first. `.env.example` lists variable names only. Local files are not loaded automatically.
