import json

import pytest
from pydantic import ValidationError

from helpdesk.classifier import ClassificationError, classify
from helpdesk.schemas import IntentClassification


class ScriptedChat:
    def __init__(self, *outputs):
        self.outputs = iter(outputs)
        self.requests = []

    def __call__(self, messages, *, json_schema):
        self.requests.append((messages.copy(), json_schema))
        return {"content": next(self.outputs), "tool_calls": []}


EMPTY = {"intent": "other", "order_id": None, "phone": None}
QUESTION = "Check booking DEMO-01, phone 00123."


@pytest.mark.parametrize("intent, question", [
    ("order_status", "Was my booking confirmed?"),
    ("availability", "Any Orbit tickets left?"),
    ("refund", "Can I get a refund?"),
    ("ticket_issue", "My QR code is unreadable."),
    ("event_info", "When does the concert start?"),
    ("other", "Hello!"),
])
def test_labels_and_nulls(intent, question):
    expected = {**EMPTY, "intent": intent}
    chat = ScriptedChat(json.dumps(expected))
    assert classify(question, chat).model_dump() == expected
    messages, schema = chat.requests[0]
    assert messages[-1] == {"role": "user", "content": question}
    assert schema == IntentClassification.model_json_schema()
    assert set(schema["required"]) == set(schema["properties"]) == set(EMPTY)
    assert schema["additionalProperties"] is False


def test_exact_identifiers_preserve_leading_zeros():
    expected = {"intent": "order_status", "order_id": "DEMO-01", "phone": "00123"}
    assert classify(QUESTION, ScriptedChat(json.dumps(expected))).model_dump() == expected


@pytest.mark.parametrize("raw", [
    "not JSON", None, "[]",
    *(json.dumps({k: v for k, v in EMPTY.items() if k != missing}) for missing in EMPTY),
    json.dumps({**EMPTY, "intent": "cancel"}),
    json.dumps({**EMPTY, "intent": 1}),
    json.dumps({**EMPTY, "extra": "unexpected"}),
    json.dumps({**EMPTY, "phone": 123}),
    json.dumps({**EMPTY, "order_id": False}),
    json.dumps({**EMPTY, "order_id": ""}),
    json.dumps({**EMPTY, "order_id": "DEMO-02"}),
    json.dumps({**EMPTY, "order_id": "demo-01"}),
    json.dumps({**EMPTY, "order_id": "DEMO"}),
    json.dumps({**EMPTY, "phone": "123"}),
    json.dumps({**EMPTY, "phone": "01"}),
    json.dumps({**EMPTY, "phone": "99999"}),
])
def test_invalid_output_stops_after_one_correction(raw):
    chat = ScriptedChat(raw, raw, json.dumps(EMPTY))
    with pytest.raises(ClassificationError, match="after 2 attempts"):
        classify(QUESTION, chat)
    assert len(chat.requests) == 2


@pytest.mark.parametrize("field", ["phone", "order_id"])
def test_invalid_types_fail_schema_even_before_grounding(field):
    with pytest.raises(ValidationError):
        IntentClassification.model_validate({**EMPTY, field: 123})


@pytest.mark.parametrize("invalid", ["{", json.dumps({**EMPTY, "phone": "00123"})])
def test_one_correction_can_succeed(invalid):
    expected = {"intent": "order_status", "order_id": "DEMO-01", "phone": None}
    chat = ScriptedChat(invalid, json.dumps(expected))
    assert classify("Check DEMO-01", chat).model_dump() == expected
    assert len(chat.requests) == 2
    messages, schema = chat.requests[1]
    assert schema == chat.requests[0][1]
    assert messages[-2] == {"role": "assistant", "content": invalid}
    assert "Validation failed" in messages[-1]["content"]


def test_retry_cannot_use_identifiers_from_first_response():
    fabricated = json.dumps({**EMPTY, "phone": "00123"})
    with pytest.raises(ClassificationError, match="phone"):
        classify("My phone is 00 123", ScriptedChat(fabricated, fabricated))
