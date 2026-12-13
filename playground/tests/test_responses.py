from copy import deepcopy

import pytest

from helpdesk.agent import Result, run_agent
from playground.responses import failure, render, vietnamese


@pytest.mark.parametrize("query,expected", [
    ("Kiểm tra đơn của tôi", True), ("con ve khong?", True),
    ("Star?", False), ("Any Lunar tickets?", False),
])
def test_auto_language(query, expected):
    assert vietnamese(query, "Auto") is expected


@pytest.mark.parametrize("number,vi,en", [
    (1, "đã được xác nhận", "is confirmed"),
    (2, "đang chờ xác nhận", "is pending"),
    (4, "đã bị hủy", "was cancelled"),
])
def test_order_status(number, vi, en):
    order = f"DEMO-{number:02}"
    result = run_agent(f"Kiểm tra đơn {order}, số điện thoại {number:05}.")
    original = deepcopy(result)
    assert render(result) == f"Đơn {order} {vi}."
    assert render(result, "English") == f"Booking {order} {en}."
    assert result == original


def test_wrong_phone_and_missing_identifiers():
    mismatch = run_agent("Check DEMO-01 phone 00002")
    assert "No booking matched" in render(mismatch)
    assert "Không tìm thấy" in render(mismatch, "Vietnamese")
    assert "DEMO-01" not in render(mismatch)
    assert "phone number" in render(run_agent("Check DEMO-01"))
    assert "mã đơn" in render(run_agent("Check my booking"), "Vietnamese")


def test_inventory_and_conditional_results():
    result = run_agent("Hạng Star còn vé không? Nếu hết thì kiểm tra Lunar giúp tôi.")
    assert render(result).splitlines() == ["Hạng Star đã hết vé.", "Hạng Lunar còn 3 vé."]
    assert render(result, "English").splitlines() == ["Star is sold out.", "Lunar has 3 tickets left."]
    assert render(run_agent("Any standing tickets?")) == "Orbit has 24 tickets left."
    assert "Which ticket category" in render(run_agent("Are balcony tickets available?"))


@pytest.mark.parametrize("intent,vi,en", [
    ("refund", "hoàn vé", "refunds"),
    ("event_info", "sự kiện", "event details"),
    ("ticket_issue", "mã QR", "QR codes"),
])
def test_unsupported(intent, vi, en):
    result = Result("offline", "?", {"intent": intent}, stop_reason="unsupported")
    assert vi in render(result, "Vietnamese")
    assert en in render(result, "English")


def test_history_is_not_inferred():
    assert "current question" in render(run_agent("Remember my last question?"))
    assert "hiện tại" in render(run_agent("Tôi vừa hỏi gì?"))


@pytest.mark.parametrize("stop", [
    "invalid_arguments", "unknown_tool", "ungrounded_call", "provider_error",
    "budget_exhausted", "repeated_call", "tool_error", "classification_error", "empty_reply",
])
def test_incomplete_run_never_reports_success(stop):
    result = run_agent("Any Lunar tickets?")
    result.stop_reason = stop
    assert render(result) == failure(stop, False)
    assert render(result, "Vietnamese") == failure(stop, True)
    assert "3" not in render(result)
    assert render(result) != render(result, "Vietnamese")


@pytest.mark.parametrize("value", [-1, False, None, "12"])
def test_invalid_observation_or_unverified_text_cannot_supply_count(value):
    result = run_agent("Any Lunar tickets?")
    result.answer = "Reserved 500 tickets"
    result.events[0]["observation"]["remaining"] = value
    assert "couldn’t verify" in render(result)
    result.events.clear()
    assert "couldn’t verify" in render(result)


def test_unknown_status_cannot_invent_booking_or_payment():
    result = run_agent("Check DEMO-01 phone 00001")
    result.events[0]["observation"]["status"] = "paid"
    assert "couldn’t verify" in render(result)
    assert "paid" not in render(result)


def test_no_private_id_display():
    result = run_agent("Check DEMO-01 phone 00001")
    result.events[0]["args"]["order_id"] = "[masked]"
    assert render(result) == "Booking is confirmed."
