from typing import Literal

from pydantic import BaseModel, ConfigDict


class IntentClassification(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    intent: Literal[
        "order_status", "availability", "refund", "ticket_issue", "event_info", "other"
    ]
    order_id: str | None
    phone: str | None
