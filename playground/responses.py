"""Localize verified outcomes without changing the agent result or calling a model."""
import re
from unicodedata import normalize

from helpdesk.agent import Result
from helpdesk.tools import ALIASES

NAMES = {category: alias.title() for alias, category in ALIASES.items()}
STATUSES = {
    "confirmed": ("đã được xác nhận", "is confirmed"),
    "pending": ("đang chờ xác nhận", "is pending"),
    "cancelled": ("đã bị hủy", "was cancelled"),
}
UNSUPPORTED = {
    "refund": ("Mình chưa hỗ trợ hoàn vé.", "I can’t process ticket refunds."),
    "ticket_issue": ("Mình chưa thể kiểm tra hoặc cấp lại vé điện tử hay mã QR.",
                     "I can’t access or reissue digital tickets or QR codes."),
    "event_info": ("Mình chưa hỗ trợ tra cứu thông tin sự kiện.",
                   "I can’t look up event details."),
}
FAILURES = {
    "budget_exhausted": ("Mình đã đạt giới hạn lượt xử lý trước khi hoàn tất. Bạn có thể tăng giới hạn rồi thử lại.",
                         "I reached the turn limit before finishing. Try a higher step budget."),
    "repeated_call": ("Mình đã dừng vì yêu cầu tra cứu bị lặp. Bạn thử diễn đạt lại nhé.",
                      "I stopped a repeated lookup. Please rephrase your question."),
    "provider_error": ("Mình chưa thể kết nối với dịch vụ AI. Vui lòng kiểm tra cấu hình hoặc thử lại sau.",
                       "The AI service could not complete the request. Check settings or try again later."),
    "configuration": ("Vui lòng kiểm tra cấu hình OpenRouter trước khi gửi.",
                      "Check your OpenRouter settings before sending."),
    "classification_error": ("Mình chưa hiểu yêu cầu. Bạn có thể diễn đạt lại không?",
                             "I couldn’t identify the request. Could you rephrase it?"),
}
INCOMPLETE = ("Mình chưa thể xác minh kết quả. Vui lòng thử lại.",
              "I couldn’t verify the result. Please try again.")


def vietnamese(query: str, language: str) -> bool:
    if language != "Auto":
        return language == "Vietnamese"
    text = normalize("NFC", query.casefold())
    return bool(re.search(
        r"[ăâđêôơưạ-ỹàáãèéìíòóùúý]|\b(kiem tra|con ve|hoan ve|giup toi|don hang|bao nhieu|khong)\b",
        text,
    ))


def failure(reason: str, vi: bool) -> str:
    if reason in {"unknown_tool", "invalid_arguments", "ungrounded_call", "malformed_call", "call_limit"}:
        return ("Mình đã chặn yêu cầu tra cứu không hợp lệ. Vui lòng kiểm tra lại thông tin."
                if vi else "I blocked an invalid lookup. Please check the details and try again.")
    return FAILURES.get(reason, INCOMPLETE)[0 if vi else 1]


def render(result: Result, language: str = "Auto") -> str:
    vi = vietnamese(result.query, language)
    lang = 0 if vi else 1
    fields = result.classification or {}
    intent = fields.get("intent")
    reason = result.stop_reason
    if reason == "unsupported":
        if re.search(r"\b(previous|earlier|last question|remember|trước|vừa hỏi|lúc nãy)\b",
                     result.query.casefold()):
            return ("Mình chỉ thấy câu hỏi hiện tại. Bạn gửi lại thông tin cần tra cứu nhé."
                    if vi else "I only see the current question. Please include the details again.")
        default = ("Mình chỉ hỗ trợ kiểm tra đơn và số vé còn lại.",
                   "I can only check booking status and ticket availability.")
        return UNSUPPORTED.get(intent, default)[lang]
    if reason == "clarification":
        if intent == "order_status":
            missing = [labels[lang] for key, labels in (
                ("order_id", ("mã đơn", "booking ID")), ("phone", ("số điện thoại", "phone number"))
            ) if not fields.get(key)]
            if missing:
                detail = (" và " if vi else " and ").join(missing)
                return (f"Mình cần thêm {detail}. Bạn gửi cả mã đơn và số điện thoại trong cùng một câu nhé."
                        if vi else f"I need your {detail}. Please include both identifiers in one message.")
        return ("Bạn muốn kiểm tra hạng vé nào: Orbit, Lunar hay Star?"
                if vi else "Which ticket category should I check: Orbit, Lunar or Star?")
    if reason != "completed":
        return failure(reason, vi)

    lines = []
    observed = set()
    for event in result.events:
        data = event["observation"]
        args = event["args"]
        if event["tool"] == "lookup_order":
            if data.get("ok") is False and data.get("error") == "no_match":
                lines.append("Không tìm thấy đơn khớp với cả mã đơn và số điện thoại. Bạn kiểm tra lại nhé."
                             if vi else "No booking matched both details. Check the booking ID and phone number.")
            elif data.get("ok") is True and data.get("status") in STATUSES:
                status = STATUSES[data["status"]][lang]
                order = args.get("order_id")
                show_id = order == fields.get("order_id") and re.fullmatch(r"DEMO-0[1-6]", order or "")
                label = ("Đơn" if vi else "Booking") + (f" {order}" if show_id else "")
                lines.append(f"{label} {status}.")
            else:
                return INCOMPLETE[lang]
            observed.add("order_status")
        elif event["tool"] == "lookup_inventory":
            category, count = data.get("category"), data.get("remaining")
            if (data.get("ok") is not True or category not in NAMES or category != args.get("category")
                    or type(count) is not int or count < 0):
                return INCOMPLETE[lang]
            name = NAMES[category]
            if count == 0:
                lines.append(f"Hạng {name} đã hết vé." if vi else f"{name} is sold out.")
            else:
                lines.append(f"Hạng {name} còn {count} vé." if vi else
                             f"{name} has {count} ticket{'s' if count != 1 else ''} left.")
            observed.add("availability")
        else:
            return INCOMPLETE[lang]
    if intent not in observed:
        return INCOMPLETE[lang]
    return "\n".join(dict.fromkeys(lines))
