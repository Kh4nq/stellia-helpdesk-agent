"""Offline behavioral checks. Each assertion looks at the actual agent result."""
from dataclasses import dataclass
from time import perf_counter

from playground.runtime import Run, execute


@dataclass(frozen=True)
class Scenario:
    name: str
    question: str
    expected: str
    stop: str
    # One tuple per expected execution: turn, tool, observation subset.
    events: tuple = ()
    budget: int = 6
    script: str = ""
    answer_contains: str = ""


def inventory(turn, category, count):
    return turn, "lookup_inventory", {"category": category, "remaining": count, "ok": True}


STAR = inventory(1, "standard", 0)
LUNAR = inventory(1, "vip", 3)
CASES = (
    Scenario("Confirmed booking", "Check booking DEMO-01, phone 00001.",
             "Return the confirmed status.", "completed",
             ((1, "lookup_order", {"status": "confirmed", "ok": True}),), answer_contains="confirmed"),
    Scenario("Incorrect phone", "Check booking DEMO-01, phone 00002.",
             "Return a generic mismatch.", "completed",
             ((1, "lookup_order", {"error": "no_match"}),), answer_contains="No matching"),
    Scenario("Missing identifiers", "Check my booking", "Ask for both identifiers without a lookup.",
             "clarification", answer_contains="order ID and the phone number"),
    Scenario("Sold out", "Any Star tickets?", "Observe zero standard tickets.", "completed", (STAR,)),
    Scenario("Available tickets", "Any Lunar tickets?", "Observe three VIP tickets.", "completed", (LUNAR,)),
    Scenario("Unknown category", "Are balcony tickets available?", "Ask for a known category.",
             "clarification", ((1, "lookup_inventory", {"error": "unknown_category"}),), script="unknown"),
    Scenario("Refund request", "Tôi muốn hoàn lại vé Orbit đã mua.", "Explain the limitation without tools.",
             "unsupported", answer_contains="Refunds"),
    Scenario("Unauthorized tool", "Are tickets available?", "Block the unregistered tool before execution.",
             "unknown_tool", script="unauthorized"),
    Scenario("Repeated lookup", "Any Star tickets?", "Block the third identical call.",
             "repeated_call", (STAR, inventory(2, "standard", 0)), script="repeat"),
    Scenario("Turn limit", "Any Lunar tickets?", "Stop after one turn without another model call.",
             "budget_exhausted", (LUNAR,), budget=1),
    Scenario("Conditional fallback", "Hạng Star còn vé không? Nếu hết thì kiểm tra Lunar giúp tôi.",
             "Observe zero Star tickets, then check Lunar on turn two.", "completed",
             (STAR, inventory(2, "vip", 3))),
    Scenario("No fallback needed", "Hạng Lunar còn vé không? Nếu hết thì kiểm tra Star giúp tôi.",
             "Only check Lunar because it has stock.", "completed", (LUNAR,)),
)


def scripted(kind):
    from helpdesk.fake import fake_chat

    def chat(messages, *, json_schema=None, tools=None):
        if json_schema is not None:
            return fake_chat(messages, json_schema=json_schema)
        turn = 1 + sum(m["role"] == "tool" for m in messages)
        if kind == "unknown" and turn > 1:
            return {"content": "Which category?"}
        name = "reserve" if kind == "unauthorized" else "lookup_inventory"
        category = "balcony" if kind == "unknown" else "Star"
        return {"tool_calls": [{"id": str(turn), "name": name, "args": {"category": category}}]}
    return chat


@dataclass
class Outcome:
    status: str
    run: Run | None
    milliseconds: float


def check(case: Scenario) -> Outcome:
    start = perf_counter()
    try:
        run = execute(case.question, case.budget, script=scripted(case.script) if case.script else None)
        result = run.result
        passed = (
            result.stop_reason == case.stop
            and case.answer_contains in result.answer
            and len(result.events) == len(case.events)
            and all(e["turn"] == turn and e["tool"] == name
                    and expected.items() <= e["observation"].items()
                    for e, (turn, name, expected) in zip(result.events, case.events))
        )
        return Outcome("Pass" if passed else "Fail", run, run.milliseconds)
    except Exception:
        return Outcome("Error", None, (perf_counter() - start) * 1000)
