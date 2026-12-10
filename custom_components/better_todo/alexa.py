"""Direct Amazon Alexa authentication and shopping/task list snapshots."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import timedelta
from pathlib import Path
from typing import Any

from aioamazondevices.exceptions import AmazonError, CannotAuthenticate
from aioamazondevices.http_wrapper import AmazonHttpWrapper, AmazonSessionStateData
from aioamazondevices.implementation.todo import AmazonToDoHandler
from aioamazondevices.login import AmazonLogin
from aioamazondevices.structures import AmazonListInfo, AmazonListItem, AmazonListType, AmazonSaveDataConfig
from aiohttp import ClientError, ClientTimeout
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .external_lists import ALEXA_DEVICES, CONF_ALEXA_EMAIL, CONF_ALEXA_SESSION

_LOGGER = logging.getLogger(__name__)
BUILT_IN_TYPES = {AmazonListType.SHOP, AmazonListType.TODO}
AMAZON_ERRORS = (AmazonError, ClientError, TimeoutError, KeyError, ValueError)


class AlexaListsClient:
    """Use the library's lists handler without initializing Echo devices."""

    def __init__(
        self, hass: HomeAssistant, email: str, *, password: str = "",
        session_data: dict[str, Any] | None = None,
    ) -> None:
        self.session = async_create_clientsession(
            hass, auto_cleanup=session_data is not None, timeout=ClientTimeout(total=20),
        )
        data = AmazonSessionStateData(
            session_data["site"] if session_data else "https://www.amazon.com",
            email, password, session_data,
        )
        self.http = AmazonHttpWrapper(
            self.session, data, AmazonSaveDataConfig(path=Path(hass.config.config_dir)),
        )
        self.login = AmazonLogin(self.http, data)
        self.lists = AmazonToDoHandler(self.http, data)
        self._data = data

    @property
    def session_data(self) -> dict[str, Any]:
        """Return the authenticated session for persistence."""
        return self._data.login_stored_data

    async def refresh_cookies(self) -> None:
        """Renew the Alexa web session with the library's refresh-token flow."""
        # aioamazondevices 18 exposes cookie renewal on its login handler only.
        await self.http.clear_csrf_cookie()
        await self.login._refresh_auth_cookies()


class AlexaListsCoordinator(DataUpdateCoordinator[dict[str, dict[str, AmazonListItem]]]):
    """Serialize requests and publish successful snapshots to the to-do platform."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, name="Better To-do Alexa lists", config_entry=entry,
            update_interval=timedelta(minutes=1),
        )
        self.entry = entry
        self.client = AlexaListsClient(
            hass, entry.data[CONF_ALEXA_EMAIL], session_data=dict(entry.data[CONF_ALEXA_SESSION]),
        )
        self.lists: list[AmazonListInfo] = []
        self._lock = asyncio.Lock()

    @property
    def enabled(self) -> bool:
        """Give the official integration precedence, including after setup."""
        return not self.hass.config_entries.async_entries(ALEXA_DEVICES)

    async def _read_items(self, remote_id: str) -> dict[str, AmazonListItem]:
        return {item.id: item for item in await self.client.lists.get_list_items(remote_id)}

    async def _async_update_data(self) -> dict[str, dict[str, AmazonListItem]]:
        if not self.enabled:
            return {}
        async with self._lock:
            try:
                try:
                    return await self._snapshot()
                except CannotAuthenticate:
                    await self.client.refresh_cookies()
                    self.hass.config_entries.async_update_entry(
                        self.entry, data={**self.entry.data, CONF_ALEXA_SESSION: self.client.session_data},
                    )
                    return await self._snapshot()
            except CannotAuthenticate:
                raise ConfigEntryAuthFailed("Amazon Alexa requires sign-in") from None
            except AMAZON_ERRORS:
                raise UpdateFailed("Could not retrieve Amazon Alexa lists") from None

    async def _snapshot(self) -> dict[str, dict[str, AmazonListItem]]:
        if not self.lists:
            await self.client.lists.update_lists()
            self.lists = [item for item in self.client.lists.lists if item.list_type in BUILT_IN_TYPES]
        return {item.id: await self._read_items(item.id) for item in self.lists}

    async def async_write(
        self, remote_id: str,
        write: Callable[[AmazonToDoHandler, dict[str, AmazonListItem]], Awaitable[None]],
    ) -> None:
        """Apply one change using current Alexa item versions and reread the list."""
        async with self._lock:
            if not self.enabled or not self.last_update_success or remote_id not in self.data:
                raise HomeAssistantError("Amazon Alexa list is currently unavailable")
            try:
                await write(self.client.lists, await self._read_items(remote_id))
                items = await self._read_items(remote_id)
            except AMAZON_ERRORS:
                self.async_set_update_error(UpdateFailed("Could not update the Amazon Alexa list"))
                raise HomeAssistantError("Could not update the Amazon Alexa list") from None
            self.async_set_updated_data({**self.data, remote_id: items})
