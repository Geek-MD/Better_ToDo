"""Exercise bidirectional sync against simulated Home Assistant list providers."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from ical.calendar_stream import IcsCalendarStream

from custom_components.better_todo.const import CONF_SHOPPING_SYNC_TARGETS, CONF_TASK_SYNC_TARGETS
from custom_components.better_todo.list_sync import ListSync, dt_util, er
from custom_components.better_todo.store import BetterTodoListStore
from custom_components.better_todo.todo import (
    _EMPTY_ICS,
    BetterTodoListEntity,
    ShoppingListTodoListEntity,
)
from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntityFeature
from homeassistant.exceptions import HomeAssistantError

NOW = datetime(2026, 12, 6, tzinfo=UTC)


@pytest.fixture
def linked_lists(tmp_path, mock_hass, monkeypatch):
    destinations = {
        "amazon-id": SimpleNamespace(entity_id="todo.amazon", domain="todo", platform="alexa_devices"),
        "apple-id": SimpleNamespace(entity_id="todo.apple", domain="todo", platform="local_todo"),
    }
    registry = SimpleNamespace(async_get=destinations.get)
    monkeypatch.setattr(er, "async_get", lambda _hass: registry, raising=False)
    mock_hass.config.path = lambda path: str(tmp_path / path)
    features = TodoListEntityFeature
    mock_hass.states.get.side_effect = lambda entity: SimpleNamespace(
        state="1", attributes={"supported_features": (
            features.CREATE_TODO_ITEM | features.UPDATE_TODO_ITEM
            | features.DELETE_TODO_ITEM
            | (features.SET_DESCRIPTION_ON_ITEM if "apple" in entity else 0)
        )},
    )
    remote = {"todo.amazon": {}, "todo.apple": {}}
    writes = []
    interrupted = set()

    async def call(domain, service, data, **kwargs):
        assert domain == "todo"
        entity = data["entity_id"]
        items = remote[entity]
        if service == "get_items":
            statuses = data.get("status", ["needs_action"])
            return {entity: {"items": [
                item.copy() for item in items.values() if item["status"] in statuses
            ]}}
        writes.append((service, data.copy()))
        if service == "add_item":
            uid = f"external-{len(writes)}"
            title = data["item"].capitalize() if "amazon" in entity else data["item"]
            items[uid] = {"uid": uid, "summary": title, "status": "needs_action"}
            if entity in interrupted:
                interrupted.remove(entity)
                raise HomeAssistantError("Provider stored the item but lost the acknowledgement")
            return
        if service == "remove_item":
            del items[data["item"]]
            return
        assert service == "update_item"
        item = items[data["item"]]
        if "rename" in data:
            item["summary"] = data["rename"].capitalize() if "amazon" in entity else data["rename"]
        for field in ("status", "description"):
            if field in data:
                item[field] = data[field]

    mock_hass.services.async_call = AsyncMock(side_effect=call)

    async def restart(*, shopping):
        cls = ShoppingListTodoListEntity if shopping else BetterTodoListEntity
        option = CONF_SHOPPING_SYNC_TARGETS if shopping else CONF_TASK_SYNC_TARGETS
        store = BetterTodoListStore(mock_hass, tmp_path / "local.ics")
        calendar = IcsCalendarStream.calendar_from_ics(await store.async_load() or _EMPTY_ICS)
        local = cls(store, calendar, "Local", "local")
        local.hass = mock_hass
        await local.async_update()
        sync = ListSync(
            mock_hass, SimpleNamespace(options={option: list(destinations)}), local,
            key="local", shopping=shopping, option=option,
        )
        return local, sync

    return restart, destinations, remote, writes, interrupted


@pytest.mark.asyncio
async def test_shopping_fans_out_and_recovers_an_unconfirmed_create(linked_lists):
    restart, destinations, remote, writes, interrupted = linked_lists
    local, sync = await restart(shopping=True)
    await local.async_create_todo_item(TodoItem(summary="Bebidas #2", description="Nota privada"))
    await local.async_create_todo_item(TodoItem(summary="Bebidas #2"))
    interrupted.add("todo.apple")
    await sync._async_run(NOW)
    assert [item["summary"] for item in remote["todo.amazon"].values()] == ["Bebidas (2)"] * 2

    local, sync = await restart(shopping=True)
    await sync._async_run(NOW)
    assert [item["summary"] for item in remote["todo.apple"].values()] == ["Bebidas (2)"] * 2
    assert len([entry for entry in writes if entry[0] == "add_item"]) == 4
    assert all("description" not in payload for _, payload in writes)

    # The registry ID follows a renamed entity. The previous entity ID is unused.
    destinations["apple-id"].entity_id = "todo.apple_renamed"
    remote["todo.apple_renamed"] = remote.pop("todo.apple")
    first = next(iter(local.sync_items().values()))
    await local.async_update_todo_item(replace(first, summary="Bebidas (3)"))
    await sync._async_run(NOW)
    assert [item["summary"] for item in remote["todo.apple_renamed"].values()] == [
        "Bebidas (3)", "Bebidas (2)",
    ]
    apple_first = next(iter(remote["todo.apple_renamed"].values()))
    apple_first["status"] = "completed"
    await sync._async_run(NOW)
    await sync._async_run(NOW)
    assert local.sync_items()[first.uid].status == TodoItemStatus.COMPLETED
    assert next(iter(remote["todo.amazon"].values()))["status"] == "completed"


@pytest.mark.asyncio
async def test_tasks_exchange_notes_only_where_supported(linked_lists):
    restart, _, remote, writes, _ = linked_lists
    local, sync = await restart(shopping=False)
    await local.async_create_todo_item(TodoItem(
        summary="Informe !2", description="[category:Work]\n\nRevisar borrador",
    ))
    await sync._async_run(NOW)
    apple = next(iter(remote["todo.apple"].values()))
    amazon = next(iter(remote["todo.amazon"].values()))
    assert apple["description"] == "Revisar borrador"
    assert "description" not in amazon
    apple.update(summary="Informe final", description="Enviar el viernes")
    await sync._async_run(NOW)
    await sync._async_run(NOW)
    uid, task = next(iter(local.sync_items().items()))
    assert (task.summary, task.description) == ("Informe final", "Enviar el viernes")
    assert local.extra_state_attributes["task_priorities"][uid] == 2
    assert local.extra_state_attributes["task_details"][uid]["category"] == "Work"
    assert amazon["summary"] == "Informe final"
    assert len([entry for entry in writes if entry[0] == "add_item"]) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("shopping", [True, False])
async def test_missing_amazon_export_retries_after_restart(linked_lists, monkeypatch, shopping):
    restart, _, remote, writes, _ = linked_lists
    now = NOW
    monkeypatch.setattr(dt_util, "now", lambda: now)
    local, sync = await restart(shopping=shopping)
    await local.async_create_todo_item(TodoItem(summary="Bebidas #2" if shopping else "Informe"))
    services = sync._hass.services.async_call
    original = services.side_effect
    missing_markers = []

    async def fail_before_creation(domain, service, data, **kwargs):
        if service == "add_item" and data["entity_id"] == "todo.amazon" and not missing_markers:
            missing_markers.append(data["item"])
            raise HomeAssistantError("Amazon rejected the request before writing")
        return await original(domain, service, data, **kwargs)

    services.side_effect = fail_before_creation
    await sync._async_run(now)
    assert remote["todo.amazon"] == {}
    assert len(remote["todo.apple"]) == 1
    if shopping:
        # 1.5.0 recorded the marker but had no retry deadline.
        uid = next(iter(local.sync_items()))
        old_link = {key: value for key, value in sync._links["amazon-id"][uid].items()
                    if key != "retry_after"}
        await sync._save_link("amazon-id", uid, old_link)

    # The destination journal survives a restart and allows time for late visibility.
    local, sync = await restart(shopping=shopping)
    await sync._async_run(now)
    assert remote["todo.amazon"] == {}
    now += timedelta(minutes=5)
    await sync._async_run(now)
    assert [item["summary"] for item in remote["todo.amazon"].values()] == [
        "Bebidas (2)" if shopping else "Informe",
    ]
    amazon_adds = [
        data["item"] for method, data in writes
        if method == "add_item" and data["entity_id"] == "todo.amazon"
    ]
    assert amazon_adds == missing_markers

    # A late arrival of the first attempt is removed without touching another item.
    remote["todo.amazon"]["late"] = {
        "uid": "late", "summary": missing_markers[0].capitalize(), "status": "needs_action",
    }
    await sync._async_run(now)
    assert len(remote["todo.amazon"]) == 1
    assert "late" not in remote["todo.amazon"]
    assert len(remote["todo.apple"]) == 1
