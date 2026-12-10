"""The Better To-do integration."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import panel_custom, websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv, entity_registry as er

from .const import (
    CONF_AUTO_LINK_ALEXA_SHOPPING,
    CONF_COMPLETED_CLEANUP_ENABLED,
    CONF_COMPLETED_RETENTION_MONTHS,
    CONF_SHOPPING_SYNC_SOURCES,
    CONF_SHOPPING_SYNC_TARGETS,
    CONF_STORAGE_KEY,
    CONF_TASK_SYNC_TARGETS,
    CONF_TODO_LIST_NAME,
    DEFAULT_COMPLETED_RETENTION_MONTHS,
    DEFAULT_SHOPPING_LIST_KEY,
    DEFAULT_SHOPPING_LIST_NAME,
    DOMAIN,
    STORAGE_PATH,
)
from .external_lists import (
    ALEXA_DEVICES,
    ALEXA_DIRECT,
    ALEXA_REQUIREMENTS,
    alexa_list_kind,
    is_direct_alexa,
    is_external_list,
)
from .list_sync import supports_list_sync
from .shopping_sync import supports_shopping_sync
from .store import BetterTodoListStore

PLATFORMS: list[Platform] = [Platform.TODO]
_PANEL_BUNDLE = Path(__file__).parent / "frontend" / "better-todo-panel.js"
_SIDEBAR_ICON_BUNDLE = _PANEL_BUNDLE.with_name("better-todo-icon.js")
_SIDEBAR_ICON_URL = "/better_todo_static/better-todo-icon.js"

CONFIG_SCHEMA = vol.Schema({}, extra=vol.ALLOW_EXTRA)  # required by hassfest when async_setup is defined

type BetterTodoConfigEntry = ConfigEntry[BetterTodoListStore]


@websocket_api.websocket_command({"type": "better_todo/alexa_status"})
@callback
def _async_alexa_status(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the current Alexa connection type without exposing account data."""
    if not connection.user.is_admin:
        connection.send_error(msg["id"], "unauthorized", "Administrator access is required")
        return

    official = bool(hass.config_entries.async_entries(ALEXA_DEVICES))
    direct = next(
        (entry for entry in hass.config_entries.async_entries(DOMAIN) if entry.unique_id == ALEXA_DIRECT),
        None,
    )
    connection.send_result(msg["id"], {"official": official, "direct": direct is not None})


