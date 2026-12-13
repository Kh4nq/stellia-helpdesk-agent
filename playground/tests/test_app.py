from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

from playground import runtime


@pytest.fixture
def app(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("No network permitted")
    monkeypatch.setattr(runtime.llm, "HTTPSConnection", blocked)
    monkeypatch.setattr(runtime, "configured", lambda: False)
    page = AppTest.from_file(str(runtime.ROOT / "playground/app.py"), default_timeout=20).run()
    assert not page.exception and not page.session_state["history"]
    return page


def click(app, label):
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


def test_offline_chat_timeline_and_reset(app):
    assert app.selectbox[0].value is False
    click(app, "Conditional lookup")
    assert "Nếu hết" in app.text_area[0].value
    click(app, "Run agent")
    history = app.session_state["history"]
    assert len(history) == 1
    assert [e["turn"] for e in history[0].result.events] == [1, 2]
    assert "standard: sold out" in app.json[-1].value
    app.number_input[0].set_value(1).run()
    assert len(app.session_state["history"]) == 1
    click(app, "Booking status")
    click(app, "Run agent")
    assert len(app.session_state["history"]) == 2
    assert app.error and app.session_state["history"][-1].result.stop_reason == "budget_exhausted"
    app.selectbox[1].select(0).run()
    assert "standard: sold out" in app.json[-1].value
    click(app, "Clear")
    assert app.text_area[0].value == "" and not app.session_state["history"]


def test_real_invalid_config_and_confirmation_once(app, monkeypatch):
    app.selectbox[0].select(True).run()
    click(app, "Booking status")
    click(app, "Review live run")
    assert app.error and not app.session_state["pending"]
    monkeypatch.setattr(runtime, "configured", lambda: True)
    # Replace the adapter boundary. No actual HTTP request or real credentials.
    fake = Mock(side_effect=[
        {"content": '{"intent":"order_status","order_id":"DEMO-01","phone":"00001"}'},
        {"content": "No observations."},
    ])
    monkeypatch.setattr(runtime.llm, "chat", fake)
    click(app, "Review live run")
    app.run()
    assert not fake.called
    click(app, "Cancel")
    assert not fake.called
    assert "DEMO-01" in app.text_area[0].value
    click(app, "Booking status")
    click(app, "Review live run")
    click(app, "Confirm one live run")
    app.run()
    assert fake.call_count == 2
    assert len(app.session_state["history"]) == 1
    assert not app.session_state["pending"]
    assert all("Confirm" not in b.label for b in app.button)


def test_batched_inspector_shows_one_group_and_real_observations(app, monkeypatch):
    model = Mock(side_effect=[
        {"content": '{"intent":"availability","order_id":null,"phone":null}'},
        {"tool_calls": [
            {"id": "one", "name": "lookup_inventory", "args": {"category": "Star"}},
            {"id": "two", "name": "lookup_inventory", "args": {"category": "Lunar"}},
        ]},
        {"content": "Report counts"},
    ])
    run = runtime.execute("Check Star and Lunar", 3, script=model)
    monkeypatch.setattr(runtime, "execute", Mock(return_value=run))
    click(app, "Conditional lookup")
    click(app, "Run agent")
    groups = [h.body for h in app.get("html") if "calls in one batch" in h.body]
    assert len(groups) == 1 and groups[0].count("Observation") == 2
    assert "standard" in groups[0] and "vip" in groups[0]
    assert len(run.result.events) == 2 and model.call_count == 3


def test_explorer(app):
    click(app, "Data Explorer")
    assert len(app.table[0].value) == 6
    assert len(app.json) == 2
    assert "order_id" in app.json[0].value


def test_reply_override_preserves_trace_and_does_not_rerun(app, monkeypatch):
    execute = Mock(wraps=runtime.execute)
    monkeypatch.setattr(runtime, "execute", execute)
    click(app, "Conditional lookup")
    click(app, "Run agent")
    original = app.json[-1].value
    assert "standard: sold out" in original
    assert sum("Hạng Lunar còn 3 vé." in h.body for h in app.get("html")) == 2
    app.radio[0].set_value("English").run()
    assert sum("Lunar has 3 tickets left." in h.body for h in app.get("html")) == 2
    assert app.json[-1].value == original
    execute.assert_called_once()


def test_refund_and_localized_settings_error(app):
    app.radio[0].set_value("Vietnamese").run()
    click(app, "Refund request")
    click(app, "Run agent")
    assert "chưa hỗ trợ hoàn vé" in app.info[0].value
    app.selectbox[0].select(True).run()
    click(app, "Review live run")
    assert "cấu hình" in app.error[0].value


def test_test_center(app, monkeypatch):
    click(app, "Test Center")
    for i in range(1, 13):
        app.button(key=f"run_{i}").click().run()
        assert not app.exception and len(app.session_state["results"]) == i
    click(app, "Run all offline")
    assert all(o.status == "Pass" for o in app.session_state["results"].values())
    assert len(app.json) == 12
    runner = Mock(wraps=runtime.regression)
    monkeypatch.setattr(runtime, "regression", runner)
    click(app, "Run pytest")
    assert app.session_state["suite"].counts == {"passed": 97}
    assert any("97 passed" in block.value for block in app.code)
    app.run()
    runner.assert_called_once()
