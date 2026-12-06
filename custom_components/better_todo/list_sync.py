"""Bidirectional links between Better ToDo lists and external HA lists."""
from __future__ import annotations

import json
import logging
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntityFeature
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, LIST_SYNC_STORAGE_PATH, SHOPPING_SYNC_STORAGE_PATH
from .shopping_sync import ShoppingSync
from .store import BetterTodoListStore

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant, State

    from .todo import BetterTodoListEntity

_LOGGER = logging.getLogger(__name__)
_REQUIRED = TodoListEntityFeature.CREATE_TODO_ITEM | TodoListEntityFeature.UPDATE_TODO_ITEM
_MARKER_PREFIX = "BTD sync "


def supports_list_sync(state: State | None) -> bool:
    """Require creation and updates on the remote list."""
    return bool(state and (state.attributes.get("supported_features", 0) & _REQUIRED) == _REQUIRED)


class ListSync(ShoppingSync):
    """Reconcile per-destination links against the last synced item values."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, entity: BetterTodoListEntity,
        *, key: str, option: str, shopping: bool,
    ) -> None:
        super().__init__(hass, entry, entity)
        self._local = entity
        self._option = option
        self._is_shopping = shopping
        self._store = BetterTodoListStore(
            hass, Path(hass.config.path(LIST_SYNC_STORAGE_PATH.format(key=key)))
        )
        self._legacy = BetterTodoListStore(hass, Path(hass.config.path(SHOPPING_SYNC_STORAGE_PATH)))
        self._links: dict[str, dict[str, dict[str, Any]]] | None = None

    @property
    def _enabled_sources(self) -> list[str]:
        return self._entry.options.get(self._option, [])

    async def async_load(self) -> None:
        if self._links is None:
            raw = await self._store.async_load()
            parsed = json.loads(raw) if raw else {}
            if not isinstance(parsed, dict):
                raise ValueError("Expected a collection of list sync links")
            self._links = parsed

    def retains_completion(self, local_uid: str) -> bool:
        if not self._enabled_sources:
            return False
        if self._links is None:
            return True
        return any(
            (link := self._links.get(source, {}).get(local_uid))
            and link.get("local", {}).get("status") != TodoItemStatus.COMPLETED
            for source in self._enabled_sources
        )

    async def _save_link(self, source: str, uid: str, link: dict[str, Any]) -> None:
        assert self._links is not None
        updated = {**self._links, source: {**self._links.get(source, {}), uid: link}}
        await self._store.async_store(json.dumps(updated))
        self._links = updated

    def _active(self, source: str, entity_id: str) -> bool:
        if self._stopped or source not in self._enabled_sources:
            return False
        destination = er.async_get(self._hass).async_get(source)
        return bool(destination and destination.entity_id == entity_id
                    and destination.domain == "todo" and destination.platform != DOMAIN)

    async def _remote(self, entity_id: str) -> dict[str, dict[str, Any]] | None:
        response = await self._hass.services.async_call(
            "todo", "get_items", {"entity_id": entity_id}, blocking=True, return_response=True,
        )
        if response is None or entity_id not in response:
            return None
        items = response[entity_id]["items"]
        counts = Counter(item.get("uid") for item in items)
        titles = {item.get("summary") for item in items}
        # Older HA services can match the item argument against either title or UID.
        return {
            item["uid"]: item for item in items
            if item.get("uid") and counts[item["uid"]] == 1 and item["uid"] not in titles
        }

    def _snapshot(self, item: dict[str, Any], notes: bool) -> dict[str, str]:
        values = {
            "summary": item.get("summary") or "",
            "status": item.get("status") or TodoItemStatus.NEEDS_ACTION.value,
        }
        if notes:
            values["description"] = item.get("description") or ""
        return values

    def _local_snapshot(self, item: TodoItem, notes: bool) -> dict[str, str]:
        return self._snapshot({
            "summary": item.summary, "status": item.status, "description": item.description,
        }, notes)

    async def _write(self, entity_id: str, remote_uid: str, values: dict[str, str]) -> None:
        changes = {("rename" if key == "summary" else key): value for key, value in values.items()}
        await self._hass.services.async_call(
            "todo", "update_item", {"entity_id": entity_id, "item": remote_uid, **changes},
            blocking=True,
        )

    async def _finish_export(
        self, source: str, entity_id: str, uid: str, local: TodoItem | None,
        link: dict[str, Any], remote: dict[str, dict[str, Any]], notes: bool,
    ) -> None:
        marker = link["marker"]
        matches = [
            remote_uid for remote_uid, item in remote.items()
            if (item.get("summary") or "").casefold() == marker.casefold()
        ]
        remote_uid = link.get("remote_uid")
        if not remote_uid:
            if len(matches) != 1 or not self._active(source, entity_id):
                return
            remote_uid = matches[0]
            link = {**link, "remote_uid": remote_uid}
            # Commit the remote ID before replacing the temporary unique title.
            await self._save_link(source, uid, link)
        if remote_uid not in remote or not self._active(source, entity_id):
            return
        values = link.get("sent") or (
            self._local_snapshot(local, notes) if local is not None else link["initial"]
        )
        if (remote[remote_uid].get("summary") or "").casefold() == marker.casefold():
            if "sent" not in link:
                await self._save_link(source, uid, {**link, "sent": values})
            if not self._active(source, entity_id):
                return
            await self._write(entity_id, remote_uid, values)
        refreshed = await self._remote(entity_id)
        if refreshed and remote_uid in refreshed:
            current = self._snapshot(refreshed[remote_uid], notes)
            if current["summary"].casefold() != marker.casefold():
                await self._save_link(source, uid, {
                    "remote_uid": remote_uid, "local": values, "remote": current,
                })

    async def _sync_link(
        self, source: str, entity_id: str, uid: str, local: TodoItem,
        remote_item: dict[str, Any], link: dict[str, Any], notes: bool,
    ) -> None:
        local_values = self._local_snapshot(local, notes)
        remote_values = self._snapshot(remote_item, notes)
        outgoing: dict[str, str] = {}
        incoming: dict[str, str] = {}
        for key, local_value in local_values.items():
            if local_value != link["local"].get(key) or key in link.get("publish", []):
                if local_value != remote_values[key]:
                    outgoing[key] = local_value
            elif remote_values[key] != link["remote"].get(key):
                incoming[key] = remote_values[key]
        if incoming and self._active(source, entity_id):
            applied = await self._local.async_apply_sync_changes(uid, local, incoming)
            if applied is None:
                return
            # Completion can advance a recurring task. Keep its active copy open remotely.
            actual = self._local_snapshot(applied, notes)
            for key in incoming:
                if actual[key] != incoming[key]:
                    outgoing[key] = actual[key]
            local_values = actual
            if outgoing:
                link = {
                    **link, "local": local_values, "remote": remote_values, "publish": list(outgoing),
                }
                await self._save_link(source, uid, link)
        if outgoing and not self._active(source, entity_id):
            return
        if outgoing:
            await self._write(entity_id, link["remote_uid"], outgoing)
            refreshed = await self._remote(entity_id)
            if refreshed is None or link["remote_uid"] not in refreshed:
                return
            remote_values = self._snapshot(refreshed[link["remote_uid"]], notes)
        if (local_values != link["local"] or remote_values != link["remote"] or link.get("publish")):
            await self._save_link(source, uid, {
                **link, "local": local_values, "remote": remote_values, "publish": [],
            })

    async def _async_reconcile(self, source: str, entity_id: str) -> None:
        state = self._hass.states.get(entity_id)
        if not supports_list_sync(state):
            return
        assert self._links is not None
        features = state.attributes.get("supported_features", 0)
        notes = not self._is_shopping and bool(features & TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM)
        remote = await self._remote(entity_id)
        if remote is None:
            return
        all_legacy = json.loads(await self._legacy.async_load() or "{}") if self._is_shopping else {}
        legacy = all_legacy.get(source, {})
        local = self._local.sync_items()
        linked = self._links.get(source, {})
        claimed = {entry.get("remote_uid") for entry in linked.values()}
        for remote_uid, item in remote.items():
            if not self._active(source, entity_id):
                return
            if remote_uid in claimed or not (title := (item.get("summary") or "").strip()):
                continue
            if title.casefold().startswith(_MARKER_PREFIX.casefold()):
                continue
            prior = legacy.get(remote_uid)
            if item.get("status") != TodoItemStatus.NEEDS_ACTION and not prior:
                continue
            uid = prior["local_uid"] if prior else uuid4().hex
            # Persist the reservation before importing so a restart reuses the same local ID.
            if uid not in linked:
                await self._save_link(source, uid, {
                    "remote_uid": remote_uid, "imported": True, "importing": not (prior and uid in local),
                    "local": self._local_snapshot(local[uid], notes) if uid in local else {},
                    "remote": self._snapshot(item, notes),
                    "publish": (["status"] if prior and uid in local
                                and local[uid].status == TodoItemStatus.COMPLETED else []),
                })
        for uid, link in self._links.get(source, {}).items():
            if not self._active(source, entity_id):
                return
            external_item = remote.get(link.get("remote_uid", ""))
            try:
                if link.get("importing") and external_item:
                    await self._local.async_import_sync_item(TodoItem(
                        uid=uid, summary=external_item["summary"],
                        status=TodoItemStatus(external_item["status"]),
                        description=external_item.get("description") if notes else None,
                    ))
                    imported = self._local.sync_items()[uid]
                    await self._save_link(source, uid, {
                        **link, "importing": False, "local": self._local_snapshot(imported, notes),
                        "remote": self._snapshot(external_item, notes),
                    })
                elif "marker" in link:
                    await self._finish_export(source, entity_id, uid, local.get(uid), link, remote, notes)
                elif external_item and uid in local:
                    await self._sync_link(source, entity_id, uid, local[uid], external_item, link, notes)
            except (HomeAssistantError, OSError, ValueError, TimeoutError) as err:
                _LOGGER.warning("List sync for %s item %s will retry: %s", entity_id, uid, err)

        imported_uids = {
            uid for links in self._links.values() for uid, link in links.items() if link.get("imported")
        }
        imported_uids.update(link["local_uid"] for links in all_legacy.values() for link in links.values())
        for uid, item in self._local.sync_items().items():
            if not self._active(source, entity_id):
                return
            if uid in imported_uids or (
                uid in self._links.get(source, {}) and not self._links[source][uid].get("rejected")
            ):
                continue
            if item.status == TodoItemStatus.COMPLETED:
                continue
            marker = f"{_MARKER_PREFIX}{uuid4().hex}"
            link = {"marker": marker, "initial": self._local_snapshot(item, notes)}
            await self._save_link(source, uid, link)
            if not self._active(source, entity_id):
                await self._save_link(source, uid, {"rejected": True})
                return
            try:
                await self._hass.services.async_call(
                    "todo", "add_item", {"entity_id": entity_id, "item": marker}, blocking=True,
                )
            except ServiceValidationError:
                # Schema/feature validation rejected creation before the write.
                await self._save_link(source, uid, {"rejected": True})
                continue
            except (HomeAssistantError, OSError, TimeoutError) as err:
                _LOGGER.warning("Creation in %s is unconfirmed (marker %s): %s", entity_id, marker, err)
                continue
            refreshed = await self._remote(entity_id)
            if refreshed:
                await self._finish_export(source, entity_id, uid, item, link, refreshed, notes)
