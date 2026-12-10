"""Control the native Home Assistant To-do panel's sidebar visibility."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components import frontend
from homeassistant.const import EVENT_PANELS_UPDATED
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

if TYPE_CHECKING:
    from homeassistant.core import Event

CONF_SHOW_NATIVE_TODO = "show_native_todo"
_STORAGE_KEY = "better_todo.sidebar"
_VISIBILITY = "show_in_sidebar"
_PATH = "todo"


def _panel_config(hass: HomeAssistant) -> dict[str, dict[str, Any]] | None:
    key = getattr(frontend, "DATA_PANELS_CONFIG", None)
    return hass.data.get(key) if key is not None else None


def _native_panel(hass: HomeAssistant) -> Any:
    panel = hass.data.get(frontend.DATA_PANELS, {}).get(_PATH)
    return panel if panel is not None and panel.component_name == _PATH else None


@callback
def async_native_todo_visible(hass: HomeAssistant) -> bool:
    """Return the configured sidebar preference."""
    panels = _panel_config(hass)
    if panels is not None:
        return bool(panels.get(_PATH, {}).get(_VISIBILITY, True))
    return bool(hass.data.get(_STORAGE_KEY, True))


@callback
def _async_apply_legacy_visibility(hass: HomeAssistant) -> None:
    if _STORAGE_KEY not in hass.data or (panel := _native_panel(hass)) is None:
        return
    # Older Home Assistant frontends use a null title to hide a sidebar entry.
    title = _PATH if hass.data[_STORAGE_KEY] else None
    if panel.sidebar_title != title:
        panel.sidebar_title = title
        hass.bus.async_fire(EVENT_PANELS_UPDATED)


async def async_setup_native_todo_sidebar(hass: HomeAssistant) -> None:
    """Restore the preference when using a frontend without panel overrides."""
    if _panel_config(hass) is not None:
        return
    if _STORAGE_KEY not in hass.data:
        saved = await Store[dict[str, bool]](hass, 1, _STORAGE_KEY).async_load()
        if saved and CONF_SHOW_NATIVE_TODO in saved:
            hass.data[_STORAGE_KEY] = saved[CONF_SHOW_NATIVE_TODO]

    @callback
    def panel_updated(_event: Event) -> None:
        _async_apply_legacy_visibility(hass)

    hass.bus.async_listen(EVENT_PANELS_UPDATED, panel_updated)
    _async_apply_legacy_visibility(hass)


async def async_set_native_todo_visible(hass: HomeAssistant, visible: bool) -> None:
    """Set the instance-wide sidebar preference without unloading the panel."""
    panels = _panel_config(hass)
    if panels is not None:
        # Use the same override and store as Home Assistant's panel settings.
        configured = dict(panels.get(_PATH, {}))
        if configured.get(_VISIBILITY) == visible:
            return
        configured[_VISIBILITY] = visible
        panels[_PATH] = configured
        hass.data[frontend.DATA_PANELS_STORE].async_delay_save(
            lambda: panels, frontend.PANELS_SAVE_DELAY,
        )
        hass.bus.async_fire(EVENT_PANELS_UPDATED)
        return

    await Store[dict[str, bool]](hass, 1, _STORAGE_KEY).async_save({CONF_SHOW_NATIVE_TODO: visible})
    hass.data[_STORAGE_KEY] = visible
    _async_apply_legacy_visibility(hass)
