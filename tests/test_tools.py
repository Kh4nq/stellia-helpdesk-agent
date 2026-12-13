import inspect
import json

import pytest

from helpdesk import tools


ORDER = {"order_id": "DEMO-01", "phone": "00001"}


def test_exact_order_match_returns_only_status():
    assert tools.lookup_order(**ORDER) == {"ok": True, "status": "confirmed"}
    assert tools.dispatch_tool("lookup_order", ORDER) == {"ok": True, "status": "confirmed"}


@pytest.mark.parametrize("order_id, phone", [
    ("DEMO-01", "00002"),  # Another valid booking's phone
    ("DEMO-99", "00001"),
    ("DEMO-01", "1"),
    ("demo-01", "00001"),
])
def test_no_match_never_discloses_order_existence(order_id, phone):
    result = tools.dispatch_tool("lookup_order", {"order_id": order_id, "phone": phone})
    assert result == {"ok": False, "error": "no_match"}


@pytest.mark.parametrize("category, alias, count", [
    ("standing", "Orbit", 24),
    ("vip", "Lunar", 3),
    ("standard", "Star", 0),
])
def test_inventory_including_sold_out(category, alias, count):
    expected = {"ok": True, "category": category, "remaining": count}
    for label in (category, alias, f" {alias.upper()} ", category.upper()):
        assert tools.normalize_category(label) == category
        assert tools.lookup_inventory(label) == expected
        assert tools.dispatch_tool("lookup_inventory", {"category": label}) == expected


def test_unknown_category_is_not_sold_out():
    assert tools.dispatch_tool("lookup_inventory", {"category": "balcony"}) == {
        "ok": False, "error": "unknown_category"
    }


@pytest.mark.parametrize("name, arguments", [
    ("lookup_order", {}),
    ("lookup_order", {"order_id": "DEMO-01"}),
    ("lookup_order", {"phone": "00001"}),
    ("lookup_order", {**ORDER, "phone": None}),
    ("lookup_order", {**ORDER, "phone": 1}),
    ("lookup_order", {**ORDER, "phone": ""}),
    ("lookup_order", {**ORDER, "phone": "00 001"}),
    ("lookup_order", {**ORDER, "order_id": False}),
    ("lookup_order", {**ORDER, "order_id": ""}),
    ("lookup_order", {**ORDER, "path": "other.json"}),
    ("lookup_inventory", {}),
    ("lookup_inventory", {"category": ["vip"]}),
    ("lookup_inventory", {"category": "   "}),
    ("lookup_inventory", {"category": "vip", "quantity": 1}),
    ("lookup_inventory", None),
])
def test_invalid_arguments_rejected_before_file_access(name, arguments, monkeypatch, tmp_path):
    monkeypatch.setattr(tools, "DATA_DIR", tmp_path)
    assert tools.dispatch_tool(name, arguments) == {"ok": False, "error": "invalid_arguments"}


def test_only_registered_tools_are_callable():
    assert tools.dispatch_tool("normalize_category", {"category": "Star"}) == {
        "ok": False, "error": "unknown_tool"
    }


def test_tool_definitions_match_dispatch_and_function_signatures():
    assert len(tools.TOOL_DEFINITIONS) == 2
    names = set()
    for definition in tools.TOOL_DEFINITIONS:
        assert definition["type"] == "function"
        spec = definition["function"]
        names.add(spec["name"])
        schema, function = tools.REGISTRY[spec["name"]]
        params = spec["parameters"]
        assert spec["description"]
        assert params == schema.model_json_schema()
        assert params["type"] == "object"
        assert params["additionalProperties"] is False
        assert set(params["required"]) == set(params["properties"]) == set(inspect.signature(function).parameters)
    assert names == set(tools.REGISTRY) == {"lookup_order", "lookup_inventory"}


def test_fixture_consistency_and_read_only_from_another_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    orders_path = tools.DATA_DIR / "orders.json"
    inventory_path = tools.DATA_DIR / "inventory.json"
    before = {path: path.read_bytes() for path in (orders_path, inventory_path)}
    orders = json.loads(before[orders_path])
    inventory = json.loads(before[inventory_path])
    assert len({order["order_id"] for order in orders}) == len(orders)
    assert set(inventory) == {"standing", "vip", "standard"}
    for order in orders:
        assert order["category"] in inventory
        assert order["phone"].startswith("0")
        assert tools.lookup_order(order["order_id"], order["phone"]) == {
            "ok": True, "status": order["status"]
        }
    for category, count in inventory.items():
        assert tools.lookup_inventory(category)["remaining"] == count
    assert before == {path: path.read_bytes() for path in before}
    assert not list(tmp_path.iterdir())


def test_unavailable_data_returns_safe_error(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "DATA_DIR", tmp_path)
    assert tools.dispatch_tool("lookup_order", ORDER) == {"ok": False, "error": "data_unavailable"}
