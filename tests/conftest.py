"""Shared pytest fixtures for Better To-do tests.

All Home Assistant stubs are registered here (at collection time) so that
importing any ``custom_components.better_todo.*`` module works without a
running HA instance.
"""
from __future__ import annotations

import datetime
import enum
import dataclasses
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

import pytest


# ---------------------------------------------------------------------------
# Register HA stubs BEFORE any test module imports
# ---------------------------------------------------------------------------

def _register_ha_stubs() -> None:
    """Insert minimal HomeAssistant stubs into sys.modules."""

    # --- homeassistant.const ---
    ha_const = types.ModuleType("homeassistant.const")

    class _Platform(str, enum.Enum):
        TODO = "todo"

    ha_const.Platform = _Platform
    ha_const.EVENT_PANELS_UPDATED = "panels_updated"
    sys.modules.setdefault("homeassistant.const", ha_const)

    # --- homeassistant.config_entries ---
    ha_cfg = types.ModuleType("homeassistant.config_entries")

    class ConfigEntry:
        unique_id = None
        runtime_data = None
        options = {}

        def __init_subclass__(cls, domain=None, **kw):
            cls._domain = domain

    class ConfigFlow:
        def __init_subclass__(cls, domain=None, **kw):
            cls._domain = domain

        async def async_step_user(self, user_input=None):
            raise NotImplementedError

        def async_create_entry(self, *, title, data, options=None):
            return {"type": "create_entry", "title": title, "data": data, "options": options or {}}

        def _async_current_entries(self):
            return []

        def async_show_form(self, *, step_id, data_schema, errors=None):
            return {"type": "form", "step_id": step_id, "errors": errors or {}, "data_schema": data_schema}

        def async_show_menu(self, *, step_id, menu_options):
            return {"type": "menu", "step_id": step_id, "menu_options": menu_options}

        def async_abort(self, *, reason):
            return {"type": "abort", "reason": reason}

        def _async_abort_entries_match(self, match):
            pass

    ha_cfg.ConfigEntry = ConfigEntry
    ha_cfg.ConfigFlow = ConfigFlow
    ha_cfg.ConfigFlowResult = dict
    ha_cfg.OptionsFlow = ConfigFlow
    sys.modules.setdefault("homeassistant.config_entries", ha_cfg)

    # --- homeassistant.exceptions ---
    ha_exc = types.ModuleType("homeassistant.exceptions")

    class ConfigEntryNotReady(Exception):
        pass

    ha_exc.ConfigEntryNotReady = ConfigEntryNotReady
    ha_exc.HomeAssistantError = type("HomeAssistantError", (Exception,), {})
    ha_exc.ServiceValidationError = type("ServiceValidationError", (ha_exc.HomeAssistantError,), {})
    sys.modules.setdefault("homeassistant.exceptions", ha_exc)

    # --- homeassistant.util ---
    ha_util = types.ModuleType("homeassistant.util")
    ha_util.slugify = lambda s: s.lower().replace(" ", "_")
    sys.modules.setdefault("homeassistant.util", ha_util)

    ha_util_dt = types.ModuleType("homeassistant.util.dt")
    ha_util_dt.now = lambda: datetime.datetime.now(datetime.timezone.utc)
    ha_util_dt.get_default_time_zone = lambda: datetime.timezone.utc
    sys.modules.setdefault("homeassistant.util.dt", ha_util_dt)

    # --- homeassistant.components.http ---
    ha_http = types.ModuleType("homeassistant.components.http")

    @dataclasses.dataclass
    class StaticPathConfig:
        url_path: str
        path: str
        cache_headers: bool = True

    ha_http.StaticPathConfig = StaticPathConfig
    sys.modules.setdefault("homeassistant.components.http", ha_http)

    ha_frontend = types.ModuleType("homeassistant.components.frontend")
    ha_frontend.DATA_PANELS = "frontend_panels"
    ha_frontend.add_extra_js_url = lambda *_args: None
    sys.modules.setdefault("homeassistant.components.frontend", ha_frontend)

    ha_storage = types.ModuleType("homeassistant.helpers.storage")

    class Store:
        def __class_getitem__(cls, _item):
            return cls

        def __init__(self, *args, **kwargs):
            pass

        async def async_load(self):
            return None

        async def async_save(self, data):
            pass

    ha_storage.Store = Store
    sys.modules.setdefault("homeassistant.helpers.storage", ha_storage)

    # --- homeassistant.components.panel_custom ---
    ha_panel_custom = types.ModuleType("homeassistant.components.panel_custom")

    async def _async_register_panel(*_a, **_kw):
        pass

    ha_panel_custom.async_register_panel = _async_register_panel
    sys.modules.setdefault(
        "homeassistant.components.panel_custom", ha_panel_custom
    )
    ha_ws = types.ModuleType("homeassistant.components.websocket_api")
    ha_ws.websocket_command = lambda _schema: lambda function: function
    ha_ws.async_response = lambda function: function
    ha_ws.async_register_command = lambda *_args: None
    sys.modules.setdefault("homeassistant.components.websocket_api", ha_ws)
    ha_permissions = types.ModuleType("homeassistant.auth.permissions.const")
    ha_permissions.POLICY_READ = "read"
    sys.modules.setdefault("homeassistant.auth.permissions.const", ha_permissions)

    # --- homeassistant.components.todo ---
    class TodoItemStatus(str, enum.Enum):
        NEEDS_ACTION = "needs_action"
        COMPLETED = "completed"

    @dataclasses.dataclass
    class TodoItem:
        summary: str | None = None
        uid: str | None = None
        status: "TodoItemStatus | None" = None
        due: "datetime.date | datetime.datetime | None" = None
        description: str | None = None
        completed: "datetime.datetime | None" = None

    class _IntFlag(int):
        def __or__(self, other):
            return _IntFlag(int(self) | int(other))

        def __ror__(self, other):
            return self.__or__(other)

    class TodoListEntityFeature:
        CREATE_TODO_ITEM = _IntFlag(1)
        DELETE_TODO_ITEM = _IntFlag(2)
        UPDATE_TODO_ITEM = _IntFlag(4)
        MOVE_TODO_ITEM = _IntFlag(8)
        SET_DUE_DATE_ON_ITEM = _IntFlag(16)
        SET_DUE_DATETIME_ON_ITEM = _IntFlag(32)
        SET_DESCRIPTION_ON_ITEM = _IntFlag(64)

    class TodoListEntity:
        _attr_todo_items = None
        _attr_has_entity_name = False
        _attr_should_poll = True
        _attr_supported_features = None
        _attr_name = None
        _attr_unique_id = None

        async def async_added_to_hass(self) -> None:
            pass

        def async_on_remove(self, callback):
            pass

        async def async_update_ha_state(self, force_refresh=False):
            if force_refresh:
                await self.async_update()

        async def async_update(self):
            pass

    todo_mod = types.ModuleType("homeassistant.components.todo")
    todo_mod.TodoItem = TodoItem
    todo_mod.TodoItemStatus = TodoItemStatus
    todo_mod.TodoListEntity = TodoListEntity
    todo_mod.TodoListEntityFeature = TodoListEntityFeature
    sys.modules.setdefault("homeassistant.components", types.ModuleType("homeassistant.components"))
    sys.modules.setdefault("homeassistant.components.todo", todo_mod)

    # --- homeassistant.core ---
    ha_core = types.ModuleType("homeassistant.core")
    ha_core.HomeAssistant = object

    class ServiceCall:
        def __init__(self, data):
            self.data = data

    ha_core.ServiceCall = ServiceCall
    ha_core.callback = lambda f: f
    sys.modules.setdefault("homeassistant.core", ha_core)

    # --- homeassistant.helpers.entity_platform ---
    ha_hep = types.ModuleType("homeassistant.helpers.entity_platform")
    ha_hep.AddEntitiesCallback = object

    class _FakePlatform:
        def async_register_entity_service(self, *a, **kw):
            pass

    ha_hep.async_get_current_platform = lambda: _FakePlatform()
    sys.modules.setdefault("homeassistant.helpers", types.ModuleType("homeassistant.helpers"))
    sys.modules.setdefault("homeassistant.helpers.entity_platform", ha_hep)
    ha_event = types.ModuleType("homeassistant.helpers.event")
    ha_event.async_track_time_interval = lambda *_args: lambda: None
    ha_event.async_track_state_change_event = lambda *_args: lambda: None
    ha_event.async_call_later = lambda *_args: lambda: None
    sys.modules.setdefault("homeassistant.helpers.event", ha_event)

    # --- homeassistant.helpers.config_validation ---
    ha_cv = types.ModuleType("homeassistant.helpers.config_validation")
    ha_cv.string = str
    ha_cv.entity_id = str
    ha_cv.date = datetime.date.fromisoformat
    ha_cv.datetime = datetime.datetime.fromisoformat
    sys.modules.setdefault("homeassistant.helpers.config_validation", ha_cv)
    sys.modules.setdefault(
        "homeassistant.helpers.entity_registry",
        types.ModuleType("homeassistant.helpers.entity_registry"),
    )

    # --- homeassistant (root) ---
    sys.modules.setdefault("homeassistant", types.ModuleType("homeassistant"))


_register_ha_stubs()


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def tmp_ics_path(tmp_path: Path) -> Path:
    """Return a temporary .ics file path."""
    return tmp_path / "better_todo.test_list.ics"


@pytest.fixture
def mock_hass():
    """Return a minimal mock HomeAssistant instance."""
    hass = MagicMock()
    hass.config.path = lambda *parts: str(Path(*parts))

    async def _executor(func, *args, **kwargs):
        return func(*args, **kwargs)

    hass.async_add_executor_job = _executor
    return hass

