# Stellia Helpdesk Agent

Stellia Helpdesk Agent is a standalone educational extension of [Stellia](https://github.com/Kh4nq/stellia), a Flutter concert ticket booking app. This individual project for Lab 1 of the HCMUS Agentic Engineering course explores how a Python agent can answer customer questions using two read-only tools.

Stellia is a fictional ticketing business. For its simulated concert *Hẹn giữa những vì sao* at Stellia Arena in Ho Chi Minh City, customers choose standing admission (Orbit) or numbered seats (Lunar VIP and Star standard), complete a simulated checkout and view digital tickets.

## Common customer requests

| Request | Example | Handling |
| --- | --- | --- |
| Booking status | Has my booking DEMO-01 been confirmed? | Ask for the missing phone number, then check both identifiers against synthetic orders. |
| Ticket availability | Are there two Lunar VIP seats left? | Check the category count. |
| Refund | Can I get a refund for my Orbit ticket? | Explain that refunds are outside the demo. |
| Digital ticket or QR issue | Can you reissue my unreadable QR code? | Explain that the agent cannot access or replace tickets. |
| Event information | When does the concert start? | Explain that the agent has no event information service. |

## Run locally

Use Python 3.10+ in a virtual environment. From the repository root run

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m helpdesk.cli --trace "Check booking DEMO-01, phone 00001."
python -m helpdesk.cli --trace "Any Star or Lunar tickets left?"
python -m helpdesk.cli --budget 1 --trace "Any Orbit tickets left?"
```

The default offline model follows a small English demo script. It checks Lunar only if Star is sold out in the second example. This demonstrates how the harness handles observations. It does not evaluate language understanding. The last command intentionally exhausts the budget and exits with code 1. Use `--help` for options.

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

Order IDs are case-sensitive. Phones must be contiguous ASCII digits including leading zeros. Exact token checks cannot prove ownership. The demo has no connection to the Flutter app, live inventory, customer accounts or payments.

## Optional live capability check

Live compatibility is unverified. Only after approval, set `LLM_BASE_URL` (trusted HTTPS API root with version prefix), `LLM_MODEL` and `LLM_API_KEY` privately in the process environment. The client appends `/chat/completions`. `.env.example` lists names only. Files are not loaded automatically.

```sh
python -m helpdesk.cli --real --budget 2 --trace "Any Lunar tickets left?"
```

This sends synthetic data and can consume up to four requests. Check for a validated `availability` classification, an executed `lookup_inventory` call returning three VIP tickets, and a completed answer after the observation. A valid response alone cannot prove strict schema enforcement. Verify the provider's declared capabilities separately. Errors never trigger an offline fallback.
