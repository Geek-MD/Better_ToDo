"""Identify local and remote to-do entities used by the sync engine."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.helpers.entity_registry import RegistryEntry

from .const import DOMAIN

ALEXA_DEVICES = "alexa_devices"
ALEXA_DIRECT = "alexa_direct"
CONF_ALEXA_SESSION = "alexa_session"
CONF_ALEXA_EMAIL = "alexa_email"
ALEXA_REQUIREMENTS = ["aioamazondevices>=18.0.4,<19"]
ALEXA_UNIQUE_ID_PREFIX = f"{ALEXA_DIRECT}:"
ALEXA_LIST_KINDS = {"todo": "tasks", "shop": "shopping"}


def is_direct_alexa(entity: RegistryEntry) -> bool:
    """Return whether the entity represents a remote list managed by Better To-do."""
    return entity.platform == DOMAIN and getattr(entity, "unique_id", "").startswith(ALEXA_UNIQUE_ID_PREFIX)


def is_alexa_list(entity: RegistryEntry) -> bool:
    """Return whether to apply Alexa's item matching and deletion rules."""
    return entity.platform == ALEXA_DEVICES or is_direct_alexa(entity)


def is_external_list(entity: RegistryEntry) -> bool:
    """Return whether the entity is a supported external to-do candidate."""
    return entity.domain == "todo" and (entity.platform != DOMAIN or is_direct_alexa(entity))


def alexa_list_kind(entity: RegistryEntry) -> str | None:
    """Distinguish task and shopping lists independently of localized names."""
    if is_direct_alexa(entity):
        return ALEXA_LIST_KINDS.get(entity.unique_id.split(":", 2)[1])
    if entity.platform == ALEXA_DEVICES:
        return ALEXA_LIST_KINDS.get(getattr(entity, "translation_key", ""))
    return None
