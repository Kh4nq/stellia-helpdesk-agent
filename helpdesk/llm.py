"""Explicit live adapter. Offline callers inject a scripted chat function."""

import json
import os
from http.client import HTTPSConnection
from urllib.parse import urlsplit


def chat(messages: list[dict], *, json_schema: dict) -> dict:
    """Request structured output from an OpenAI-compatible chat endpoint."""
    base = urlsplit(os.environ.get("LLM_BASE_URL", ""))
    key = os.environ.get("LLM_API_KEY")
    model = os.environ.get("LLM_MODEL")
    if not (base.scheme == "https" and base.hostname and key and model):
        raise ValueError("Set HTTPS LLM_BASE_URL, LLM_API_KEY and LLM_MODEL")
    if base.username is not None or base.query or base.fragment:
        raise ValueError("Use a plain API base URL without credentials, query or fragment")

    payload = {
        "model": model,
        "messages": messages,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "classification", "strict": True, "schema": json_schema},
        },
    }
    connection = HTTPSConnection(base.hostname, base.port, timeout=30)
    try:
        connection.request(
            "POST",
            base.path.rstrip("/") + "/chat/completions",
            body=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Chat request failed (HTTP {response.status})")
        message = json.load(response)["choices"][0]["message"]
        return {"content": message.get("content"), "tool_calls": message.get("tool_calls", [])}
    finally:
        connection.close()
