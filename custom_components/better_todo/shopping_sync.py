"""Import external shopping items and return local completions through HA."""
from __future__ import annotations

import asyncio
import datetime
import json
import logging
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, TypedDict
from uuid import uuid4

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntityFeature
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)

from .const import (
    CONF_SHOPPING_SYNC_SOURCES,
    CONF_SHOPPING_SYNC_TARGETS,
    DOMAIN,
    SHOPPING_SYNC_STORAGE_PATH,
)
from .store import BetterTodoListStore

if TYPE_CHECKING:
    from collections.abc import Callable

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import State

    from .todo import BetterTodoListEntity

_LOGGER = logging.getLogger(__name__)
_INTERVAL = datetime.timedelta(minutes=1)


class _Link(TypedDict):
    local_uid: str
    phase: Literal["importing", "open", "awaiting", "closed"]


def supports_shopping_sync(state: State | None) -> bool:
    """Check whether the entity currently advertises item updates."""
    return bool(
        state and (state.attributes.get("supported_features", 0)
                   & TodoListEntityFeature.UPDATE_TODO_ITEM)
    )


class ShoppingSync:
    """Keep selected external lists linked to the built-in Shopping List."""

    _sync_mode = "shopping-import-and-completion"

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, shopping: BetterTodoListEntity
    ) -> None:
        self._hass = hass
        self._entry = entry
        self._shopping = shopping
        self._store = BetterTodoListStore(
            hass, Path(hass.config.path(SHOPPING_SYNC_STORAGE_PATH))
        )
        self._sources: dict[str, dict[str, _Link]] | None = None
        self._lock = asyncio.Lock()
        self._timer: Callable[[], None] | None = None
        self._unwatch: Callable[[], None] | None = None
        self._watched: frozenset[str] = frozenset()
        self._stopped = False

    @property
    def _enabled_sources(self) -> list[str]:
        targets = self._entry.options.get(CONF_SHOPPING_SYNC_TARGETS, [])
        return [
            source for source in self._entry.options.get(CONF_SHOPPING_SYNC_SOURCES, [])
            if source not in targets
        ]

    @callback
    def async_start(self) -> None:
        """Watch configuration and reconcile periodically for missed events."""
        self._shopping.async_on_remove(self._entry.add_update_listener(self._async_options))
        self._shopping.async_on_remove(
            async_track_time_interval(self._hass, self._async_run, _INTERVAL)
        )
        self.async_request()

    async def _async_options(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.async_request()

    async def async_load(self) -> None:
        """Load persisted links before the Shopping List cleans up completed records."""
        if self._sources is None:
            raw = await self._store.async_load()
            sources = json.loads(raw) if raw else {}
            if not isinstance(sources, dict):
                raise ValueError("Expected a collection of shopping sync sources")
            self._sources = sources

    @callback
    def async_request(self, *_args: Any) -> None:
        """Coalesce changes before reading the source list."""
        if not self._stopped and self._timer is None and (self._enabled_sources or self._watched):
            self._timer = async_call_later(self._hass, 1, self._async_requested_run)

    async def _async_requested_run(self, now: datetime.datetime) -> None:
        self._timer = None
        await self._async_run(now)

    async def async_stop(self) -> None:
        """Detach from the source and wait for any in-flight write."""
        self._stopped = True
        if self._timer:
            self._timer()
            self._timer = None
        self._watch(frozenset())
        async with self._lock:
            pass

    def _watch(self, entity_ids: frozenset[str]) -> None:
        if entity_ids == self._watched:
            return
        if self._unwatch:
            self._unwatch()
        self._watched = entity_ids
        self._unwatch = (
            async_track_state_change_event(self._hass, list(entity_ids), self.async_request)
            if entity_ids else None
        )

    def retains_completion(self, local_uid: str) -> bool:
        """Keep linked completions until their external write succeeds."""
        if self._sources is None:
            return bool(self._enabled_sources)
        return any(
            link["local_uid"] == local_uid and link["phase"] in ("importing", "open")
            for links in self._sources.values() for link in links.values()
        )

    async def _async_run(self, _now: datetime.datetime) -> None:
        if self._lock.locked():
            return
        async with self._lock:
            if self._stopped or not self._enabled_sources:
                if not self._stopped:
                    _LOGGER.debug("Sync mode=%s skipped: no configured destinations", self._sync_mode)
                self._watch(frozenset())
                return
            registry = er.async_get(self._hass)
            entities = {
                source: entry.entity_id for source in self._enabled_sources
                if (entry := registry.async_get(source)) and entry.domain == "todo"
                and entry.platform != DOMAIN
            }
            _LOGGER.debug(
                "Sync mode=%s configured=%d resolved=%d",
                self._sync_mode, len(self._enabled_sources), len(entities),
            )
            self._watch(frozenset(entities.values()))
            try:
                await self.async_load()
            except (OSError, ValueError) as err:
                _LOGGER.warning("Could not read shopping sync links: %s", err)
                return
            for source, entity_id in entities.items():
                if self._stopped or source not in self._enabled_sources:
                    continue
                state = self._hass.states.get(entity_id)
                if not state or state.state in ("unavailable", "unknown") or not supports_shopping_sync(state):
                    _LOGGER.debug("Sync mode=%s destination=%s unavailable or read-only", self._sync_mode, entity_id)
                    continue
                try:
                    await self._async_reconcile(source, entity_id)
                except (HomeAssistantError, OSError, ValueError, TimeoutError) as err:
                    _LOGGER.warning("Shopping sync for %s will retry: %s", entity_id, err)

    async def _async_record(self, source: str, uid: str, link: _Link) -> None:
        assert self._sources is not None
        updated = {**self._sources, source: {**self._sources.get(source, {}), uid: link}}
        await self._store.async_store(json.dumps(updated))
        self._sources = updated

    async def _async_reconcile(self, source: str, entity_id: str) -> None:
        response = await self._hass.services.async_call(
            "todo", "get_items", {"entity_id": entity_id, "status": ["needs_action", "completed"]},
            blocking=True, return_response=True,
        )
        if response is None or entity_id not in response:
            return
        items = response[entity_id]["items"]
        # Older HA matches a service's item argument against both titles and UIDs.
        titles = {item.get("summary") for item in items}
        uid_counts = Counter(item.get("uid") for item in items)
        for item in items:
            if self._stopped or source not in self._enabled_sources:
                return
            uid = item.get("uid")
            if not uid or uid_counts[uid] != 1:
                continue
            assert self._sources is not None
            link = self._sources.get(source, {}).get(uid)
            status = item.get("status")
            if status == TodoItemStatus.COMPLETED:
                if link and (
                    link["phase"] == "awaiting"
                    or await self._shopping.async_is_synced_item_completed(link["local_uid"])
                ):
                    if link["phase"] != "closed":
                        await self._async_record(source, uid, {**link, "phase": "closed"})
                continue
            if status != TodoItemStatus.NEEDS_ACTION or not (title := (item.get("summary") or "").strip()):
                continue
            if link is None or link["phase"] == "closed":
                link = {"local_uid": uuid4().hex, "phase": "importing"}
                # Reserve the local UID first so a restart between writes cannot duplicate it.
                await self._async_record(source, uid, link)
            if link["phase"] == "importing":
                await self._shopping.async_import_sync_item(
                    TodoItem(uid=link["local_uid"], summary=title, status=TodoItemStatus.NEEDS_ACTION)
                )
                link = {**link, "phase": "open"}
                await self._async_record(source, uid, link)
            if (
                link["phase"] != "open"
                or uid in titles
                or not await self._shopping.async_is_synced_item_completed(link["local_uid"])
                or self._stopped
                or source not in self._enabled_sources
            ):
                continue
            try:
                await self._hass.services.async_call(
                    "todo", "update_item",
                    {"entity_id": entity_id, "item": uid, "status": TodoItemStatus.COMPLETED.value},
                    blocking=True,
                )
            except (HomeAssistantError, OSError, TimeoutError) as err:
                _LOGGER.warning("Shopping completion for %s will retry: %s", entity_id, err)
                continue
            # Wait for a completed read before treating a later reopening as a new purchase.
            await self._async_record(source, uid, {**link, "phase": "awaiting"})
            self.async_request()
