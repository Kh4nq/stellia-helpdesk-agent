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

**Current status:** This repository documents the business and five request types. No customer queries can be processed yet.

**Planned for Lab 1:** Only booking status and ticket availability will have lookup tools. Both will read local synthetic JSON for one concert. The demo will have no connection to the Flutter app, live inventory, customer accounts or payments.

The CLI will validate intent data with Pydantic v2. A model will then choose whether to answer, ask for details or request a tool. Python will validate calls, return observations to the model and enforce turn and repetition limits. Tests will use a deterministic fake model. Real runs will use OpenRouter.
