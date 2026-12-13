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

The Python classifier and two read-only lookup tools are implemented and tested offline. The agent loop, CLI and live model integration are pending. The demo has no connection to the Flutter app, live inventory, customer accounts or payments.

## Read-only tools

The concert and ticket categories come from Stellia. Lab 1 adds six fictional bookings in [orders.json](data/orders.json) and a separate static snapshot in [inventory.json](data/inventory.json). All IDs, short phone strings, statuses and remaining counts are synthetic.

- `lookup_order(order_id, phone)` matches both strings exactly on one booking. It returns only the status on success. Unknown orders and incorrect phones both yield `no_match`. This is a demo lookup, not authentication.
- `lookup_inventory(category)` trims outer whitespace and ignores case. Orbit maps to `standing`, Lunar to `vip` and Star to `standard`. Zero means sold out. An unrecognized name yields `unknown_category`. Counts cannot establish adjacency or reserve seats.

The model will propose calls using `TOOL_DEFINITIONS`. Python's `dispatch_tool(name, arguments)` checks the allowlist and validates decoded arguments with Pydantic before executing a lookup. The future agent loop must also verify that the customer supplied both identifiers.

## Intent classification

With Python 3.10+ in a virtual environment, run `python -m pip install -r requirements.txt` and `python -m pytest -q`. Tests require no API key or network access.

`classify(question, chat)` requires all three keys. Missing identifiers are JSON `null` (Python `None`). The classifier checks exact, case-sensitive tokens in the original question. Order IDs allow ASCII letters and digits with internal hyphens. Phones must be contiguous ASCII digits. No trimming, regrouping or country-code conversion is applied. A token match cannot prove what the token means. Invalid output gets one correction attempt before `ClassificationError`.

For an approved live run, pass `helpdesk.llm.chat` explicitly. Set `LLM_BASE_URL` (HTTPS API root including any version prefix), `LLM_API_KEY` and `LLM_MODEL` in the process environment. The adapter appends `/chat/completions` and requests strict JSON Schema output. Confirm provider support first. `.env.example` lists variable names only. Local files are not loaded automatically.
