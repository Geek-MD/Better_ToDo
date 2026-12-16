"""Persist panel preferences separately for each Home Assistant user."""
from __future__ import annotations

import asyncio
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store

_STORAGE_KEY = "better_todo.panel_preferences"
_THEMES = (
    "default", "orange", "red", "pink", "purple", "deep-purple", "indigo", "blue",
    "blue-grey", "cyan", "green", "teal", "grey", "brown", "high-contrast",
)
_PREFERENCES = {
    vol.Optional("theme"): vol.In(_THEMES),
    vol.Optional("hidden_lists"): [cv.entity_id],
    vol.Optional("hide_completed"): bool,
    vol.Optional("completion_enabled"): bool,
    vol.Optional("completion_minutes"): vol.All(int, vol.Range(min=1, max=9_007_199_254_740_991)),
}


class _PanelPreferences:
    def __init__(self, hass: HomeAssistant) -> None:
        self.store = Store[dict[str, dict[str, Any]]](
            hass, 1, _STORAGE_KEY, private=True, atomic_writes=True,
        )
        self.users: dict[str, dict[str, Any]] | None = None
        self.lock = asyncio.Lock()

    async def async_update(
        self, user_id: str, legacy: dict[str, Any], changes: dict[str, Any],
    ) -> dict[str, Any]:
        async with self.lock:
            if self.users is None:
                self.users = await self.store.async_load() or {}
            saved = self.users.get(user_id, {})
            # Migrate missing fields only so an older browser cannot replace
            # preferences already saved to this user's account.
            updated = {**legacy, **saved, **changes}
            if updated != saved:
                users = {**self.users, user_id: updated}
                await self.store.async_save(users)
                self.users = users
            return updated


@websocket_api.websocket_command({
    vol.Required("type"): "better_todo/panel_preferences",
    vol.Optional("legacy"): _PREFERENCES,
    vol.Optional("changes"): _PREFERENCES,
})
@websocket_api.async_response
async def async_panel_preferences(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any],
) -> None:
    """Read or update the authenticated user's panel preferences."""
    preferences = hass.data.get(_STORAGE_KEY)
    if preferences is None:
        preferences = hass.data[_STORAGE_KEY] = _PanelPreferences(hass)
    result = await preferences.async_update(
        connection.user.id, msg.get("legacy", {}), msg.get("changes", {}),
    )
    connection.send_result(msg["id"], result)
