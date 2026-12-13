import io
import json
from unittest.mock import Mock

import pytest

from helpdesk import llm
from helpdesk.classifier import classify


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
