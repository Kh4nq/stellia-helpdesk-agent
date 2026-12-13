import io
import json
import os
from unittest.mock import Mock

import pytest

from helpdesk import llm
from helpdesk.agent import run_agent
from helpdesk.classifier import classify
from helpdesk.tools import TOOL_DEFINITIONS


def test_config_uses_project_file_and_preserves_process_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "__file__", str(tmp_path / "helpdesk" / "llm.py"))
    monkeypatch.setattr(os, "environ", {"LLM_MODEL": "shell-model"})
    (tmp_path / ".env").write_text(
        'LLM_BASE_URL="https://example.invalid/v1"\nLLM_MODEL=file-model\n'
        'LLM_API_KEY=demo-${LLM_MODEL}\nUNRELATED_SETTING=ignore\n', encoding="utf-8-sig"
    )
    llm.load_config()
    assert os.environ["LLM_BASE_URL"] == "https://example.invalid/v1"
    assert os.environ["LLM_MODEL"] == "shell-model"
    assert os.environ["LLM_API_KEY"] == "demo-${LLM_MODEL}"
    assert "UNRELATED_SETTING" not in os.environ


def test_missing_configuration_never_connects(monkeypatch):
    for name in ("LLM_API_KEY", "LLM_MODEL", "LLM_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    connection = Mock()
    monkeypatch.setattr(llm, "HTTPSConnection", connection)
    with pytest.raises(ValueError, match="LLM_BASE_URL"):
        classify("Hello", llm.chat)
    connection.assert_not_called()


def test_structured_request_without_network(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "offline-placeholder")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1/")
    connection = Mock()
    monkeypatch.setattr(llm, "HTTPSConnection", connection)
    content = '{"intent":"other","order_id":null,"phone":null}'
    response = io.BytesIO(json.dumps({"choices": [{"message": {"content": content}}]}).encode())
    response.status = 200
    client = connection.return_value
    client.getresponse.return_value = response
    assert classify("Hello", llm.chat).intent == "other"
    assert client.request.call_args.args == ("POST", "/v1/chat/completions")
    body = json.loads(client.request.call_args.kwargs["body"])
    assert body["model"] == "test-model"
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["strict"] is True
    client.close.assert_called_once()


@pytest.fixture
def provider(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "offline-placeholder")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    connection = Mock()
    monkeypatch.setattr(llm, "HTTPSConnection", connection)
    return connection.return_value


def response(message, status=200):
    body = io.BytesIO(json.dumps({"choices": [{"message": message}]}).encode())
    body.status = status
    return body


def wire_call(number, arguments):
    return {"id": str(number), "type": "function",
            "function": {"name": "lookup_inventory", "arguments": arguments}}


def test_mocked_live_round_trip(provider):
    calls = [wire_call(1, '{"category": "Star"}'), wire_call(2, '{"category": "vip"}')]
    provider.getresponse.side_effect = [
        response({"content": '{"intent":"availability","phone":null,"order_id":null}'}),
        response({"tool_calls": calls, "content": None}),
        response({"content": "Star sold out. Three VIP tickets left."}),
    ]
    result = run_agent("Check Star and VIP", chat=llm.chat)
    assert result.mode == "real" and result.stop_reason == "completed"
    assert result.turns == 2 and len(result.events) == 2
    classify_body, first, second = [json.loads(c.kwargs["body"]) for c in provider.request.call_args_list]
    assert "tools" not in classify_body
    assert first["tools"] == second["tools"] == TOOL_DEFINITIONS
    assert "response_format" not in first
    assistant, star, vip = second["messages"][-3:]
    assert assistant == {"role": "assistant", "content": None, "tool_calls": calls}
    assert [star["tool_call_id"], vip["tool_call_id"]] == ["1", "2"]
    assert json.loads(vip["content"])["remaining"] == 3
    assert "offline-placeholder" not in repr(result)


@pytest.mark.parametrize("bad, reason", [
    (response({"tool_calls": [wire_call(1, "{")]}), "malformed_call"),
    (response({"tool_calls": [wire_call(1, "[]")]}), "malformed_call"),
    (response({"content": None}), "empty_reply"),
    (response("invalid"), "malformed_response"),
    (response({"content": "private provider error"}, 403), "provider_error"),
])
def test_bad_provider_output_stops_without_fallback(provider, bad, reason):
    provider.getresponse.side_effect = [
        response({"content": '{"intent":"availability","phone":null,"order_id":null}'}), bad,
    ]
    result = run_agent("Any Star tickets?", chat=llm.chat)
    assert result.mode == "real" and result.stop_reason == reason
    assert not result.events and "private provider error" not in repr(result)
    assert provider.request.call_count == 2
