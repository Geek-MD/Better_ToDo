"""Tests for Better To-do config flow."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from custom_components.better_todo.config_flow import BetterTodoConfigFlow
from custom_components.better_todo.external_lists import ALEXA_DEVICES, ALEXA_DIRECT
from custom_components.better_todo.const import (
    CONF_STORAGE_KEY,
    CONF_TODO_LIST_NAME,
)


@pytest.mark.asyncio
@pytest.mark.parametrize("official,direct", [(False, False), (True, False), (False, True)])
async def test_initial_flow_offers_direct_alexa_only_without_an_existing_provider(official, direct):
    flow = BetterTodoConfigFlow()
    flow.hass = SimpleNamespace(data={}, config_entries=SimpleNamespace(
        async_entries=lambda domain: [object()] if official and domain == ALEXA_DEVICES else [],
    ))
    flow._async_current_entries = lambda: [SimpleNamespace(unique_id=ALEXA_DIRECT)] if direct else []
    result = await flow.async_step_user()
    if official or direct:
        assert result["step_id"] == "task_list"
    else:
        assert result["menu_options"] == ["task_list", "alexa"]


@pytest.mark.asyncio
async def test_step_user_creates_entry() -> None:
    """Submitting a valid list name creates a config entry."""
    flow = BetterTodoConfigFlow()
    result = await flow.async_step_task_list(
        user_input={CONF_TODO_LIST_NAME: "My Tasks"}
    )
    assert result["type"] == "create_entry"
    assert result["title"] == "My Tasks"
    assert result["data"][CONF_TODO_LIST_NAME] == "My Tasks"
    assert result["data"][CONF_STORAGE_KEY] == "my_tasks"
    assert result["options"] == {}


@pytest.mark.asyncio
async def test_step_user_shows_form_when_no_input(mock_hass) -> None:
    """With no user input the flow shows a form."""
    flow = BetterTodoConfigFlow()
    flow.hass = mock_hass
    result = await flow.async_step_task_list(user_input=None)
    assert result["type"] == "form"
    assert result["step_id"] == "task_list"
    assert result["errors"] == {}


@pytest.mark.asyncio
async def test_slugify_storage_key() -> None:
    """Storage key is the slugified version of the list name."""
    flow = BetterTodoConfigFlow()
    result = await flow.async_step_task_list(
        user_input={CONF_TODO_LIST_NAME: "Shopping List"}
    )
    assert result["data"][CONF_STORAGE_KEY] == "shopping_list"