@websocket_api.websocket_command(
    {"type": "better_todo/assignees", "entity_id": cv.entity_id}
)
@websocket_api.async_response
async def _async_assignees(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return the display names and IDs available for a Better To-do list."""
    entity_id = msg.get("entity_id")
    if not isinstance(entity_id, str):
        connection.send_error(msg["id"], "invalid_format", "Entity ID is required")
        return
    entry = er.async_get(hass).async_get(entity_id)
    if (
        not entry
        or entry.domain != "todo"
        or entry.platform != DOMAIN
        or is_direct_alexa(entry)
        or not connection.user.permissions.check_entity(entity_id, POLICY_READ)
    ):
        connection.send_error(msg["id"], "unauthorized", "List is not accessible")
        return
    connection.send_result(
        msg["id"],
        [
            {"id": user.id, "name": user.name or user.id}
            for user in await hass.auth.async_get_users()
            if user.is_active and not user.system_generated
        ],
    )


@websocket_api.websocket_command({
    vol.Required("type"): "better_todo/list_settings",
    vol.Required("entity_id"): cv.entity_id,
    vol.Optional("settings"): {
        vol.Optional("name"): vol.All(str, str.strip, vol.Length(min=1)),
        vol.Optional("cleanup_enabled"): bool,
        vol.Optional("retention_months"): vol.All(int, vol.Range(min=1), vol.Coerce(int)),
        vol.Optional(CONF_SHOPPING_SYNC_SOURCES): [cv.entity_id],
        vol.Optional("sync_targets"): [str],
    },
})
@callback
def _async_list_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Read or update an existing Better To-do list without reloading it."""
    if not connection.user.is_admin:
        connection.send_error(msg["id"], "unauthorized", "Administrator access is required")
        return

    entity_id = msg["entity_id"]
    registry = er.async_get(hass)
    entity = registry.async_get(entity_id)
    if (
        entity is None or entity.domain != "todo" or entity.platform != DOMAIN
        or not entity.config_entry_id
    ):
        connection.send_error(msg["id"], "not_found", "Better To-do list not found")
        return
    entry = hass.config_entries.async_get_entry(entity.config_entry_id)
    shopping = entity.unique_id == f"{DOMAIN}_{DEFAULT_SHOPPING_LIST_KEY}"
    if (
        entry is None or entry.domain != DOMAIN
        or (not shopping and entity.unique_id != entry.entry_id)
    ):
        connection.send_error(msg["id"], "not_found", "Better To-do list configuration not found")
        return

    state = hass.states.get(entity_id)
    original_name = DEFAULT_SHOPPING_LIST_NAME if shopping else entry.title
    friendly_name = state.attributes.get("friendly_name") if state is not None else None
    name = entity.name or friendly_name or original_name
    options = dict(entry.options)
    target_option = CONF_SHOPPING_SYNC_TARGETS if shopping else CONF_TASK_SYNC_TARGETS
    entries = hass.config_entries.async_entries(DOMAIN)
    task_targets = {
        source_id for other in entries for source_id in other.options.get(CONF_TASK_SYNC_TARGETS, [])
    }
    reserved_targets = {
        source_id
        for other in entries
        for key in (CONF_SHOPPING_SYNC_TARGETS, CONF_TASK_SYNC_TARGETS)
        if other.entry_id != entry.entry_id or key != target_option
        for source_id in other.options.get(key, [])
    }
    reserved_sources = {
        source_id
        for other in entries if not shopping or other.entry_id != entry.entry_id
        for source_id in other.options.get(CONF_SHOPPING_SYNC_SOURCES, [])
    }
    reserved_ids = reserved_targets | reserved_sources
    moved_sources: set[str] = set()
    if settings := msg.get("settings"):
        if "sync_targets" in settings:
            previous_targets = set(options.get(target_option, []))
            target_ids: list[str] = []
            for target_id in dict.fromkeys(settings["sync_targets"]):
                target = registry.async_get(target_id)
                if (
                    not target or target.id != target_id or not is_external_list(target)
                    or target.id in reserved_targets
                    or (target.id in reserved_sources and (shopping or alexa_list_kind(target) != "tasks"))
                    or (target.id not in previous_targets and (
                        alexa_list_kind(target) == ("tasks" if shopping else "shopping")
                        or not supports_list_sync(hass.states.get(target.entity_id))
                    ))
                ):
                    connection.send_error(
                        msg["id"], "invalid_target", "Choose an available external list supporting creation and updates",
                    )
                    return
                target_ids.append(target.id)
            if not shopping:
                moved_sources = set(target_ids) & reserved_sources
                if current_sources := options.get(CONF_SHOPPING_SYNC_SOURCES):
                    options[CONF_SHOPPING_SYNC_SOURCES] = [
                        source for source in current_sources if source not in moved_sources
                    ]
            options[target_option] = target_ids
            if shopping:
                options.pop(CONF_AUTO_LINK_ALEXA_SHOPPING, None)
            if shopping and CONF_SHOPPING_SYNC_SOURCES in options:
                options[CONF_SHOPPING_SYNC_SOURCES] = [
                    source for source in options[CONF_SHOPPING_SYNC_SOURCES] if source not in target_ids
                ]
        if CONF_SHOPPING_SYNC_SOURCES in settings:
            if not shopping:
                connection.send_error(msg["id"], "invalid_source", "Choose a writable external to-do list")
                return
            enabled_ids: list[str] = []
            previous = set(options.get(CONF_SHOPPING_SYNC_SOURCES, []))
            for source_id in dict.fromkeys(settings[CONF_SHOPPING_SYNC_SOURCES]):
                source = registry.async_get(source_id)
                if not source or not is_external_list(source) or is_direct_alexa(source) or source.id in reserved_ids or (
                    source.id not in previous and (
                        alexa_list_kind(source) == "tasks"
                        or not supports_shopping_sync(hass.states.get(source_id))
                    )
                ):
                    connection.send_error(msg["id"], "invalid_source", "Choose a writable external to-do list")
                    return
                if source.id not in options.get(CONF_SHOPPING_SYNC_TARGETS, []):
                    enabled_ids.append(source.id)
            options[CONF_SHOPPING_SYNC_SOURCES] = enabled_ids
            options.pop(CONF_AUTO_LINK_ALEXA_SHOPPING, None)
        if "cleanup_enabled" in settings:
            options[CONF_COMPLETED_CLEANUP_ENABLED] = settings["cleanup_enabled"]
        if "retention_months" in settings:
            options[CONF_COMPLETED_RETENTION_MONTHS] = settings["retention_months"]

        changes: dict[str, Any] = {"options": options}
        if "name" in settings and settings["name"] != name:
            name = settings["name"]
            registry.async_update_entity(entity_id, name=name)
            if not shopping:
                changes.update(title=name, data={**entry.data, CONF_TODO_LIST_NAME: name})
        if moved_sources:
            for other in entries:
                if other.entry_id == entry.entry_id:
                    continue
                sources = other.options.get(CONF_SHOPPING_SYNC_SOURCES, [])
                if moved_sources.intersection(sources):
                    hass.config_entries.async_update_entry(other, options={
                        **other.options,
                        CONF_SHOPPING_SYNC_SOURCES: [source for source in sources if source not in moved_sources],
                    })
        hass.config_entries.async_update_entry(entry, **changes)

    result = {
        "name": name,
        "cleanup_enabled": options.get(CONF_COMPLETED_CLEANUP_ENABLED, True),
        "retention_months": options.get(
            CONF_COMPLETED_RETENTION_MONTHS, DEFAULT_COMPLETED_RETENTION_MONTHS
        ),
        "shared_cleanup": shopping,
    }
    enabled = set(options.get(CONF_SHOPPING_SYNC_SOURCES, [])) if shopping else set()
    targets = set(options.get(target_option, []))
    other_kind = "tasks" if shopping else "shopping"
    result["sync_targets"] = list(options.get(target_option, []))
    external_lists = []
    for item in registry.entities.values():
        if not is_external_list(item) or item.disabled_by:
            continue
        kind = alexa_list_kind(item)
        state = hass.states.get(item.entity_id)
        moves_from_shopping = not shopping and kind == "tasks" and item.id in reserved_sources
        link_blocked = None
        if item.id not in targets and kind != other_kind:
            if item.id in reserved_targets or (item.id in reserved_sources and not moves_from_shopping):
                link_blocked = "in_use"
            elif not supports_list_sync(state):
                link_blocked = "not_writable"
        external_lists.append({
            "id": item.id,
            "entity_id": item.entity_id,
            "name": item.name or item.original_name or item.entity_id,
            "integration": ALEXA_DIRECT if is_direct_alexa(item) else item.platform,
            "sync_kind": "tasks" if item.id in task_targets else kind,
            "enabled": item.id in enabled,
            "can_sync": item.id in enabled or (
                item.id not in reserved_ids and not is_direct_alexa(item)
                and kind != "tasks" and supports_shopping_sync(state)
            ),
            "bidirectional": item.id in targets,
            "can_link": item.id in targets or (kind != other_kind and link_blocked is None),
            "link_blocked": link_blocked,
            "moves_from_shopping": moves_from_shopping and item.id not in targets and link_blocked is None,
        })
    result["external_lists"] = external_lists
    connection.send_result(msg["id"], result)


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up the Better To-do integration (panel + static assets)."""
    bundle = await hass.async_add_executor_job(_PANEL_BUNDLE.read_bytes)
    fingerprint = sha256(bundle).hexdigest()[:16]
    # Change the path itself so caches that ignore query parameters can't serve
    # an older panel bundle after Home Assistant restarts on updated files.
    js_url = f"/better_todo_static/better-todo-panel.{fingerprint}.js"
    websocket_api.async_register_command(hass, _async_assignees)
    websocket_api.async_register_command(hass, _async_list_settings)
    websocket_api.async_register_command(hass, _async_alexa_status)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(url_path=js_url, path=str(_PANEL_BUNDLE), cache_headers=False),
            StaticPathConfig(url_path=_SIDEBAR_ICON_URL, path=str(_SIDEBAR_ICON_BUNDLE), cache_headers=False),
        ]
    )
    add_extra_js_url(hass, _SIDEBAR_ICON_URL)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path="better-todo",
        webcomponent_name="better-todo-panel-v170",
        sidebar_title="Better ToDo",
        sidebar_icon="better-todo:logo",
        require_admin=False,
        config={},
        js_url=js_url,
    )
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: BetterTodoConfigEntry
) -> bool:
    """Set up Better To-do from a config entry."""
    if entry.unique_id == ALEXA_DIRECT:
        if hass.config_entries.async_entries(ALEXA_DEVICES):
            entry.runtime_data = None
            await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
            return True
        from homeassistant.helpers.importlib import async_import_module
        from homeassistant.requirements import RequirementsNotFound, async_process_requirements

        try:
            await async_process_requirements(hass, DOMAIN, ALEXA_REQUIREMENTS)
        except RequirementsNotFound:
            raise ConfigEntryNotReady("Could not install the Amazon Alexa lists client") from None
        alexa = await async_import_module(hass, f"{__package__}.alexa")
        coordinator = alexa.AlexaListsCoordinator(hass, entry)
        await coordinator.async_config_entry_first_refresh()
        entry.runtime_data = coordinator
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        return True

    path = Path(
        hass.config.path(STORAGE_PATH.format(key=entry.data[CONF_STORAGE_KEY]))
    )
    store = BetterTodoListStore(hass, path)
    try:
        await store.async_load()
    except OSError as err:
        raise ConfigEntryNotReady(
            f"Failed to load Better To-do file {path}: {err}"
        ) from err

    entry.runtime_data = store
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: BetterTodoConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant, entry: ConfigEntry
) -> None:
    """Remove a config entry and its storage file."""
    if entry.unique_id == ALEXA_DIRECT:
        return
    key = entry.data[CONF_STORAGE_KEY]
    path = Path(hass.config.path(STORAGE_PATH.format(key=key)))
    await hass.async_add_executor_job(lambda: path.unlink(missing_ok=True))
