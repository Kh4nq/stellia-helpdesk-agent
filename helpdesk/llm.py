"""Explicit live adapter. Offline callers inject a scripted chat function."""

import json
import os
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values


MAX_CALLS = 4


def load_config() -> None:
    """Read only the project .env, without expanding variables or overriding the shell."""
    path = Path(__file__).resolve().parent.parent / ".env"
    values = dotenv_values(path, encoding="utf-8-sig", interpolate=False)
    for name in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"):
        if values.get(name):
            os.environ.setdefault(name, values[name])


class ReplyError(ValueError):
    """A safe stop code for an unusable model reply."""


def decode_reply(body: dict) -> dict:
    """Convert wire-format function calls to decoded arguments for the harness."""
    try:
        choice = body["choices"][0]
        message = choice["message"]
        if not isinstance(message, dict) or choice.get("finish_reason") not in (
            None, "stop", "tool_calls"
        ):
            raise ReplyError("malformed_response")
        calls = message.get("tool_calls", [])
        if not isinstance(calls, list):
            raise ReplyError("malformed_call")
        if len(calls) > MAX_CALLS:
            raise ReplyError("call_limit")
        decoded = []
        for call in calls:
            if call["type"] != "function":
                raise ReplyError("malformed_call")
            function = call["function"]
            raw = function["arguments"]
            if not isinstance(raw, str):
                raise ReplyError("malformed_call")
            try:
                args = json.loads(raw)
            except (ValueError, RecursionError):
                raise ReplyError("malformed_call") from None
            decoded.append({"id": call["id"], "name": function["name"], "args": args})
        return {"content": message.get("content"), "tool_calls": decoded}
    except (KeyError, IndexError, TypeError):
        raise ReplyError("malformed_response") from None


def assistant_message(reply: dict) -> dict:
    """Validate the normalized reply and serialize a full assistant history entry."""
    if not isinstance(reply, dict):
        raise ReplyError("malformed_response")
    text = reply.get("content")
    calls = reply.get("tool_calls", [])
    if not isinstance(calls, list) or (text is not None and not isinstance(text, str)):
        raise ReplyError("malformed_response")
    if len(calls) > MAX_CALLS:
        raise ReplyError("call_limit")
    message = {"role": "assistant", "content": text}
    if not calls:
        if not text or not text.strip():
            raise ReplyError("empty_reply")
        return message

    ids = set()
    message["tool_calls"] = []
    for call in calls:
        if not isinstance(call, dict) or not isinstance(call.get("args"), dict):
            raise ReplyError("malformed_call")
        for field in ("name", "id"):
            if not isinstance(call.get(field), str) or not call[field].strip():
                raise ReplyError("malformed_call")
        if call["id"] in ids:
            raise ReplyError("malformed_call")
        ids.add(call["id"])
        message["tool_calls"].append({
            "id": call["id"], "type": "function",
            "function": {"name": call["name"], "arguments": json.dumps(call["args"])},
        })
    return message


def tool_message(call_id: str, result: dict) -> dict:
    return {"role": "tool", "tool_call_id": call_id, "content": json.dumps(result)}


def chat(messages: list[dict], *, json_schema=None, tools=None) -> dict:
    """Send a request only when the caller explicitly selects the live adapter."""
    base = urlsplit(os.environ.get("LLM_BASE_URL", ""))
    key = os.environ.get("LLM_API_KEY")
    model = os.environ.get("LLM_MODEL")
    if not (base.scheme == "https" and base.hostname and key and model):
        raise ValueError("Set HTTPS LLM_BASE_URL, LLM_API_KEY and LLM_MODEL")
    if base.username is not None or base.query or base.fragment:
        raise ValueError("Use a plain API base URL without credentials, query or fragment")

    payload = {"model": model, "messages": messages}
    if json_schema is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "classification", "strict": True, "schema": json_schema},
        }
    if tools is not None:
        payload["tools"] = tools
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
        try:
            return decode_reply(json.load(response))
        except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
            raise ReplyError("malformed_response") from None
    except (HTTPException, OSError):
        raise RuntimeError("Provider connection failed") from None
    finally:
        connection.close()
