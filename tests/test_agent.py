import json
from unittest.mock import Mock

import pytest

from helpdesk import tools
from helpdesk.agent import run_agent


QUESTION = "Check booking DEMO-01, phone 00001."
IDS = {"order_id": "DEMO-01", "phone": "00001"}


def classification(intent="availability", **fields):
    return {"content": json.dumps({"intent": intent, "order_id": None, "phone": None, **fields})}


def call(number, category="Star"):
    return {"id": str(number), "name": "lookup_inventory", "args": {"category": category}}


def booking(number, **args):
    return {"id": str(number), "name": "lookup_order", "args": args}


def batch(*calls):
    return {"content": None, "tool_calls": list(calls)}


@pytest.fixture
def dispatch(monkeypatch):
    spy = Mock(wraps=tools.dispatch_tool)
    monkeypatch.setattr(tools, "dispatch_tool", spy)
    return spy


def test_no_call_final_after_classifier_correction(dispatch):
    chat = Mock(side_effect=[{"content": "bad"}, classification("refund"),
                             {"content": "Refunds are outside this demo."}])
    result = run_agent("Can I get a refund?", budget=1, chat=chat)
    assert result.stop_reason == "unsupported"
    assert result.classification_attempts == 2
    assert result.turns == 1 and chat.call_count == 3
    dispatch.assert_not_called()


@pytest.mark.parametrize("question", ["Xin hoàn tiền vé Lunar", "Hoàn lại vé Star được không?"])
def test_offline_refund_with_named_category_does_not_trigger_lookup(question, dispatch):
    result = run_agent(question)
    assert result.classification["intent"] == "refund"
    assert result.stop_reason == "unsupported"
    assert "No refund was issued" in result.answer
    dispatch.assert_not_called()


def test_observation_changes_next_action(dispatch):
    sold_out = run_agent("Any Star or Lunar tickets?")
    assert sold_out.stop_reason == "completed"
    assert sold_out.answer == "standard: sold out. vip: 3 tickets remaining."
    assert sold_out.turns == 3 and dispatch.call_count == 2
    assert [e["observation"]["remaining"] for e in sold_out.events] == [0, 3]
    dispatch.reset_mock()
    available = run_agent("Any Lunar or Star tickets?")
    assert available.turns == 2 and dispatch.call_count == 1
    assert "3 tickets" in available.answer


def test_model_can_choose_a_different_tool_after_observation():
    def chat(history, *, json_schema=None, tools=None):
        if json_schema:
            return classification("order_status", **IDS)
        assert {item["function"]["name"] for item in tools} == {"lookup_order", "lookup_inventory"}
        assert history[1]["content"] == QUESTION + " If confirmed, check Orbit."
        results = [json.loads(m["content"]) for m in history if m["role"] == "tool"]
        if not results:
            return batch(booking(1, **IDS))
        if len(results) == 1 and results[0]["status"] == "confirmed":
            return batch(call(2, "Orbit"))
        assert results[-1]["remaining"] == 24
        return {"content": "Confirmed. 24 standing tickets remain."}

    result = run_agent(QUESTION + " If confirmed, check Orbit.", chat=chat)
    assert result.turns == 3 and result.stop_reason == "completed"
    assert "confirmed" in result.answer and "24" in result.answer


def test_batch_history_and_safe_final_answer():
    chat = Mock(side_effect=[classification(), batch(call(1), call(2, "Lunar")),
                             {"content": "999 seats reserved!"}])
    result = run_agent("Check Star and Lunar", chat=chat)
    history = chat.call_args.args[0]
    assistant, first, second = history[3:6]
    assert assistant["role"] == "assistant"
    for wire, observation, category, count in zip(
        assistant["tool_calls"], [first, second], ["Star", "Lunar"], [0, 3]
    ):
        assert json.loads(wire["function"]["arguments"]) == {"category": category}
        assert observation["role"] == "tool" and observation["tool_call_id"] == wire["id"]
        assert json.loads(observation["content"])["remaining"] == count
    assert "999" not in result.answer and "reserved" not in result.answer


@pytest.mark.parametrize("question, needed", [
    ("Check booking DEMO-01", "phone number"),
    ("Check order for 00001", "order ID"),
    ("Check my booking", "order ID and the phone number"),
])
def test_missing_identifiers(question, needed, dispatch):
    result = run_agent(question)
    assert result.stop_reason == "clarification" and needed in result.answer
    dispatch.assert_not_called()


