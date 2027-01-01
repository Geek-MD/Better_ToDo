"""Tests for the Better To-do integration-level setup."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call, patch

import pytest

from custom_components.better_todo.const import (
    CONF_COMPLETED_CLEANUP_ENABLED,
    CONF_COMPLETED_RETENTION_MONTHS,
    CONF_COMPLETED_RETENTION_WEEKS,
    CONF_SHOPPING_SYNC_SOURCES,
    CONF_STORAGE_KEY,
    CONF_TODO_LIST_NAME,
    DEFAULT_SHOPPING_LIST_KEY,
)


@pytest.mark.asyncio
async def test_async_setup_registers_static_path_and_panel(mock_hass):
    """async_setup must register the static path and the sidebar panel."""
    mock_http = MagicMock()
    mock_http.async_register_static_paths = AsyncMock()
    mock_hass.http = mock_http

    # Patch panel_custom.async_register_panel through the already-imported
    # reference in the better_todo package namespace.
    with patch(
        "custom_components.better_todo.panel_custom.async_register_panel",
        new_callable=AsyncMock,
    ) as mock_register, patch("custom_components.better_todo.add_extra_js_url") as mock_extra_js:
        from custom_components.better_todo import async_setup

        result = await async_setup(mock_hass, {})

    assert result is True

    # Static path registered via async_register_static_paths
    mock_http.async_register_static_paths.assert_called_once()
    call_args = mock_http.async_register_static_paths.call_args
    static_configs = call_args[0][0]
    static_config, icon_asset = static_configs
    bundle = Path(static_config.path)
    assert bundle.name == "better-todo-panel.js"
    fingerprint = sha256(bundle.read_bytes()).hexdigest()[:16]
    assert static_config.url_path == f"/better_todo_static/better-todo-panel.{fingerprint}.js"
    assert static_config.cache_headers is False
    assert Path(icon_asset.path).name == "better-todo-icon.js"
    assert Path(icon_asset.path).is_file()
    mock_extra_js.assert_called_once_with(mock_hass, icon_asset.url_path)

    # Panel registered
    mock_register.assert_called_once()
    kwargs = mock_register.call_args.kwargs
    assert kwargs["webcomponent_name"] == "better-todo-panel-v1710"
    assert kwargs["frontend_url_path"] == "better-todo"
    assert kwargs["sidebar_title"] == "Better ToDo"
    assert kwargs["sidebar_icon"] == "better-todo:logo"
    assert kwargs["js_url"] == static_config.url_path


@pytest.mark.asyncio
async def test_changed_panel_bytes_get_a_new_url_without_a_version_bump(
    mock_hass, tmp_path, monkeypatch
):
    """Updating the actual bundle changes the asset path that clients request."""
    from custom_components import better_todo

    bundle = tmp_path / "better-todo-panel.js"
    monkeypatch.setattr(better_todo, "_PANEL_BUNDLE", bundle)
    mock_hass.http.async_register_static_paths = AsyncMock()
    with patch.object(better_todo.panel_custom, "async_register_panel", new_callable=AsyncMock) as register:
        bundle.write_bytes(b"old panel")
        assert await better_todo.async_setup(mock_hass, {})
        bundle.write_bytes(b"new panel")
        assert await better_todo.async_setup(mock_hass, {})

    first, second = [call.kwargs["js_url"] for call in register.call_args_list]
    assert first != second
    assert "?" not in second


@pytest.mark.asyncio
async def test_assignee_directory_respects_list_access(mock_hass, monkeypatch):
    """List readers only get active human users and no auth details."""
    from custom_components.better_todo import _async_assignees, er

    registry = MagicMock()
    registry.async_get.return_value = SimpleNamespace(domain="todo", platform="better_todo")
    monkeypatch.setattr(er, "async_get", lambda _hass: registry, raising=False)
    mock_hass.auth.async_get_users = AsyncMock(return_value=[
        SimpleNamespace(id="human", name="Ana", is_active=True, system_generated=False),
        SimpleNamespace(id="system", name="System", is_active=True, system_generated=True),
        SimpleNamespace(id="inactive", name="Inactive", is_active=False, system_generated=False),
    ])
    connection = MagicMock()
    msg = {"id": 1, "entity_id": "todo.home"}
    connection.user.permissions.check_entity.return_value = False
    await _async_assignees(mock_hass, connection, msg)
    connection.send_error.assert_called_once()
    mock_hass.auth.async_get_users.assert_not_called()

    connection.user.permissions.check_entity.return_value = True
    await _async_assignees(mock_hass, connection, msg)
    connection.send_result.assert_called_once_with(1, [{"id": "human", "name": "Ana"}])


def test_list_settings_rename_and_update_cleanup(mock_hass, monkeypatch):
    """Update the registry name and entry options without changing the storage key."""
    from custom_components.better_todo import _async_list_settings, er

    registry = MagicMock()
    monkeypatch.setattr(er, "async_get", lambda _hass: registry, raising=False)
    entity = SimpleNamespace(
        domain="todo", platform="better_todo", config_entry_id="home-entry",
        unique_id="home-entry", name=None,
    )
    registry.async_get.return_value = entity
    entry = SimpleNamespace(
        entry_id="home-entry", domain="better_todo", title="Home",
        data={CONF_STORAGE_KEY: "home", CONF_TODO_LIST_NAME: "Home"},
        options={CONF_COMPLETED_RETENTION_MONTHS: 2},
    )
    mock_hass.config_entries.async_get_entry.return_value = entry
    mock_hass.states.get.return_value = SimpleNamespace(attributes={"friendly_name": "Home"})
    connection = MagicMock()
    msg = {"id": 1, "entity_id": "todo.home"}

    connection.user.is_admin = False
    _async_list_settings(mock_hass, connection, msg)
    connection.send_error.assert_called_once_with(1, "unauthorized", "Administrator access is required")
    registry.async_get.assert_not_called()

    connection.user.is_admin = True
    _async_list_settings(mock_hass, connection, msg)
    connection.send_result.assert_called_once_with(1, {
        "name": "Home", "cleanup_enabled": True, "retention_months": 2, "shared_cleanup": False,
        "sync_targets": [], "external_lists": [],
    })
    mock_hass.config_entries.async_update_entry.assert_not_called()

    _async_list_settings(mock_hass, connection, {
        **msg, "settings": {"name": "Household", "cleanup_enabled": False},
    })
    registry.async_update_entity.assert_called_once_with("todo.home", name="Household")
    mock_hass.config_entries.async_update_entry.assert_called_once_with(
        entry, title="Household", data={CONF_STORAGE_KEY: "home", CONF_TODO_LIST_NAME: "Household"},
        options={CONF_COMPLETED_RETENTION_MONTHS: 2, CONF_COMPLETED_CLEANUP_ENABLED: False},
    )

    registry.async_update_entity.reset_mock()
    mock_hass.config_entries.async_update_entry.reset_mock()
    entity.unique_id = f"better_todo_{DEFAULT_SHOPPING_LIST_KEY}"
    _async_list_settings(mock_hass, connection, {
        **msg, "entity_id": "todo.shopping", "settings": {"name": "Groceries", "retention_months": 3},
    })
    registry.async_update_entity.assert_called_once_with("todo.shopping", name="Groceries")
    mock_hass.config_entries.async_update_entry.assert_called_once_with(
        entry, options={CONF_COMPLETED_RETENTION_MONTHS: 3},
    )
    assert connection.send_result.call_args.args[1]["shared_cleanup"] is True

    mock_hass.config_entries.async_update_entry.reset_mock()
    _async_list_settings(mock_hass, connection, {**msg, "settings": {"retention_weeks": 2}})
    mock_hass.config_entries.async_update_entry.assert_called_once_with(
        entry, options={CONF_COMPLETED_RETENTION_MONTHS: 2, CONF_COMPLETED_RETENTION_WEEKS: 2},
    )
    entry.options = {CONF_COMPLETED_RETENTION_MONTHS: 2, CONF_COMPLETED_RETENTION_WEEKS: 2}
    _async_list_settings(mock_hass, connection, msg)
    assert connection.send_result.call_args.args[1]["retention_weeks"] == 2
    mock_hass.config_entries.async_update_entry.reset_mock()
    _async_list_settings(mock_hass, connection, {**msg, "settings": {"retention_months": 1}})
    mock_hass.config_entries.async_update_entry.assert_called_once_with(
        entry, options={CONF_COMPLETED_RETENTION_MONTHS: 1},
    )
    assert "retention_weeks" not in connection.send_result.call_args.args[1]

    entity.platform = "local_todo"
    _async_list_settings(mock_hass, connection, {**msg, "settings": {"name": "Invalid"}})
    assert connection.send_error.call_args.args[1] == "not_found"
    assert registry.async_update_entity.call_count == 1


def test_shopping_sync_configuration_keeps_stable_source_ids(mock_hass, monkeypatch):
    from custom_components.better_todo import _async_list_settings, er
    from homeassistant.components.todo import TodoListEntityFeature

    entries = {
        "todo.shopping": SimpleNamespace(
            domain="todo", platform="better_todo", unique_id=f"better_todo_{DEFAULT_SHOPPING_LIST_KEY}",
            name=None, config_entry_id="host",
        ),
        "todo.alexa": SimpleNamespace(
            domain="todo", platform="alexa_devices", id="stable-alexa", entity_id="todo.alexa",
            name=None, original_name="Alexa shopping", disabled_by=None,
        ),
        "todo.tasks": SimpleNamespace(
            domain="todo", platform="caldav", id="stable-tasks", entity_id="todo.tasks",
            name="Tasks", disabled_by=None,
        ),
    }
    registry = SimpleNamespace(async_get=entries.get, entities=entries)
    monkeypatch.setattr(er, "async_get", lambda _hass: registry, raising=False)
    entry = SimpleNamespace(domain="better_todo", title="Home", options={})
    mock_hass.config_entries.async_get_entry.return_value = entry
    mock_hass.states.get.side_effect = lambda entity_id: SimpleNamespace(
        state="0", attributes={"supported_features": (
            TodoListEntityFeature.UPDATE_TODO_ITEM if entity_id == "todo.alexa" else 0
        )}
    )
    connection = MagicMock()
    msg = {"id": 1, "entity_id": "todo.shopping"}
    _async_list_settings(mock_hass, connection, msg)
    lists = connection.send_result.call_args.args[1]["external_lists"]
    assert [(item["entity_id"], item["can_sync"]) for item in lists] == [
        ("todo.alexa", True), ("todo.tasks", False),
    ]
    assert all(item["link_blocked"] == "not_writable" for item in lists)

    _async_list_settings(mock_hass, connection, {
        **msg, "settings": {CONF_SHOPPING_SYNC_SOURCES: ["todo.alexa"]},
    })
    mock_hass.config_entries.async_update_entry.assert_called_once_with(
        entry, options={CONF_SHOPPING_SYNC_SOURCES: ["stable-alexa"]},
    )
    _async_list_settings(mock_hass, connection, {
        **msg, "settings": {CONF_SHOPPING_SYNC_SOURCES: ["todo.tasks"]},
    })
    assert connection.send_error.call_args.args[1] == "invalid_source"
    assert mock_hass.config_entries.async_update_entry.call_count == 1


@pytest.mark.parametrize("shopping_option", ["shopping_sync_sources", "shopping_sync_targets"])
def test_two_way_configuration_reserves_each_external_list_for_one_local_list(
    mock_hass, monkeypatch, shopping_option,
):
    from custom_components.better_todo import _async_list_settings, er
    from custom_components.better_todo.const import CONF_TASK_SYNC_TARGETS
    from homeassistant.components.todo import TodoListEntityFeature

    task = SimpleNamespace(
        domain="todo", platform="better_todo", unique_id="home", config_entry_id="home", name=None,
    )
    external = SimpleNamespace(
        id="stable-alexa", entity_id="todo.renamed", domain="todo", platform="alexa_devices",
        translation_key="todo", name="Alexa tasks", disabled_by=None,
    )
    registry = SimpleNamespace(
        entities={"todo.home": task, external.entity_id: external},
        async_get={"todo.home": task, external.id: external}.get,
    )
    monkeypatch.setattr(er, "async_get", lambda _hass: registry, raising=False)
    current = SimpleNamespace(domain="better_todo", entry_id="home", title="Home", options={})
    reserved = [external.id, "keep-shopping"] if shopping_option == CONF_SHOPPING_SYNC_SOURCES else [external.id]
    shopping = SimpleNamespace(entry_id="shop", options={shopping_option: reserved})
    mock_hass.config_entries.async_get_entry.return_value = current
    mock_hass.config_entries.async_entries.return_value = [current, shopping]
    mock_hass.states.get.return_value = SimpleNamespace(state="0", attributes={
        "supported_features": TodoListEntityFeature.CREATE_TODO_ITEM | TodoListEntityFeature.UPDATE_TODO_ITEM,
    })
    connection = MagicMock()
    msg = {"id": 1, "entity_id": "todo.home", "settings": {"sync_targets": [external.id]}}

    _async_list_settings(mock_hass, connection, {"id": 1, "entity_id": "todo.home"})
    blocked = connection.send_result.call_args.args[1]["external_lists"][0]
    assert blocked["sync_kind"] == "tasks"
    if shopping_option == CONF_SHOPPING_SYNC_SOURCES:
        assert blocked["can_link"]
        assert blocked["moves_from_shopping"]
        _async_list_settings(mock_hass, connection, msg)
        assert mock_hass.config_entries.async_update_entry.call_args_list == [
            call(shopping, options={CONF_SHOPPING_SYNC_SOURCES: ["keep-shopping"]}),
            call(current, options={CONF_TASK_SYNC_TARGETS: [external.id]}),
        ]
        connection.send_error.assert_not_called()
        return

    assert not blocked["can_link"]
    assert blocked["link_blocked"] == "in_use"

    _async_list_settings(mock_hass, connection, msg)
    assert connection.send_error.call_args.args[1] == "invalid_target"
    mock_hass.config_entries.async_update_entry.assert_not_called()

    shopping.options.clear()
    _async_list_settings(mock_hass, connection, msg)
    mock_hass.config_entries.async_update_entry.assert_called_once_with(
        current, options={CONF_TASK_SYNC_TARGETS: [external.id]},
    )
    linked = connection.send_result.call_args.args[1]["external_lists"][0]
    assert linked["entity_id"] == "todo.renamed"
    assert linked["can_link"]
    assert linked["link_blocked"] is None


@pytest.mark.asyncio
async def test_remove_renamed_list_uses_original_storage_key(mock_hass, tmp_path):
    """Removing a renamed list only removes its original data file."""
    from custom_components.better_todo import async_remove_entry

    mock_hass.config.path = lambda filename: str(tmp_path / Path(filename).name)
    original = tmp_path / "better_todo.old.ics"
    other = tmp_path / "better_todo.new.ics"
    original.touch()
    other.touch()
    entry = SimpleNamespace(unique_id=None, data={CONF_STORAGE_KEY: "old", CONF_TODO_LIST_NAME: "New"})
    await async_remove_entry(mock_hass, entry)
    assert not original.exists()
    assert other.exists()


def test_external_integrations_report_saved_and_pending_links(mock_hass, monkeypatch):
    from homeassistant.components.todo import TodoListEntityFeature

    from custom_components.better_todo import _async_external_integrations, _async_list_settings, er

    local = SimpleNamespace(
        domain="todo", platform="better_todo", entity_id="todo.casa", config_entry_id="home",
        unique_id="home", name="Casa", disabled_by=None,
    )
    bring = SimpleNamespace(
        domain="todo", platform="bring", entity_id="todo.supermercado", id="bring-id",
        name="Supermercado", disabled_by=None,
    )
    caldav = SimpleNamespace(
        domain="todo", platform="caldav", entity_id="todo.recordatorios", id="caldav-id",
        name="Recordatorios", disabled_by=None,
    )
    entities = [local, bring, caldav]
    lookup = {entity.entity_id: entity for entity in entities}
    lookup.update({bring.id: bring, caldav.id: caldav})
    registry = SimpleNamespace(entities={entity.entity_id: entity for entity in entities}, async_get=lookup.get)
    monkeypatch.setattr(er, "async_get", lambda _hass: registry, raising=False)
    entry = SimpleNamespace(
        domain="better_todo", entry_id="home", unique_id=None, title="Casa",
        options={"task_sync_targets": [bring.id]},
    )
    mock_hass.config_entries.async_get_entry.return_value = entry
    mock_hass.config_entries.async_entries.side_effect = lambda domain=None: [entry] if domain else [
        entry, SimpleNamespace(domain="caldav"), SimpleNamespace(domain="bring"),
    ]
    mock_hass.config_entries.async_update_entry.side_effect = lambda entry, **changes: setattr(
        entry, "options", changes["options"],
    )
    mock_hass.states.get.return_value = SimpleNamespace(state="0", attributes={
        "supported_features": TodoListEntityFeature.CREATE_TODO_ITEM | TodoListEntityFeature.UPDATE_TODO_ITEM,
    })
    connection = MagicMock()

    def inventory():
        _async_external_integrations(mock_hass, connection, {"id": 1})
        return connection.send_result.call_args.args[1]

    def set_link(enabled):
        _async_list_settings(mock_hass, connection, {
            "id": 2, "entity_id": local.entity_id,
            "sync_link": {"external_id": caldav.id, "mode": "two_way", "enabled": enabled},
        })

    data = inventory()
    assert data["detected"] == ["bring", "caldav"]
    assert {"integration": "alexa_devices", "internal": True} in data["catalog"]
    assert data["external_lists"][0]["links"][0]["local_name"] == "Casa"
    assert data["external_lists"][1]["links"] == []
    set_link(True)
    assert entry.options["task_sync_targets"] == [bring.id, caldav.id]
    assert inventory()["external_lists"][1]["links"][0]["local_id"] == local.entity_id
    set_link(False)
    assert entry.options["task_sync_targets"] == [bring.id]
    assert inventory()["external_lists"][1]["links"] == []
    connection.send_error.assert_not_called()


@pytest.mark.asyncio
async def test_native_sidebar_modern_panel_storage_preserves_other_overrides(mock_hass, monkeypatch):
    from homeassistant.components import frontend

    from custom_components.better_todo.native_sidebar import (
        async_native_todo_visible,
        async_set_native_todo_visible,
    )

    monkeypatch.setattr(frontend, "DATA_PANELS_CONFIG", "panel_config", raising=False)
    monkeypatch.setattr(frontend, "DATA_PANELS_STORE", "panel_store", raising=False)
    monkeypatch.setattr(frontend, "PANELS_SAVE_DELAY", 10, raising=False)
    store = MagicMock()
    mock_hass.data = {"panel_config": {"todo": {"icon": "mdi:list-box"}}, "panel_store": store}

    await async_set_native_todo_visible(mock_hass, False)
    assert not async_native_todo_visible(mock_hass)
    save = store.async_delay_save.call_args.args[0]
    assert save()["todo"] == {"icon": "mdi:list-box", "show_in_sidebar": False}
    await async_set_native_todo_visible(mock_hass, True)
    assert async_native_todo_visible(mock_hass)
    assert save()["todo"] == {"icon": "mdi:list-box", "show_in_sidebar": True}


@pytest.mark.asyncio
async def test_native_sidebar_settings_websocket_requires_admin_and_preserves_native_route(mock_hass):
    from homeassistant.components import frontend

    from custom_components.better_todo import _async_native_todo_sidebar

    panel = SimpleNamespace(component_name="todo", sidebar_title="todo")
    mock_hass.data = {frontend.DATA_PANELS: {"todo": panel}}
    connection = MagicMock()
    connection.user.is_admin = False
    await _async_native_todo_sidebar(mock_hass, connection, {"id": 1, "visible": False})
    assert connection.send_error.call_args.args[1] == "unauthorized"
    assert panel.sidebar_title == "todo"

    connection.user.is_admin = True
    await _async_native_todo_sidebar(mock_hass, connection, {"id": 2, "visible": False})
    connection.send_result.assert_called_with(2, {"visible": False})
    assert panel.sidebar_title is None
    await _async_native_todo_sidebar(mock_hass, connection, {"id": 3})
    connection.send_result.assert_called_with(3, {"visible": False})
    await _async_native_todo_sidebar(mock_hass, connection, {"id": 4, "visible": True})
    connection.send_result.assert_called_with(4, {"visible": True})
    assert mock_hass.data[frontend.DATA_PANELS]["todo"] is panel
    assert panel.sidebar_title == "todo"


@pytest.mark.asyncio
async def test_panel_preferences_are_saved_per_user_and_legacy_does_not_overwrite(mock_hass, monkeypatch):
    import asyncio

    from custom_components.better_todo import panel_preferences

    mock_hass.data = {}
    fake_store = MagicMock(async_load=AsyncMock(return_value=None), async_save=AsyncMock())

    class FakeStore:
        @classmethod
        def __class_getitem__(cls, _item):
            return lambda *_args, **_kwargs: fake_store

    monkeypatch.setattr(panel_preferences, "Store", FakeStore)
    first = MagicMock(user=SimpleNamespace(id="first"))
    second_device = MagicMock(user=SimpleNamespace(id="first"))
    other_user = MagicMock(user=SimpleNamespace(id="second"))
    command = panel_preferences.async_panel_preferences

    await command(mock_hass, first, {"id": 1, "legacy": {"theme": "teal"}})
    await asyncio.gather(
        command(mock_hass, first, {"id": 2, "changes": {"completion_minutes": 20}}),
        command(mock_hass, second_device, {"id": 3, "changes": {"hide_completed": True}}),
    )
    await command(mock_hass, second_device, {"id": 4, "legacy": {"theme": "brown", "hide_completed": False}})
    expected = {"theme": "teal", "completion_minutes": 20, "hide_completed": True}
    second_device.send_result.assert_called_with(4, expected)
    await command(mock_hass, other_user, {"id": 5})
    other_user.send_result.assert_called_with(5, {})
    assert fake_store.async_save.call_args.args[0] == {"first": expected}

    # A new instance reads the exact preferences that were saved to disk.
    fake_store.async_load.return_value = fake_store.async_save.call_args.args[0]
    mock_hass.data = {}
    await command(mock_hass, second_device, {"id": 6})
    second_device.send_result.assert_called_with(6, expected)
