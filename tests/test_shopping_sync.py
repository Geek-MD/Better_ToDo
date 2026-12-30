"""Regression tests for synchronizing the built-in Shopping List."""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from ical.calendar_stream import IcsCalendarStream

from custom_components.better_todo.const import CONF_SHOPPING_SYNC_SOURCES
from custom_components.better_todo.shopping_sync import ShoppingSync, er
from custom_components.better_todo.shopping_suggestions import PurchaseHistory
from custom_components.better_todo.store import BetterTodoListStore
from custom_components.better_todo.todo import _EMPTY_ICS, ShoppingListTodoListEntity
from homeassistant.components.todo import TodoItemStatus, TodoListEntityFeature
from homeassistant.exceptions import HomeAssistantError

NOW = datetime(2026, 12, 2, tzinfo=UTC)


@pytest.mark.asyncio
async def test_all_import_sources_offer_amount_review_without_duplicates(shopping_sync, tmp_path):
    restart, _, _, _, hass = shopping_sync
    local, sync = await restart()
    local._purchase_history = PurchaseHistory(BetterTodoListStore(hass, tmp_path / "history.json"))
    today = datetime.now(UTC).date()
    from datetime import timedelta
    await local._purchase_history.async_refresh(today, {
        str(day): {"key": "leche", "summary": "Leche", "day": (today - timedelta(days=day)).isoformat(),
                   "quantity": "2", "unit": "L"}
        for day in (1, 2, 3)
    }, set(), set())
    await sync._async_run(NOW)
    suggestions = local.extra_state_attributes["shopping_edit_suggestions"]
    assert len(suggestions) == 2  # Both Alexa Devices and Bring use the same import path.
    assert len(local.sync_items()) == 2
    await local._async_resolve_shopping_suggestion(suggestions[0]["id"], True)
    await local._async_resolve_shopping_suggestion(suggestions[1]["id"], False)
    await sync._async_run(NOW)
    assert len(local.sync_items()) == 2
    assert local.extra_state_attributes["shopping_edit_suggestions"] == []


@pytest.fixture
def shopping_sync(tmp_path, mock_hass, monkeypatch):
    """Set up a real Better ToDo calendar, with two simulated external entities."""
    sources = {
        "alexa": SimpleNamespace(entity_id="todo.alexa", platform="alexa_devices", domain="todo"),
        "bring": SimpleNamespace(entity_id="todo.bring", platform="bring", domain="todo"),
    }
    registry = SimpleNamespace(async_get=sources.get)
    monkeypatch.setattr(er, "async_get", lambda _hass: registry, raising=False)
    mock_hass.config.path = lambda path: str(tmp_path / path)
    mock_hass.states.get.return_value = SimpleNamespace(
        state="1", attributes={"supported_features": TodoListEntityFeature.UPDATE_TODO_ITEM}
    )
    entry = SimpleNamespace(options={CONF_SHOPPING_SYNC_SOURCES: list(sources)})
    store = BetterTodoListStore(mock_hass, tmp_path / "shopping.ics")
    items = {
        source.entity_id: [{"uid": "milk", "summary": "Leche", "status": "needs_action"}]
        for source in sources.values()
    }
    writes = []

    async def call(domain, service, data, **kwargs):
        assert domain == "todo"
        entity = data["entity_id"]
        if service == "get_items":
            return {entity: {"items": [item.copy() for item in items[entity]]}}
        assert service == "update_item"
        writes.append(data.copy())
        match = next(item for item in items[entity] if item["uid"] == data["item"])
        match["status"] = data["status"]

    mock_hass.services.async_call = AsyncMock(side_effect=call)

    async def restart():
        calendar = IcsCalendarStream.calendar_from_ics(await store.async_load() or _EMPTY_ICS)
        local = ShoppingListTodoListEntity(store, calendar, "Shopping List", "shopping")
        local.hass = mock_hass
        await local.async_update()
        sync = ShoppingSync(mock_hass, entry, local)
        return local, sync

    return restart, items, writes, entry, mock_hass


@pytest.mark.asyncio
async def test_sources_are_independent_and_reopened_uid_is_a_new_purchase(shopping_sync):
    restart, items, writes, entry, _ = shopping_sync
    local, sync = await restart()
    await sync._async_run(NOW)
    first, second = local._attr_todo_items
    assert first.summary == second.summary == "Leche"
    assert first.uid != second.uid
    assert first.description is None
    details = local.extra_state_attributes["task_details"][first.uid]
    assert (details["category"], details["quantity_value"], details["unit"]) == (
        "dairy_eggs", "1", "L",
    )

    local, sync = await restart()
    await sync._async_run(NOW)
    assert [item.uid for item in local._attr_todo_items] == [first.uid, second.uid]
    await local.async_update_todo_item(replace(first, summary="Leche entera", status=TodoItemStatus.COMPLETED))
    await sync._async_run(NOW)
    await sync._async_run(NOW)
    assert writes == [{"entity_id": "todo.alexa", "item": "milk", "status": "completed"}]
    assert items["todo.bring"][0]["status"] == "needs_action"

    entry.options[CONF_SHOPPING_SYNC_SOURCES] = ["bring"]
    items["todo.alexa"][0]["status"] = "needs_action"
    await sync._async_run(NOW)
    assert len(local._attr_todo_items) == 2
    entry.options[CONF_SHOPPING_SYNC_SOURCES].append("alexa")
    await sync._async_run(NOW)
    assert len(local._attr_todo_items) == 3
    assert local._attr_todo_items[-1].uid not in (first.uid, second.uid)


@pytest.mark.asyncio
async def test_completion_retries_after_restart(shopping_sync):
    restart, items, writes, _, hass = shopping_sync
    local, sync = await restart()
    await sync._async_run(NOW)
    first = local._attr_todo_items[0]
    await local.async_update_todo_item(replace(first, status=TodoItemStatus.COMPLETED))
    normal_call = hass.services.async_call.side_effect

    async def fail_completion(domain, service, data, **kwargs):
        if service == "update_item":
            raise HomeAssistantError("temporary failure")
        return await normal_call(domain, service, data, **kwargs)

    hass.services.async_call.side_effect = fail_completion
    await sync._async_run(NOW)
    assert items["todo.alexa"][0]["status"] == "needs_action"
    assert sync.retains_completion(first.uid)
    hass.services.async_call.side_effect = normal_call
    _, sync = await restart()
    await sync._async_run(NOW)
    assert writes == [{"entity_id": "todo.alexa", "item": "milk", "status": "completed"}]
    assert not sync.retains_completion(first.uid)


@pytest.mark.asyncio
async def test_interrupted_import_reuses_the_reserved_uid(shopping_sync, monkeypatch):
    restart, _, _, _, _ = shopping_sync
    local, sync = await restart()
    save = sync._store.async_store

    async def interrupt(content):
        if '"phase": "open"' in content:
            raise OSError("cannot save the import confirmation")
        await save(content)

    monkeypatch.setattr(sync._store, "async_store", interrupt)
    await sync._async_run(NOW)
    original_uids = [item.uid for item in local._attr_todo_items]
    local, sync = await restart()
    await sync._async_run(NOW)
    assert original_uids == [item.uid for item in local._attr_todo_items]
