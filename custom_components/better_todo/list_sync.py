"""Bidirectional links between Better ToDo lists and external HA lists."""
from __future__ import annotations

import json
import logging
import re
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntityFeature
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .const import (
    CONF_AUTO_LINK_ALEXA_SHOPPING,
    CONF_SHOPPING_SYNC_SOURCES,
    CONF_SHOPPING_SYNC_TARGETS,
    CONF_TASK_SYNC_TARGETS,
    DOMAIN,
    LIST_SYNC_STORAGE_PATH,
    SHOPPING_SYNC_STORAGE_PATH,
)
from .external_lists import ALEXA_DEVICES, alexa_list_kind, is_alexa_list, is_direct_alexa, is_external_list
from .shopping_sync import ShoppingSync
from .store import BetterTodoListStore

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from datetime import datetime

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant, State

    from .todo import BetterTodoListEntity

_LOGGER = logging.getLogger(__name__)
_REQUIRED = TodoListEntityFeature.CREATE_TODO_ITEM | TodoListEntityFeature.UPDATE_TODO_ITEM
_MARKER_PREFIX = "BTD sync "
_MARKER_PATTERN = re.compile(r"BTD sync [0-9a-f]{32}", re.IGNORECASE)
_RETRY_SECONDS = 300
_ALEXA_ACK_RETRY_SECONDS = 900


def supports_list_sync(state: State | None) -> bool:
    """Require creation and updates on the remote list."""
    return bool(
        state and state.state not in ("unknown", "unavailable")
        and (state.attributes.get("supported_features", 0) & _REQUIRED) == _REQUIRED
    )