@pytest.mark.parametrize("changed", [{"phone": "00002"}, {"order_id": "DEMO-02"}])
def test_prior_assistant_text_cannot_ground_an_order(changed, dispatch):
    reply = batch(booking(1, **{**IDS, **changed}))
    reply["content"] = "DEMO-02 00002"
    chat = Mock(side_effect=[classification("order_status", **IDS), reply])
    result = run_agent(QUESTION, chat=chat)
    assert result.stop_reason == "ungrounded_call"
    dispatch.assert_not_called()


def test_no_observation_cannot_confirm_order():
    chat = Mock(side_effect=[classification("order_status", **IDS), {"content": "Confirmed!"}])
    assert run_agent(QUESTION, chat=chat).stop_reason == "ungrounded_answer"


def test_observation_cannot_supply_missing_phone(dispatch):
    chat = Mock(side_effect=[
        classification("order_status", order_id="DEMO-01"),
        batch(call(1, "Orbit")), batch(booking(2, order_id="DEMO-01", phone="24")),
    ])
    result = run_agent("Check Orbit and booking DEMO-01", chat=chat)
    assert result.stop_reason == "clarification"
    assert dispatch.call_count == 1 and result.events[0]["tool"] == "lookup_inventory"


def test_trace_hides_non_demo_values_and_private_model_text():
    fields = {"order_id": "DEMO-01", "phone": "00999"}
    chat = Mock(side_effect=[
        classification("order_status", **fields), batch(booking(1, **fields)),
        {"content": "private model text"},
    ])
    result = run_agent("Check DEMO-01, phone 00999", chat=chat)
    assert result.answer == "No matching booking found."
    assert "00999" not in repr(result) and "private model text" not in repr(result)


@pytest.mark.parametrize("reply, reason", [
    ({"content": "  "}, "empty_reply"),
    (None, "malformed_response"),
    (batch({"id": "x", "name": "refund", "args": {}}), "unknown_tool"),
    (batch(call(1, False)), "invalid_arguments"),
    (batch(booking(1, phone="00001")), "invalid_arguments"),
    (batch({**call(1), "args": "{"}), "malformed_call"),
    (batch(call(1), call(1)), "malformed_call"),
    (batch(*(call(i) for i in range(5))), "call_limit"),
])
def test_bad_replies_never_execute(reply, reason, dispatch):
    chat = Mock(side_effect=[classification(), reply])
    assert run_agent("Any Star tickets?", chat=chat).stop_reason == reason
    dispatch.assert_not_called()


def test_repeats_across_batches_aliases_and_intervening_calls(dispatch):
    chat = Mock(side_effect=[classification(), batch(call(1), call(2, "Orbit")),
                             batch(call(3, "standard"), call(4, " STAR "))])
    result = run_agent("Any Star or Orbit tickets?", chat=chat)
    assert result.stop_reason == "repeated_call"
    assert result.turns == 2 and chat.call_count == 3
    assert [c.args[1]["category"] for c in dispatch.call_args_list] == ["standard", "standing", "standard"]


def test_third_reordered_order_in_one_batch_blocked(dispatch):
    chat = Mock(side_effect=[classification("order_status", **IDS),
                             batch(booking(1, **IDS), booking(2, phone="00001", order_id="DEMO-01"),
                                   booking(3, **IDS))])
    result = run_agent(QUESTION, chat=chat)
    assert result.stop_reason == "repeated_call" and result.turns == 1
    assert dispatch.call_count == 2 and chat.call_count == 2


def test_default_budget_no_seventh_turn(dispatch):
    calls = [batch(call(i, category)) for i, category in enumerate(["Star", "Orbit", "Lunar"] * 2)]
    chat = Mock(side_effect=[classification(), *calls])
    result = run_agent("Check all categories", chat=chat)
    assert result.stop_reason == "budget_exhausted"
    assert result.turns == dispatch.call_count == 6
    assert result.classification_attempts == 1 and chat.call_count == 7


def test_classification_and_provider_errors_do_not_leak_text():
    bad = Mock(side_effect=[{"content": "bad"}] * 2)
    failure = run_agent("Hello", chat=bad)
    assert failure.stop_reason == "classification_error"
    assert failure.classification_attempts == bad.call_count == 2 and failure.turns == 0
    for replies in ([], [classification()]):
        chat = Mock(side_effect=[*replies, RuntimeError("private provider details")])
        result = run_agent("Any Star tickets?", chat=chat)
        assert result.stop_reason == "provider_error"
        assert "private provider" not in repr(result)
