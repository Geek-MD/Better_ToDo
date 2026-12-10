"""Alexa to-do entities backed by the direct connection."""
from __future__ import annotations

from aioamazondevices.implementation.todo import AmazonToDoHandler
from aioamazondevices.structures import AmazonListItem, AmazonListItemStatus
from homeassistant.components.todo import TodoItem, TodoItemStatus, TodoListEntity, TodoListEntityFeature
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .alexa import AlexaListsCoordinator
from .external_lists import ALEXA_UNIQUE_ID_PREFIX


class AlexaTodoList(CoordinatorEntity[AlexaListsCoordinator], TodoListEntity):
    """Expose one built-in Amazon Alexa list to the existing sync engine."""

    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )
    _attr_extra_state_attributes = {"better_todo_alexa_direct": True}

    def __init__(self, coordinator: AlexaListsCoordinator, remote_id: str, kind: str) -> None:
        super().__init__(coordinator)
        self._remote_id = remote_id
        self._attr_unique_id = f"{ALEXA_UNIQUE_ID_PREFIX}{kind}:{coordinator.entry.entry_id}:{remote_id}"
        self._attr_has_entity_name = True
        self._attr_translation_key = f"alexa_{kind}"
        self._attr_icon = "mdi:cart-outline" if kind == "shop" else "mdi:clipboard-check-outline"

    @property
    def available(self) -> bool:
        """Do not expose a stale list as empty while the connection is unavailable."""
        return super().available and self.coordinator.enabled and self._remote_id in self.coordinator.data

    @property
    def todo_items(self) -> list[TodoItem]:
        """Convert Amazon's most recent snapshot to Home Assistant items."""
        return [
            TodoItem(
                uid=item.id, summary=item.name,
                status=(
                    TodoItemStatus.COMPLETED if item.status == AmazonListItemStatus.COMPLETE
                    else TodoItemStatus.NEEDS_ACTION
                ),
            )
            for item in self.coordinator.data.get(self._remote_id, {}).values()
        ]

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Create an Alexa item."""
        await self.coordinator.async_write(
            self._remote_id, lambda handler, _: handler.add_item(self._remote_id, item.summary),
        )

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Apply a rename and/or completion against the latest version."""
        async def update(handler: AmazonToDoHandler, items: dict[str, AmazonListItem]) -> None:
            current = items.get(item.uid)
            if current is None:
                raise ServiceValidationError("The Amazon Alexa item no longer exists")
            if item.summary is not None and item.summary != current.name:
                await handler.rename_item(self._remote_id, current.id, item.summary, current.version)
                if item.status is not None:
                    current = next(
                        (updated for updated in await handler.get_list_items(self._remote_id)
                         if updated.id == current.id), None,
                    )
                    if current is None:
                        raise ServiceValidationError("The Amazon Alexa item no longer exists")
            if item.status is not None:
                checked = item.status == TodoItemStatus.COMPLETED
                if checked != (current.status == AmazonListItemStatus.COMPLETE):
                    await handler.set_item_checked_status(self._remote_id, current.id, checked, current.version)

        await self.coordinator.async_write(self._remote_id, update)

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Remove Alexa items by ID. An already removed item needs no action."""
        async def delete(handler: AmazonToDoHandler, items: dict[str, AmazonListItem]) -> None:
            for uid in dict.fromkeys(uids):
                if item := items.get(uid):
                    await handler.delete_item(self._remote_id, uid, item.version)

        await self.coordinator.async_write(self._remote_id, delete)
