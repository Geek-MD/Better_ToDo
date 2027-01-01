"""Exercise bidirectional sync against simulated Home Assistant list providers."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from ical.calendar_stream import IcsCalendarStream

from custom_components.better_todo.const import (
    CONF_SHOPPING_SYNC_TARGETS,
    CONF_TASK_SYNC_TARGETS,
)
from custom_components.better_todo.list_sync import ListSync, dt_util, er
from custom_components.better_todo.shopping_suggestions import PurchaseHistory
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
@pytest.mark.parametrize(("source", "direct"), [
    ("todo.amazon", False), ("todo.amazon", True), ("todo.apple", False),
])
@pytest.mark.parametrize("automatic", [False, True])
async def test_two_way_import_amount_review_preserves_links_and_updates_existing_remote(
    linked_lists, tmp_path, source, direct, automatic,
):
    restart, destinations, remote, writes, _ = linked_lists
    if direct:
        destinations["amazon-id"].platform = "better_todo"
        destinations["amazon-id"].unique_id = "alexa_direct:shop:entry:list"
    local, sync = await restart(shopping=True)
    if direct:
        sync._hass.config_entries.async_entries.return_value = []
    local._purchase_history = PurchaseHistory(BetterTodoListStore(local.hass, tmp_path / "history.json"))
    today = datetime.now(UTC).date()
    await local._purchase_history.async_refresh(today, {
        str(day): {"key": "leche", "summary": "Leche", "day": (today - timedelta(days=day)).isoformat(),
                   "quantity": "2", "unit": "L"}
        for day in (1, 2)
    }, set(), set())
    title = "Leche" if automatic else "Leche (1)"
    remote[source]["milk"] = {"uid": "milk", "summary": title, "status": "needs_action"}
    local._list_sync = sync
    await sync._async_run(NOW)
    if automatic:
        assert local.extra_state_attributes["shopping_edit_suggestions"] == []
        [uid] = local.sync_items()
    else:
        [suggestion] = local.extra_state_attributes["shopping_edit_suggestions"]
        uid = suggestion["uid"]
    count = len(local.sync_items())
    if not automatic:
        await local._async_resolve_shopping_suggestion(suggestion["id"], True)
    assert local.extra_state_attributes["task_details"][uid]["quantity_value"] == "2"
    writes.clear()
    await sync._async_run(NOW)
    await sync._async_run(NOW)
    assert len(local.sync_items()) == count
    assert uid in local.sync_items()
    assert len(remote[source]) == 1
    if not automatic:
        assert remote[source]["milk"]["summary"] == "Leche (2)"
    assert not any(service == "add_item" and data["entity_id"] == source for service, data in writes)
    assert local.extra_state_attributes["shopping_edit_suggestions"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("shopping", [True, False])
@pytest.mark.parametrize("direct", [False, True])
async def test_explicit_deletion_retries_linked_alexa_item_after_restart(linked_lists, shopping, direct):
    restart, destinations, remote, writes, _ = linked_lists
    local, sync = await restart(shopping=shopping)
    if direct:
        destinations["amazon-id"].platform = "better_todo"
        kind = "shop" if shopping else "todo"
        destinations["amazon-id"].unique_id = f"alexa_direct:{kind}:entry:list"
        sync._hass.config_entries.async_entries.return_value = []
    local._list_sync = sync
    await local.async_create_todo_item(TodoItem(summary="Leche"))
    uid = next(iter(local.sync_items()))
    await sync._async_run(NOW)
    alexa_uid = next(iter(remote["todo.amazon"]))
    remote["todo.amazon"]["unrelated"] = {
        "uid": "unrelated", "summary": "Leche", "status": "completed",
    }
    await local.async_delete_todo_items([uid])
    assert uid not in local.sync_items()

    hass = sync._hass
    provider = hass.services.async_call.side_effect

    async def fail_remove(domain, service, data, **kwargs):
        if service == "remove_item":
            raise HomeAssistantError("Alexa temporarily unavailable")
        return await provider(domain, service, data, **kwargs)

    hass.services.async_call.side_effect = fail_remove
    await sync._async_run(NOW)
    assert alexa_uid in remote["todo.amazon"]

    hass.services.async_call.side_effect = provider
    local, sync = await restart(shopping=shopping)
    await sync._async_run(NOW)
    await sync._async_run(NOW)
    assert not local.sync_items()
    assert set(remote["todo.amazon"]) == {"unrelated"}
    assert remote["todo.apple"]
    assert [data for method, data in writes if method == "remove_item"] == [
        {"entity_id": "todo.amazon", "item": alexa_uid},
    ]


@pytest.mark.asyncio
async def test_unsaved_local_deletion_does_not_delete_in_alexa(linked_lists):
    restart, _, remote, writes, _ = linked_lists
    local, sync = await restart(shopping=False)
    local._list_sync = sync
    await local.async_create_todo_item(TodoItem(summary="Keep me"))
    uid = next(iter(local.sync_items()))
    await sync._async_run(NOW)
    local._async_save = AsyncMock(side_effect=OSError("Save failed"))
    with pytest.raises(OSError, match="Save failed"):
        await local.async_delete_todo_items([uid])
    await local.async_update()
    assert uid in local.sync_items()
    local, sync = await restart(shopping=False)
    await sync._async_run(NOW)
    assert uid in local.sync_items()
    assert remote["todo.amazon"]
    assert not any(method == "remove_item" for method, _ in writes)


@pytest.mark.asyncio
@pytest.mark.parametrize("options", [{}, {"auto_link_alexa_shopping": True}])
async def test_alexa_sync_requires_an_explicit_destination(linked_lists, options):
    restart, _, remote, writes, _ = linked_lists
    local, sync = await restart(shopping=True)
    sync._entry.options = options
    await local.async_create_todo_item(TodoItem(summary="Leche"))

    await sync._async_run(NOW)
    assert not writes
    sync._hass.config_entries.async_update_entry.assert_not_called()

    sync._entry.options = {CONF_SHOPPING_SYNC_TARGETS: ["amazon-id"]}
    await sync._async_run(NOW)
    assert [item["summary"] for item in remote["todo.amazon"].values()] == ["Leche"]
    assert not remote["todo.apple"]

    sync._entry.options = {CONF_SHOPPING_SYNC_TARGETS: []}
    await local.async_create_todo_item(TodoItem(summary="Pan"))
    await sync._async_run(NOW)
    assert [item["summary"] for item in remote["todo.amazon"].values()] == ["Leche"]


@pytest.mark.asyncio
async def test_shopping_fans_out_and_recovers_an_unconfirmed_create(linked_lists):
    restart, destinations, remote, writes, interrupted = linked_lists
    local, sync = await restart(shopping=True)
    await local.async_create_todo_item(TodoItem(summary="Bebidas #2", description="Nota privada"))
    await local.async_create_todo_item(TodoItem(summary="Bebidas #2"))
    interrupted.add("todo.apple")
    await sync._async_run(NOW)
    assert [item["summary"] for item in remote["todo.amazon"].values()] == ["Bebidas (2)"] * 2
    assert [data["item"] for method, data in writes
            if method == "add_item" and data["entity_id"] == "todo.amazon"] == ["Bebidas (2)"] * 2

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
    failed_titles = []

    async def fail_before_creation(domain, service, data, **kwargs):
        if service == "add_item" and data["entity_id"] == "todo.amazon" and not failed_titles:
            failed_titles.append(data["item"])
            raise HomeAssistantError("Amazon rejected the request before writing")
        return await original(domain, service, data, **kwargs)

    services.side_effect = fail_before_creation
    await sync._async_run(now)
    assert remote["todo.amazon"] == {}
    assert len(remote["todo.apple"]) == 1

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
    assert amazon_adds == failed_titles
    assert len(remote["todo.apple"]) == 1


@pytest.mark.asyncio
async def test_alexa_recovers_legacy_export_when_marker_cannot_be_renamed(linked_lists, monkeypatch):
    restart, _, remote, writes, _ = linked_lists
    now = NOW
    monkeypatch.setattr(dt_util, "now", lambda: now)
    local, sync = await restart(shopping=True)
    await local.async_create_todo_item(TodoItem(summary="Bebidas #2"))
    uid = next(iter(local.sync_items()))
    marker = "BTD sync 12345678123456781234567812345678"
    remote["todo.amazon"]["old-marker"] = {
        "uid": "old-marker", "summary": marker.capitalize(), "status": "needs_action",
    }
    await sync.async_load()
    await sync._save_link("amazon-id", uid, {
        "marker": marker, "remote_uid": "old-marker",
    })

    await sync._async_run(now)
    assert "old-marker" in remote["todo.amazon"]
    now += timedelta(minutes=5)
    await sync._async_run(now)
    await sync._async_run(now)
    assert [item["summary"] for item in remote["todo.amazon"].values()] == ["Bebidas (2)"]
    assert [data["item"] for service, data in writes
            if service == "add_item" and data["entity_id"] == "todo.amazon"] == ["Bebidas (2)"]
    assert not any(service == "update_item" and data["entity_id"] == "todo.amazon"
                   for service, data in writes)
    assert len(remote["todo.apple"]) == 1


@pytest.mark.asyncio
async def test_alexa_recovers_direct_create_after_lost_confirmation_without_reexport(linked_lists):
    restart, _, remote, writes, interrupted = linked_lists
    local, sync = await restart(shopping=False)
    await local.async_create_todo_item(TodoItem(summary="Informe"))
    interrupted.add("todo.amazon")
    await sync._async_run(NOW)
    local, sync = await restart(shopping=False)
    await sync._async_run(NOW)
    assert [item["summary"] for item in remote["todo.amazon"].values()] == ["Informe"]
    assert len(local.sync_items()) == 1
    assert len([data for service, data in writes
                if service == "add_item" and data["entity_id"] == "todo.amazon"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("shopping", [True, False])
async def test_pending_legacy_export_does_not_block_other_local_items(
    linked_lists, monkeypatch, caplog, shopping,
):
    restart, _, remote, writes, _ = linked_lists
    now = NOW
    monkeypatch.setattr(dt_util, "now", lambda: now)
    local, sync = await restart(shopping=shopping)
    await local.async_create_todo_item(TodoItem(summary="Pendiente"))
    uid = next(iter(local.sync_items()))
    marker = "BTD sync 12345678123456781234567812345678"
    remote["todo.amazon"]["temporary"] = {
        "uid": "temporary", "summary": marker.capitalize(), "status": "needs_action",
    }
    await sync.async_load()
    await sync._save_link("amazon-id", uid, {
        "alexa_sent": {"summary": "Pendiente", "status": "needs_action"},
        "alexa_before": ["temporary"], "export_marker": marker,
        "alexa_acknowledged": True, "retry_after": (now + timedelta(minutes=15)).timestamp(),
    })
    await local.async_create_todo_item(TodoItem(summary="Otro elemento"))

    with caplog.at_level("DEBUG", logger="custom_components.better_todo.list_sync"):
        await sync._async_run(now)
    assert "temporary" in remote["todo.amazon"]
    assert [data["item"] for service, data in writes
            if service == "add_item" and data["entity_id"] == "todo.amazon"] == ["Otro elemento"]
    assert "Alexa export waiting for visibility destination=todo.amazon" in caplog.text
    assert "Alexa export confirmed" in caplog.text
    assert "Otro elemento" not in caplog.text

    now += timedelta(minutes=15)
    await sync._async_run(now)
    await sync._async_run(now)
    assert {item["summary"] for item in remote["todo.amazon"].values()} == {
        "Pendiente", "Otro elemento",
    }
