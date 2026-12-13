"""Read-only lookups for one fictional concert."""

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ALIASES = {"orbit": "standing", "lunar": "vip", "star": "standard"}


def normalize_category(category: str) -> str:
    """Use the same canonical name for inventory lookup and repeat detection."""
    key = category.strip().lower()
    return ALIASES.get(key, key)


def lookup_order(order_id: str, phone: str) -> dict:
    """Return booking status only when both customer-supplied identifiers match."""
    orders = json.loads((DATA_DIR / "orders.json").read_text(encoding="utf-8"))
    for order in orders:
        if order["order_id"] == order_id and order["phone"] == phone:
            return {"ok": True, "status": order["status"]}
    return {"ok": False, "error": "no_match"}


def lookup_inventory(category: str) -> dict:
    """Return a synthetic category count, without live inventory or seat guarantees."""
    category = normalize_category(category)
    inventory = json.loads((DATA_DIR / "inventory.json").read_text(encoding="utf-8"))
    if category not in inventory:
        return {"ok": False, "error": "unknown_category"}
    return {"ok": True, "category": category, "remaining": inventory[category]}


class ToolArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class OrderArgs(ToolArgs):
    order_id: str = Field(pattern=r"^[A-Za-z0-9]+(-[A-Za-z0-9]+)*$", description="Exact booking ID")
    phone: str = Field(pattern=r"^[0-9]+$", description="Phone digits including leading zeros")


class InventoryArgs(ToolArgs):
    category: str = Field(
        pattern=r"\S",
        description="standing (Orbit), vip (Lunar) or standard (Star)",
    )


REGISTRY = {
    "lookup_order": (OrderArgs, lookup_order),
    "lookup_inventory": (InventoryArgs, lookup_inventory),
}

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": function.__doc__,
            "parameters": schema.model_json_schema(),
        },
    }
    for name, (schema, function) in REGISTRY.items()
]


def dispatch_tool(name: str, arguments: dict) -> dict:
    """Validate decoded arguments before running an allowlisted lookup."""
    if not isinstance(name, str) or name not in REGISTRY:
        return {"ok": False, "error": "unknown_tool"}
    schema, function = REGISTRY[name]
    try:
        validated = schema.model_validate(arguments)
    except ValidationError:
        return {"ok": False, "error": "invalid_arguments"}
    try:
        return function(**validated.model_dump())
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {"ok": False, "error": "data_unavailable"}
