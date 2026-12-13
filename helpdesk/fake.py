"""Small demo script for offline tests, with no network or provider fallback."""

import json
import re


def fake_chat(messages, *, json_schema=None, tools=None):
    question = next(m["content"] for m in messages if m["role"] == "user")
    categories = re.findall(r"\b(orbit|standing|lunar|vip|star|standard)\b", question, re.I)
    if json_schema is not None:
        order = re.search(r"\bDEMO-\d+\b", question)
        phone = re.search(r"\b0000\d\b", question)
        text = question.lower()
        if "refund" in text or re.search(r"\bhoàn (?:lại |trả )?(?:vé|tiền)\b", text):
            intent = "refund"
        elif "qr" in text:
            intent = "ticket_issue"
        elif order or "booking" in text or "order" in text:
            intent = "order_status"
        elif categories or "available" in text:
            intent = "availability"
        elif "concert" in text:
            intent = "event_info"
        else:
            intent = "other"
        fields = {"intent": intent, "order_id": order[0] if order else None,
                  "phone": phone[0] if phone else None}
        return {"content": json.dumps(fields)}

    fields = json.loads(messages[2]["content"].removeprefix("Classification: "))
    observations = [json.loads(m["content"]) for m in messages if m["role"] == "tool"]

    def propose(name, **args):
        call = {"id": f"demo_{len(observations) + 1}", "name": name, "args": args}
        return {"content": None, "tool_calls": [call]}

    if observations:
        last = observations[-1]
        # For "Star or Lunar", only check the alternative if the first sold out.
        if last.get("remaining") == 0 and len(categories) > len(observations):
            return propose("lookup_inventory", category=categories[len(observations)])
        lines = []
        for data in observations:
            if not data["ok"]:
                lines.append("No matching booking found." if data["error"] == "no_match" else "Which category?")
            elif "status" in data:
                lines.append(f"Booking status: {data['status']}.")
            elif data["remaining"] == 0:
                lines.append(f"{data['category']}: sold out.")
            else:
                lines.append(f"{data['category']}: {data['remaining']} tickets remaining.")
        return {"content": "\n".join(lines)}
    if fields["intent"] == "order_status":
        if fields["order_id"] and fields["phone"]:
            return propose("lookup_order", order_id=fields["order_id"], phone=fields["phone"])
        return {"content": "Please supply the missing identifiers."}
    if fields["intent"] == "availability":
        if categories:
            return propose("lookup_inventory", category=categories[0])
        return {"content": "Which category?"}
    return {"content": "I can only check booking status and ticket counts."}