class ListSync(ShoppingSync):
    """Reconcile per-destination links against the last synced item values."""

    _sync_mode = "two-way"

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

    async def _async_run(self, now: datetime) -> None:
        if self._is_shopping and not self._stopped and self._entry.options.get(
            CONF_AUTO_LINK_ALEXA_SHOPPING
        ):
            self._link_default_alexa_shopping()
        await super()._async_run(now)

    def _link_default_alexa_shopping(self) -> None:
        """Persist a single unambiguous destination once Alexa is ready."""
        options = dict(self._entry.options)
        if CONF_SHOPPING_SYNC_TARGETS in options or options.get(CONF_SHOPPING_SYNC_SOURCES):
            return
        registry = er.async_get(self._hass)
        candidates = [
            entity for entity in registry.entities.values()
            if is_external_list(entity) and is_alexa_list(entity)
            and alexa_list_kind(entity) == "shopping" and not entity.disabled_by
            and (not is_direct_alexa(entity) or not self._hass.config_entries.async_entries(ALEXA_DEVICES))
        ]
        if official := [entity for entity in candidates if entity.platform == ALEXA_DEVICES]:
            candidates = official
        if len(candidates) != 1:
            return
        target = candidates[0]
        state = self._hass.states.get(target.entity_id)
        if state is None or state.state in ("unknown", "unavailable") or not supports_list_sync(state):
            return
        if any(
            target.id in entry.options.get(key, [])
            for entry in self._hass.config_entries.async_entries(DOMAIN)
            for key in (CONF_SHOPPING_SYNC_SOURCES, CONF_SHOPPING_SYNC_TARGETS, CONF_TASK_SYNC_TARGETS)
        ):
            return
        options.pop(CONF_AUTO_LINK_ALEXA_SHOPPING)
        options[CONF_SHOPPING_SYNC_TARGETS] = [target.id]
        self._hass.config_entries.async_update_entry(self._entry, options=options)
        _LOGGER.debug("Automatically linked Alexa shopping destination %s", target.entity_id)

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
            and (link.get("delete_requested") or link.get("local", {}).get("status") != TodoItemStatus.COMPLETED)
            for source in self._enabled_sources
        )

    @asynccontextmanager
    async def async_stage_alexa_deletions(self, uids: list[str]) -> AsyncIterator[None]:
        """Record explicit deletions before committing the local calendar."""
        if not self._enabled_sources:
            yield
            return
        async with self._lock:
            registry = er.async_get(self._hass)
            sources = [
                source for source in self._enabled_sources
                if (target := registry.async_get(source)) and is_alexa_list(target)
            ]
            if sources:
                await self.async_load()
                assert self._links is not None
                updated = dict(self._links)
                existing = self._local.sync_items().keys() & set(uids)
                for source in sources:
                    if (links := updated.get(source)) and (affected := links.keys() & existing):
                        updated[source] = {
                            **links,
                            **{uid: {**links[uid], "delete_requested": True} for uid in affected},
                        }
                if updated != self._links:
                    await self._store.async_store(json.dumps(updated))
                    self._links = updated
            yield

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
                    and is_external_list(destination) and (
                        not is_direct_alexa(destination)
                        or not self._hass.config_entries.async_entries(ALEXA_DEVICES)
                    ))

    async def _remote(self, entity_id: str) -> dict[str, dict[str, Any]] | None:
        response = await self._hass.services.async_call(
            "todo", "get_items",
            {"entity_id": entity_id, "status": ["needs_action", "completed"]},
            blocking=True, return_response=True,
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

    async def _send_export(
        self, source: str, entity_id: str, uid: str, link: dict[str, Any],
        local: TodoItem, notes: bool,
    ) -> None:
        marker = link["marker"]
        link = {**link, "retry_after": dt_util.now().timestamp() + _RETRY_SECONDS}
        await self._save_link(source, uid, link)
        if not self._active(source, entity_id):
            return
        try:
            await self._hass.services.async_call(
                "todo", "add_item", {"entity_id": entity_id, "item": marker}, blocking=True,
            )
        except ServiceValidationError:
            # Keep the marker even if HA reports a validation error. A provider may
            # have created the item before a subsequent refresh raised the error.
            _LOGGER.debug("Creation of %s in %s was rejected", marker, entity_id)
            return
        refreshed = await self._remote(entity_id)
        if refreshed:
            await self._finish_export(source, entity_id, uid, local, link, refreshed, notes)

    @staticmethod
    def _alexa_candidates(
        link: dict[str, Any], remote: dict[str, dict[str, Any]], claimed: set[str | None],
    ) -> list[str]:
        """Find new Alexa IDs with the submitted title, allowing Alexa's case normalization."""
        title = link["alexa_sent"]["summary"].strip().casefold()
        before = set(link["alexa_before"])
        return [
            remote_uid for remote_uid, item in remote.items()
            if remote_uid not in before and remote_uid not in claimed
            and (item.get("summary") or "").strip().casefold() == title
        ]

    async def _send_alexa_export(
        self, source: str, entity_id: str, uid: str, link: dict[str, Any],
    ) -> dict[str, Any]:
        """Create an Alexa item with its final title instead of adding and renaming a marker."""
        link = {**link, "retry_after": dt_util.now().timestamp() + _RETRY_SECONDS}
        await self._save_link(source, uid, link)
        if not self._active(source, entity_id):
            _LOGGER.debug("Alexa export skipped: target changed destination=%s uid=%s", entity_id, uid)
            return link
        _LOGGER.debug("Alexa export: add_item destination=%s uid=%s", entity_id, uid)
        await self._hass.services.async_call(
            "todo", "add_item", {"entity_id": entity_id, "item": link["alexa_sent"]["summary"]},
            blocking=True,
        )
        link = {
            **link, "alexa_acknowledged": True,
            "retry_after": dt_util.now().timestamp() + _ALEXA_ACK_RETRY_SECONDS,
        }
        await self._save_link(source, uid, link)
        _LOGGER.debug("Alexa export: add_item acknowledged destination=%s uid=%s", entity_id, uid)
        return link

    async def _finish_alexa_export(
        self, source: str, uid: str, link: dict[str, Any], remote: dict[str, dict[str, Any]],
        claimed: set[str | None],
    ) -> None:
        candidates = self._alexa_candidates(link, remote, claimed)
        if len(candidates) != 1:
            _LOGGER.debug("Alexa export: awaiting unique remote ID uid=%s matches=%d", uid, len(candidates))
            return
        remote_uid = candidates[0]
        completed_link = {
            "remote_uid": remote_uid,
            "local": link["alexa_sent"],
            "remote": self._snapshot(remote[remote_uid], False),
        }
        if link.get("export_marker"):
            completed_link["export_marker"] = link["export_marker"]
        if link.get("delete_requested"):
            completed_link["delete_requested"] = True
        await self._save_link(source, uid, completed_link)
        claimed.add(remote_uid)
        _LOGGER.debug("Alexa export confirmed uid=%s", uid)

    async def _start_alexa_export(
        self, source: str, entity_id: str, uid: str, local: TodoItem,
        remote: dict[str, dict[str, Any]], claimed: set[str | None],
        old_link: dict[str, Any],
    ) -> None:
        assert self._links is not None
        title = (local.summary or "").strip().casefold()
        # Serialize identical titles until a specific Alexa ID has been confirmed.
        if not title or any(
            other_uid != uid and "alexa_sent" in entry
            and entry["alexa_sent"]["summary"].strip().casefold() == title
            for other_uid, entry in self._links.get(source, {}).items()
        ):
            return
        link: dict[str, Any] = {
            "alexa_sent": self._local_snapshot(local, False),
            "alexa_before": list(remote),
        }
        if old_link.get("marker"):
            link["export_marker"] = old_link["marker"]
        link = await self._send_alexa_export(source, entity_id, uid, link)
        refreshed = await self._remote(entity_id)
        if refreshed is not None:
            await self._finish_alexa_export(source, uid, link, refreshed, claimed)
            # The next export must compare against the latest IDs, including
            # items just created with the same title in this reconciliation.
            remote.update(refreshed)

    async def _remove_extra_markers(
        self, source: str, entity_id: str, canonical_uid: str | None,
        marker: str, remote: dict[str, dict[str, Any]],
    ) -> None:
        for remote_uid, item in remote.items():
            if remote_uid == canonical_uid or (item.get("summary") or "").strip().casefold() != marker.casefold():
                continue
            if not self._active(source, entity_id):
                return
            # Only remove temporary records with the exact key of this export.
            await self._hass.services.async_call(
                "todo", "remove_item", {"entity_id": entity_id, "item": remote_uid}, blocking=True,
            )

    async def _finish_export(
        self, source: str, entity_id: str, uid: str, local: TodoItem | None,
        link: dict[str, Any], remote: dict[str, dict[str, Any]], notes: bool,
    ) -> None:
        marker = link["marker"]
        matches = [
            remote_uid for remote_uid, item in remote.items()
            if (item.get("summary") or "").strip().casefold() == marker.casefold()
        ]
        remote_uid = link.get("remote_uid")
        if not remote_uid:
            if not matches or not self._active(source, entity_id):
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
        if (remote[remote_uid].get("summary") or "").strip().casefold() == marker.casefold():
            if "sent" not in link:
                await self._save_link(source, uid, {**link, "sent": values})
            if not self._active(source, entity_id):
                return
            await self._write(entity_id, remote_uid, values)
        refreshed = await self._remote(entity_id)
        if refreshed and remote_uid in refreshed:
            current = self._snapshot(refreshed[remote_uid], notes)
            if current["summary"].strip().casefold() != marker.casefold():
                await self._save_link(source, uid, {
                    "remote_uid": remote_uid, "local": values, "remote": current,
                    "export_marker": marker,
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
            observed = self._snapshot(refreshed[link["remote_uid"]], notes)
            if any(observed[key] == remote_values[key] and observed[key] != value
                   and (key != "summary" or observed[key].casefold() != value.casefold())
                   for key, value in outgoing.items()):
                return
            remote_values = observed
        if (local_values != link["local"] or remote_values != link["remote"] or link.get("publish")):
            await self._save_link(source, uid, {
                **link, "local": local_values, "remote": remote_values, "publish": [],
            })

    async def _reconcile_alexa_deletion(
        self, source: str, entity_id: str, uid: str, link: dict[str, Any],
        remote: dict[str, dict[str, Any]], claimed: set[str | None], *, can_remove: bool,
    ) -> None:
        if uid in self._local.sync_items():
            # The process can stop after staging the deletion but before saving the calendar.
            restored = dict(link)
            restored.pop("delete_requested")
            await self._save_link(source, uid, restored)
            return
        if not can_remove or not self._active(source, entity_id):
            return
        remote_uid = link.get("remote_uid")
        if remote_uid is None and link.get("alexa_acknowledged"):
            await self._finish_alexa_export(source, uid, link, remote, claimed)
            assert self._links is not None
            remote_uid = self._links[source][uid].get("remote_uid")
        if remote_uid in remote and self._active(source, entity_id):
            await self._hass.services.async_call(
                "todo", "remove_item", {"entity_id": entity_id, "item": remote_uid}, blocking=True,
            )
        if marker := link.get("export_marker") or link.get("marker"):
            await self._remove_extra_markers(source, entity_id, remote_uid, marker, remote)

    async def _async_reconcile(self, source: str, entity_id: str) -> None:
        state = self._hass.states.get(entity_id)
        if not supports_list_sync(state):
            _LOGGER.debug("Two-way sync skipped: destination %s lacks create or update capability", entity_id)
            return
        assert self._links is not None
        features = state.attributes.get("supported_features", 0)
        destination = er.async_get(self._hass).async_get(source)
        alexa = bool(destination and is_alexa_list(destination))
        notes = not self._is_shopping and bool(features & TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM)
        can_remove = bool(features & TodoListEntityFeature.DELETE_TODO_ITEM)
        remote = await self._remote(entity_id)
        if remote is None:
            _LOGGER.debug("Two-way sync skipped: no item snapshot for destination %s", entity_id)
            return
        all_legacy = json.loads(await self._legacy.async_load() or "{}") if self._is_shopping else {}
        legacy = all_legacy.get(source, {})
        local = self._local.sync_items()
        linked = self._links.get(source, {})
        _LOGGER.debug(
            "Two-way sync scan local_list=%s destination=%s local=%d remote=%d linked=%d",
            getattr(self._local, "entity_id", None), entity_id, len(local), len(remote), len(linked),
        )
        claimed = {entry.get("remote_uid") for entry in linked.values()}
        awaiting_alexa_ids = {
            candidate
            for entry in linked.values() if "alexa_sent" in entry
            for candidate in self._alexa_candidates(entry, remote, claimed)
        }
        for remote_uid, item in remote.items():
            if not self._active(source, entity_id):
                return
            if remote_uid in claimed or remote_uid in awaiting_alexa_ids:
                continue
            if not (title := (item.get("summary") or "").strip()):
                continue
            if _MARKER_PATTERN.fullmatch(title):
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
                if alexa and link.get("delete_requested"):
                    await self._reconcile_alexa_deletion(
                        source, entity_id, uid, link, remote, claimed, can_remove=can_remove,
                    )
                    continue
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
                elif "alexa_sent" in link:
                    candidates = self._alexa_candidates(link, remote, claimed)
                    if candidates:
                        await self._finish_alexa_export(source, uid, link, remote, claimed)
                    elif (
                        uid in local and local[uid].status != TodoItemStatus.COMPLETED
                        and dt_util.now().timestamp() >= link.get("retry_after", 0)
                        and not link.get("alexa_retried_acknowledged")
                    ):
                        if link.get("alexa_acknowledged"):
                            # Some Alexa calls finish successfully while the item is
                            # still absent from its refreshed list. Retry once only.
                            _LOGGER.warning(
                                "Alexa acknowledged creation but did not show the item in %s; retrying once (uid=%s)",
                                entity_id, uid,
                            )
                            link = {**link, "alexa_retried_acknowledged": True}
                        link = await self._send_alexa_export(source, entity_id, uid, link)
                        refreshed = await self._remote(entity_id)
                        if refreshed is not None:
                            await self._finish_alexa_export(source, uid, link, refreshed, claimed)
                            remote.update(refreshed)
                    else:
                        _LOGGER.debug(
                            "Alexa export waiting for visibility destination=%s uid=%s acknowledged=%s retried=%s",
                            entity_id, uid, bool(link.get("alexa_acknowledged")),
                            bool(link.get("alexa_retried_acknowledged")),
                        )
                elif "marker" in link:
                    local_item = local.get(uid)
                    marker_present = any(
                        (candidate.get("summary") or "").strip().casefold() == link["marker"].casefold()
                        for candidate in remote.values()
                    )
                    retry_due = dt_util.now().timestamp() >= link.get("retry_after", 0)
                    still_temporary = not external_item or (
                        (external_item.get("summary") or "").strip().casefold() == link["marker"].casefold()
                    )
                    if (
                        alexa and still_temporary
                        and local_item and local_item.status != TodoItemStatus.COMPLETED
                        and "retry_after" not in link
                    ):
                        await self._save_link(source, uid, {
                            **link, "retry_after": dt_util.now().timestamp() + _RETRY_SECONDS,
                        })
                    elif (
                        alexa and still_temporary and retry_due
                        and local_item and local_item.status != TodoItemStatus.COMPLETED
                    ):
                        await self._start_alexa_export(
                            source, entity_id, uid, local_item, remote, claimed, link,
                        )
                    elif (
                        not link.get("remote_uid") and not marker_present
                        and local_item and local_item.status != TodoItemStatus.COMPLETED and can_remove
                    ):
                        now = dt_util.now().timestamp()
                        if "retry_after" not in link:
                            await self._save_link(source, uid, {**link, "retry_after": now + _RETRY_SECONDS})
                        elif retry_due:
                            await self._send_export(source, entity_id, uid, link, local_item, notes)
                    else:
                        await self._finish_export(source, entity_id, uid, local_item, link, remote, notes)
                elif external_item and uid in local:
                    await self._sync_link(source, entity_id, uid, local[uid], external_item, link, notes)
                # A migrated item can have only an export marker while Alexa
                # has yet to return a new UID. Cleanup must wait for that ID.
                if can_remove and (canonical_uid := link.get("remote_uid")) and link.get("export_marker"):
                    await self._remove_extra_markers(
                        source, entity_id, canonical_uid, link["export_marker"], remote,
                    )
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
                _LOGGER.debug(
                    "Export skipped destination=%s uid=%s reason=%s",
                    entity_id, uid, "imported" if uid in imported_uids else "existing-link",
                )
                continue
            if item.status == TodoItemStatus.COMPLETED:
                _LOGGER.debug("Export skipped destination=%s uid=%s reason=completed", entity_id, uid)
                continue
            marker = f"{_MARKER_PREFIX}{uuid4().hex}"
            link = {"marker": marker, "initial": self._local_snapshot(item, notes)}
            try:
                if alexa:
                    await self._start_alexa_export(source, entity_id, uid, item, remote, claimed, {})
                else:
                    await self._send_export(source, entity_id, uid, link, item, notes)
            except (HomeAssistantError, OSError, TimeoutError) as err:
                _LOGGER.warning("Creation in %s for local item %s is unconfirmed: %s", entity_id, uid, err)
