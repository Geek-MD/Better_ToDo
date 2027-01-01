"""Tests for Better To-do todo entity (CRUD + recurrence)."""
from __future__ import annotations

import datetime
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from ical.calendar_stream import IcsCalendarStream

from custom_components.better_todo.const import (
    ATTR_ITEM,
    ATTR_QUANTITY,
    ATTR_UNIT,
    ATTR_CATEGORY,
    ATTR_NOTES,
    CONF_COMPLETED_CLEANUP_ENABLED,
    CONF_COMPLETED_RETENTION_MONTHS,
    CONF_COMPLETED_RETENTION_WEEKS,
    CONF_SHOPPING_CATEGORY_LABELS,
    CONF_SHOPPING_CATEGORY_OVERRIDES,
    CONF_SHOPPING_CUSTOM_CATEGORIES,
    CONF_STORAGE_KEY,
)
from custom_components.better_todo.shopping_suggestions import PurchaseHistory
from custom_components.better_todo.store import BetterTodoListStore
from custom_components.better_todo.todo import (
    BetterTodoListEntity,
    ShoppingListTodoListEntity,
    _EMPTY_ICS,
    _encode_description,
    _decode_description,
    _ha_item_to_ical,
    _parse_quick_tags,
    _shopping_category_for_product,
    async_setup_entry,
)
from homeassistant.components.todo import TodoItem, TodoItemStatus
from homeassistant.core import ServiceCall
from homeassistant.exceptions import ServiceValidationError


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_entity(tmp_path: Path, mock_hass) -> BetterTodoListEntity:
    """Create a BetterTodoListEntity backed by a temp file."""
    from custom_components.better_todo.store import BetterTodoListStore

    path = tmp_path / "test.ics"
    store = BetterTodoListStore(mock_hass, path)
    calendar = IcsCalendarStream.calendar_from_ics(_EMPTY_ICS)
    entity = BetterTodoListEntity(
        store=store,
        calendar=calendar,
        name="Test List",
        unique_id="test-uid-001",
    )
    entity.hass = mock_hass
    return entity


def _make_shopping_entity(
    tmp_path: Path, mock_hass, config_entry=None  # noqa: ANN001
) -> ShoppingListTodoListEntity:
    """Create the built-in Shopping List entity backed by a temp file."""
    from custom_components.better_todo.store import BetterTodoListStore

    store = BetterTodoListStore(mock_hass, tmp_path / "shopping.ics")
    entity = ShoppingListTodoListEntity(
        store=store,
        calendar=IcsCalendarStream.calendar_from_ics(_EMPTY_ICS),
        name="Shopping List",
        unique_id="shopping-list-test",
        config_entry=config_entry,
    )
    entity.hass = mock_hass
    return entity


@pytest.mark.asyncio
async def test_shopping_suggestions_survive_cleanup_and_become_real_items_only_on_acceptance(
    tmp_path, mock_hass, monkeypatch,
):
    from custom_components.better_todo import todo as todo_module
    now = datetime.datetime(2026, 12, 9, 12, tzinfo=datetime.UTC)
    monkeypatch.setattr(todo_module.dt_util, "now", lambda: now)
    calendar_store = BetterTodoListStore(mock_hass, tmp_path / "shopping.ics")

    async def restart(*, learn=True):
        calendar = IcsCalendarStream.calendar_from_ics(await calendar_store.async_load() or _EMPTY_ICS)
        entity = ShoppingListTodoListEntity(
            calendar_store, calendar, "Shopping", "shopping",
            purchase_history=(
                PurchaseHistory(BetterTodoListStore(mock_hass, tmp_path / "history.json")) if learn else None
            ),
        )
        entity.hass = mock_hass
        return entity

    entity = await restart(learn=False)
    for product in ("Leche", "Huevos"):
        for weeks_ago in (9, 6, 3):
            bought = _ha_item_to_ical(TodoItem(
                summary=product, description="[quantity:2] [unit:u]",
            ))
            bought.status = todo_module.TodoStatus.COMPLETED
            bought.completed = now - datetime.timedelta(weeks=weeks_ago)
            await entity._async_add_ical_todo(bought)

    entity = await restart()
    await entity.async_added_to_hass()
    assert len(entity.sync_items()) == 2  # Startup cleanup removes the four older purchases.
    suggestions = {entry["summary"]: entry for entry in entity.extra_state_attributes["shopping_suggestions"]}
    assert set(suggestions) == {"Leche", "Huevos"}
    assert not set(entry["id"] for entry in suggestions.values()) & entity.sync_items().keys()
    await entity._async_resolve_shopping_suggestion(suggestions["Huevos"]["id"], False)

    entity = await restart()
    await entity.async_update()
    assert [entry["summary"] for entry in entity.extra_state_attributes["shopping_suggestions"]] == ["Leche"]
    await entity._async_resolve_shopping_suggestion(suggestions["Leche"]["id"], True)
    assert entity.extra_state_attributes["shopping_suggestions"] == []
    [added] = [item for item in entity.sync_items().values() if item.status == TodoItemStatus.NEEDS_ACTION]
    assert added.summary == "Leche (2)"
    assert entity.extra_state_attributes["task_details"][added.uid]["category"] == "dairy_eggs"
    with pytest.raises(ServiceValidationError, match="no longer available"):
        await entity._async_resolve_shopping_suggestion(suggestions["Leche"]["id"], True)

    tasks = _make_entity(tmp_path, mock_hass)
    assert "shopping_suggestions" not in tasks.extra_state_attributes
    with pytest.raises(ServiceValidationError, match="only available"):
        await tasks._async_resolve_shopping_suggestion(suggestions["Leche"]["id"], True)


# ---------------------------------------------------------------------------
# Helper conversion tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("accept", [True, False])
@pytest.mark.parametrize("method", ["async_import_sync_item", "async_import_shopping_item"])
async def test_imported_amount_review_edits_same_uid_and_survives_restart(
    tmp_path, mock_hass, accept, method,
):
    store = BetterTodoListStore(mock_hass, tmp_path / "shopping.ics")

    async def restart():
        entity = ShoppingListTodoListEntity(
            store, IcsCalendarStream.calendar_from_ics(await store.async_load() or _EMPTY_ICS),
            "Shopping", "shopping", purchase_history=PurchaseHistory(
                BetterTodoListStore(mock_hass, tmp_path / "history.json")
            ),
        )
        entity.hass = mock_hass
        await entity.async_update()
        return entity

    entity = await restart()
    now = datetime.datetime.now(datetime.UTC)
    for days in (2, 1):
        bought = _ha_item_to_ical(TodoItem(
            summary="Uno al día", description="[quantity:2] [unit:u]",
            status=TodoItemStatus.COMPLETED,
        ))
        bought.completed = now - datetime.timedelta(days=days)
        await entity._async_add_ical_todo(bought)
    incoming = TodoItem(
        uid="external-product", summary="uno al día", status=TodoItemStatus.NEEDS_ACTION,
        description="[quantity:1] [category:health] [category_mode:manual]\n\nSin azúcar",
    )
    await getattr(entity, method)(incoming)
    [suggestion] = entity.extra_state_attributes["shopping_edit_suggestions"]
    assert suggestion["uid"] == "external-product"
    assert (suggestion["quantity"], suggestion["unit"]) == ("2", "u")
    assert entity.extra_state_attributes["shopping_suggestions"] == []
    entity = await restart()
    assert entity.extra_state_attributes["shopping_edit_suggestions"] == [suggestion]
    count = len(entity._calendar.todos)
    await entity._async_resolve_shopping_suggestion(suggestion["id"], accept)
    assert len(entity._calendar.todos) == count
    details = entity.extra_state_attributes["task_details"]["external-product"]
    assert details["summary"] == "Uno al día"
    assert details["quantity_value"] == ("2" if accept else "1")
    assert details["notes"] == "Sin azúcar"
    assert details["category"] == "health"
    assert details["category_mode"] == "manual"
    entity = await restart()
    await getattr(entity, method)(incoming)  # Retried sync must not reopen the review.
    assert entity.extra_state_attributes["shopping_edit_suggestions"] == []
    assert len(entity._calendar.todos) == count
    with pytest.raises(ServiceValidationError, match="no longer available"):
        await entity._async_resolve_shopping_suggestion(suggestion["id"], True)


@pytest.mark.asyncio
@pytest.mark.parametrize("incoming", ["queso", "QUESÓ", "quesoo"])
async def test_external_product_automatically_uses_history_and_preserves_explicit_amounts(tmp_path, mock_hass, incoming):
    entity = _make_shopping_entity(tmp_path, mock_hass)
    entity._purchase_history = PurchaseHistory(BetterTodoListStore(mock_hass, tmp_path / "history.json"))
    now = datetime.datetime.now(datetime.UTC)
    for day in (2, 1):
        bought = _ha_item_to_ical(TodoItem(
            summary="Queso", description="[quantity:500] [unit:g]", status=TodoItemStatus.COMPLETED,
        ))
        bought.completed = now - datetime.timedelta(days=day)
        await entity._async_add_ical_todo(bought)
    item = TodoItem(uid="external", summary=incoming, status=TodoItemStatus.NEEDS_ACTION,
                    description="[category:health] [category_mode:manual]\n\nPara la cena")
    await entity.async_import_sync_item(item)
    details = entity.extra_state_attributes["task_details"]["external"]
    assert (details["summary"], details["quantity_value"], details["unit"]) == ("Queso", "500", "g")
    assert details["notes"] == "Para la cena"
    assert details["category"] == "health"
    assert details["category_mode"] == "manual"
    assert entity.extra_state_attributes["shopping_edit_suggestions"] == []
    assert entity.sync_items()["external"].summary == "Queso (500)"
    restored = ShoppingListTodoListEntity(entity._store,
        IcsCalendarStream.calendar_from_ics(await entity._store.async_load()), "Shopping", "shopping")
    restored.hass = mock_hass
    await restored.async_import_sync_item(item)
    assert len(restored._calendar.todos) == 3
    assert restored.extra_state_attributes["task_details"]["external"]["quantity_value"] == "500"
    await entity.async_import_sync_item(TodoItem(
        uid="explicit", summary="queso 250 g", status=TodoItemStatus.NEEDS_ACTION,
    ))
    explicit = entity.extra_state_attributes["task_details"]["explicit"]
    assert (explicit["summary"], explicit["quantity_value"], explicit["unit"]) == ("Queso", "250", "g")
    assert len(entity.extra_state_attributes["shopping_edit_suggestions"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(("text", "name", "quantity", "unit", "review"), [
    ("quinientos gramos de queso", "Queso", "500", "g", False),
    ("queso doscientos cincuenta gramos", "Queso", "250", "g", True),
    ("medio kilo de queso", "Queso", "0.5", "kg", True),
    ("dos leches", "Leche", "2", "u", True),
    ("Uno al día", "Uno al día", "2", "u", False),
    ("Tres leches", "Tres leches", "1", "u", False),
    ("five hundred grams of cheese", "Cheese", "500", "g", False),
    ("cheese two hundred and fifty grams", "Cheese", "250", "g", True),
    ("half a kilo of cheese", "Cheese", "0.5", "kg", True),
    ("two milks", "Milk", "2", "u", True),
    ("One A Day", "One A Day", "2", "u", False),
    ("Two Good", "Two Good", "1", "u", False),
    ("two pints of milk", "Milk", "2", "pt", True),
    ("eight fluid ounces of milk", "Milk", "8", "fl oz", True),
    ("one US gallon of milk", "Milk", "1", "US gal", True),
    ("one imperial gallon of milk", "Milk", "1", "imp gal", True),
    ("Milk 1 1/2 gal", "Milk", "1.5", "gal", True),
])
async def test_spoken_imports_preserve_said_amount_and_contrast_history(
    tmp_path, mock_hass, text, name, quantity, unit, review,
):
    entity = _make_shopping_entity(tmp_path, mock_hass)
    entity._purchase_history = PurchaseHistory(BetterTodoListStore(mock_hass, tmp_path / "history.json"))
    now = datetime.datetime.now(datetime.UTC)
    for product, amount, historical_unit in [
        ("Queso", "500", "g"), ("Leche", "3", "u"), ("Uno al día", "2", "u"), ("Tres leches", "1", "u"),
        ("Cheese", "500", "g"), ("Milk", "3", "u"), ("One A Day", "2", "u"), ("Two Good", "1", "u"),
    ]:
        for day in (2, 1):
            bought = _ha_item_to_ical(TodoItem(
                summary=product, description=f"[quantity:{amount}] [unit:{historical_unit}]",
                status=TodoItemStatus.COMPLETED,
            ))
            bought.completed = now - datetime.timedelta(days=day)
            await entity._async_add_ical_todo(bought)
    item = TodoItem(uid="spoken", summary=text, status=TodoItemStatus.NEEDS_ACTION,
                    description="[category:health] [category_mode:manual]\n\nPara mañana")
    await entity.async_import_sync_item(item)
    details = entity.extra_state_attributes["task_details"]["spoken"]
    assert (details["summary"], details["quantity_value"], details["unit"]) == (name, quantity, unit)
    assert details["category"] == "health"
    assert details["notes"] == "Para mañana"
    assert bool(entity.extra_state_attributes["shopping_edit_suggestions"]) == review
    count = len(entity._calendar.todos)
    await entity.async_import_sync_item(item)
    assert len(entity._calendar.todos) == count
    assert entity.extra_state_attributes["task_details"]["spoken"] == details


@pytest.mark.asyncio
async def test_external_history_matching_does_not_rewrite_local_creation_or_ambiguous_imports(tmp_path, mock_hass):
    entity = _make_shopping_entity(tmp_path, mock_hass)
    entity._purchase_history = PurchaseHistory(BetterTodoListStore(mock_hass, tmp_path / "history.json"))
    now = datetime.datetime.now(datetime.UTC)
    for name in ("Queso fresco", "Queso mantecoso"):
        for day in (2, 1):
            bought = _ha_item_to_ical(TodoItem(
                summary=name, description="[quantity:500] [unit:g]", status=TodoItemStatus.COMPLETED,
            ))
            bought.completed = now - datetime.timedelta(days=day)
            await entity._async_add_ical_todo(bought)
    await entity.async_import_sync_item(TodoItem(uid="ambiguous", summary="queso", status=TodoItemStatus.NEEDS_ACTION))
    assert entity.extra_state_attributes["task_details"]["ambiguous"]["summary"] == "Queso"
    assert entity.extra_state_attributes["task_details"]["ambiguous"]["quantity_value"] == "1"
    await entity.async_create_todo_item(TodoItem(uid="local", summary="queso fresco"))
    assert entity.extra_state_attributes["task_details"]["local"]["quantity_value"] == "1"


@pytest.mark.asyncio
async def test_amount_review_rejects_changed_or_completed_items_and_rolls_back_failed_save(tmp_path, mock_hass):
    from custom_components.better_todo import todo as todo_module
    entity = _make_shopping_entity(tmp_path, mock_hass)
    entity._purchase_history = PurchaseHistory(BetterTodoListStore(mock_hass, tmp_path / "history.json"))
    now = datetime.datetime.now(datetime.UTC)
    for days in (3, 2, 1):
        bought = _ha_item_to_ical(TodoItem(
            summary="Huevos", description="[quantity:6] [unit:u]", status=TodoItemStatus.COMPLETED,
        ))
        bought.completed = now - datetime.timedelta(days=days)
        await entity._async_add_ical_todo(bought)
    await entity.async_import_sync_item(TodoItem(
        uid="remote", summary="Huevos #1", status=TodoItemStatus.NEEDS_ACTION,
    ))
    [suggestion] = entity.extra_state_attributes["shopping_edit_suggestions"]
    original_save = entity._async_save
    entity._async_save = AsyncMock(side_effect=OSError("disk full"))
    with pytest.raises(OSError):
        await entity._async_resolve_shopping_suggestion(suggestion["id"], True)
    assert entity.extra_state_attributes["shopping_edit_suggestions"] == [suggestion]
    assert entity.extra_state_attributes["task_details"]["remote"]["quantity_value"] == "1"
    entity._async_save = original_save
    item = next(item for item in entity._attr_todo_items if item.uid == "remote")
    await entity.async_update_todo_item(replace(item, description="[quantity:3] [unit:u]"))
    assert entity.extra_state_attributes["shopping_edit_suggestions"] == []
    with pytest.raises(ServiceValidationError, match="no longer available"):
        await entity._async_resolve_shopping_suggestion(suggestion["id"], True)
    entity._find_ical_todo("remote").status = todo_module.TodoStatus.COMPLETED
    assert entity.extra_state_attributes["shopping_edit_suggestions"] == []


def test_ha_item_to_ical_basic() -> None:
    """_ha_item_to_ical maps summary, uid, status correctly."""
    item = TodoItem(
        uid="abc",
        summary="Buy milk",
        status=TodoItemStatus.NEEDS_ACTION,
    )
    todo = _ha_item_to_ical(item)
    assert todo.uid == "abc"
    assert todo.summary == "Buy milk"


@pytest.mark.asyncio
async def test_assignment_survives_reload_and_completion(tmp_path, mock_hass, monkeypatch):
    """Assignments use the task UID and survive reopening its calendar."""
    from custom_components.better_todo import todo as todo_module

    monkeypatch.setattr(
        todo_module.dt_util, "now",
        lambda: datetime.datetime(2026, 11, 25, 12, tzinfo=datetime.UTC),
    )
    mock_hass.auth.async_get_user = AsyncMock(
        return_value=SimpleNamespace(is_active=True, system_generated=False)
    )
    entity = _make_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(summary="Clean"))
    await entity._async_add_assigned_task("Clean", "user-one")
    await entity._async_add_assigned_task(
        "Water plants", "user-two", due_date=datetime.date(2026, 11, 25),
        rrule="FREQ=DAILY;COUNT=3",
    )
    first, assigned, recurring = entity._attr_todo_items
    assert entity.extra_state_attributes["task_assignees"] == {
        assigned.uid: "user-one", recurring.uid: "user-two",
    }

    await entity.async_update_todo_item(
        TodoItem(uid=recurring.uid, summary=recurring.summary,
                 due=recurring.due, status=TodoItemStatus.COMPLETED)
    )
    await entity._async_set_task_assignee(assigned.uid, "user-two")
    await entity._async_set_task_assignee(first.uid, "user-one")
    await entity._async_set_task_assignee(first.uid)
    entity._calendar = IcsCalendarStream.calendar_from_ics(
        (tmp_path / "test.ics").read_text(encoding="utf-8")
    )
    await entity.async_update()
    completed = next(
        task for task in entity._attr_todo_items if task.status is TodoItemStatus.COMPLETED
    )
    assert entity.extra_state_attributes["task_assignees"] == {
        assigned.uid: "user-two", recurring.uid: "user-two", completed.uid: "user-two",
    }
    assert completed.due == recurring.due
    active = next(task for task in entity._attr_todo_items if task.uid == recurring.uid)
    assert active.status is TodoItemStatus.NEEDS_ACTION


@pytest.mark.asyncio
async def test_invalid_assignee_does_not_create_task(tmp_path, mock_hass):
    """Inactive or unknown users cannot receive new tasks."""
    mock_hass.auth.async_get_user = AsyncMock(return_value=None)
    entity = _make_entity(tmp_path, mock_hass)
    with pytest.raises(ServiceValidationError):
        await entity._async_add_assigned_task("Clean", "missing-user")
    assert not entity._calendar.todos


def test_ha_item_to_ical_with_due_date() -> None:
    """_ha_item_to_ical preserves date-only due."""
    due = datetime.date(2025, 6, 15)
    item = TodoItem(uid="x", summary="Task", due=due, status=TodoItemStatus.NEEDS_ACTION)
    todo = _ha_item_to_ical(item)
    assert todo.due == due


def test_quick_tags_combine_dates_times_and_recurrence() -> None:
    """Quick deadline tags compose regardless of their position in the title."""
    now = datetime.datetime(2026, 12, 6, 12, tzinfo=datetime.UTC)

    task = _parse_quick_tags(
        "Pagar cuenta *20:30 *mañana !2", shopping=False, now=now
    )
    assert task.summary == "Pagar cuenta"
    assert task.priority == 2
    assert task.due == datetime.datetime(2026, 12, 7, 20, 30, tzinfo=datetime.UTC)
    assert _parse_quick_tags("Pago !5", shopping=False, now=now).priority == 5
    invalid = _parse_quick_tags("Pago !6", shopping=False, now=now)
    assert invalid.priority is None
    assert invalid.summary == "Pago !6"

    weekly = _parse_quick_tags(
        "Sacar basura **martes *21:00", shopping=False, now=now
    )
    assert weekly.summary == "Sacar basura"
    assert weekly.rrule == "FREQ=WEEKLY;BYDAY=TU"
    assert weekly.due == datetime.datetime(2026, 12, 8, 21, tzinfo=datetime.UTC)

    daily = _parse_quick_tags("Medicina **20:30", shopping=False, now=now)
    assert daily.rrule == "FREQ=DAILY;INTERVAL=1"
    assert daily.due == datetime.datetime(2026, 12, 6, 20, 30, tzinfo=datetime.UTC)


def test_quick_tags_support_quantity_dates_and_intervals() -> None:
    """Shopping quantities and the documented human date forms are recognized."""
    now = datetime.datetime(2026, 12, 6, 22, tzinfo=datetime.UTC)
    product = _parse_quick_tags("Bebida #2", shopping=True, now=now)
    assert product.summary == "Bebida"
    assert product.quantity == "2"

    natural_amount = _parse_quick_tags(
        "aceitunas 250 g", shopping=True, now=now
    )
    assert natural_amount.summary == "Aceitunas"
    assert natural_amount.quantity == "250"
    assert natural_amount.unit == "g"

    for text, quantity, unit in [
        ("milk 8 fl oz", "8", "fl oz"), ("milk 1 US gal", "1", "US gal"),
        ("milk 1 imp gal", "1", "imp gal"), ("rice 2 lbs", "2", "lb"),
        ("milk 1 1/2 gal", "1.5", "gal"), ("milk 1/2 pt", "1/2", "pt"),
    ]:
        parsed = _parse_quick_tags(text, shopping=True, now=now)
        assert parsed.summary == text.split()[0].capitalize()
        assert (parsed.quantity, parsed.unit) == (quantity, unit)

    exact = _parse_quick_tags("Regalo *21/12/26", shopping=False, now=now)
    assert exact.due == datetime.date(2026, 12, 21)

    fortnightly = _parse_quick_tags("Reporte **2semanas", shopping=False, now=now)
    assert fortnightly.rrule == "FREQ=WEEKLY;INTERVAL=2"
    assert fortnightly.due == datetime.date(2026, 12, 20)

    next_time = _parse_quick_tags("Preparar café *20:30", shopping=False, now=now)
    assert next_time.due == datetime.datetime(2026, 12, 7, 20, 30, tzinfo=datetime.UTC)


@pytest.mark.parametrize(
    ("text", "summary", "due"),
    [
        ("comprar pan mañana", "Comprar pan", datetime.date(2026, 12, 7)),
        (
            "llamar a Ana hoy a las 21:00",
            "Llamar a Ana",
            datetime.datetime(2026, 12, 6, 21, tzinfo=datetime.UTC),
        ),
        (
            "enviar informe mañana a las 09:30",
            "Enviar informe",
            datetime.datetime(2026, 12, 7, 9, 30, tzinfo=datetime.UTC),
        ),
        ("reunión el martes", "Reunión", datetime.date(2026, 12, 8)),
        ("tomar medicina en 2 días", "Tomar medicina", datetime.date(2026, 12, 8)),
    ],
)
def test_natural_language_deadlines(
    text: str, summary: str, due: datetime.date | datetime.datetime
) -> None:
    """Common deadline phrases work without requiring a quick-tag prefix."""
    now = datetime.datetime(2026, 12, 6, 22, tzinfo=datetime.UTC)

    parsed = _parse_quick_tags(text, shopping=False, now=now)

    assert parsed.summary == summary
    assert parsed.due == due


@pytest.mark.parametrize(
    ("text", "summary", "rrule", "due"),
    [
        (
            "reunión de equipo todos los lunes a las 12:00",
            "Reunión de equipo",
            "FREQ=WEEKLY;BYDAY=MO",
            datetime.datetime(2026, 12, 7, 12, tzinfo=datetime.UTC),
        ),
        (
            "ir al gimnasio lunes miércoles y viernes",
            "Ir al gimnasio",
            "FREQ=WEEKLY;BYDAY=MO,WE,FR",
            datetime.date(2026, 12, 7),
        ),
        (
            "publicar informe el primer viernes de cada semana",
            "Publicar informe",
            "FREQ=WEEKLY;BYDAY=FR",
            datetime.date(2026, 12, 11),
        ),
        (
            "cerrar cuentas el primer viernes de cada mes",
            "Cerrar cuentas",
            "FREQ=MONTHLY;BYDAY=1FR",
            datetime.date(2027, 1, 1),
        ),
        (
            "close accounts the first Friday of every month",
            "Close accounts",
            "FREQ=MONTHLY;BYDAY=1FR",
            datetime.date(2027, 1, 1),
        ),
    ],
)
def test_natural_language_recurrence(
    text: str,
    summary: str,
    rrule: str,
    due: datetime.date | datetime.datetime,
) -> None:
    """Weekly and ordinal recurrence phrases become RRULE metadata."""
    now = datetime.datetime(2026, 12, 6, 22, tzinfo=datetime.UTC)

    parsed = _parse_quick_tags(text, shopping=False, now=now)

    assert parsed.summary == summary
    assert parsed.rrule == rrule
    assert parsed.due == due


# ---------------------------------------------------------------------------
# CRUD tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_async_added_to_hass_initialises_todo_items(tmp_path: Path, mock_hass) -> None:
    """async_added_to_hass must populate _attr_todo_items so the panel sees the entity."""
    entity = _make_entity(tmp_path, mock_hass)
    # Before async_added_to_hass the items must be None (nothing has run yet)
    assert entity._attr_todo_items is None
    await entity.async_added_to_hass()
    # After async_added_to_hass items must be a list (possibly empty) – never None
    assert entity._attr_todo_items is not None
    assert isinstance(entity._attr_todo_items, list)


@pytest.mark.asyncio
async def test_create_todo_item(tmp_path: Path, mock_hass) -> None:
    """Creating a task adds it to the entity's todo list."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(summary="Walk the dog", status=TodoItemStatus.NEEDS_ACTION)
    await entity.async_create_todo_item(item)
    await entity.async_update()
    summaries = [t.summary for t in (entity._attr_todo_items or [])]
    assert "Walk the dog" in summaries


@pytest.mark.asyncio
async def test_created_task_uppercases_its_first_letter(tmp_path: Path, mock_hass) -> None:
    """New task names start with an uppercase letter, including after punctuation."""
    entity = _make_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(summary="¿comprar pan?"))

    assert entity._calendar.todos[0].summary == "¿Comprar pan?"


@pytest.mark.asyncio
async def test_create_task_expands_quick_tags(tmp_path, mock_hass, monkeypatch):
    """Creation stores clean text plus assignment, priority, due date and RRULE."""
    from custom_components.better_todo import todo as todo_module

    now = datetime.datetime(2026, 12, 6, 12, tzinfo=datetime.UTC)
    monkeypatch.setattr(todo_module.dt_util, "now", lambda: now)
    mock_hass.auth.async_get_users = AsyncMock(return_value=[
        SimpleNamespace(
            id="ana-id", name="Ana María", is_active=True, system_generated=False
        )
    ])
    entity = _make_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(
        summary='Informe !3 +ana **martes *21:00 @"Oficina central" // Revisar el !2 con @Luis',
        status=TodoItemStatus.NEEDS_ACTION,
        description="[category:Work]\n\nSend to the team",
    ))

    stored = entity._calendar.todos[0]
    assert stored.summary == "Informe"
    assert stored.priority == 3
    assert stored.due == datetime.datetime(2026, 12, 8, 21, tzinfo=datetime.UTC)
    attrs = entity.extra_state_attributes
    assert attrs["task_assignees"] == {stored.uid: "ana-id"}
    assert attrs["task_priorities"] == {stored.uid: 3}
    assert attrs["task_recurrence"][stored.uid] == "FREQ=WEEKLY;BYDAY=TU"
    assert attrs["task_details"][stored.uid]["category"] == "Work"
    assert entity._attr_todo_items[0].description == "Send to the team\n\nRevisar el !2 con @Luis"
    assert attrs["task_locations"] == {stored.uid: "Oficina central"}

    stored.priority = 9
    assert entity.extra_state_attributes["task_priorities"] == {stored.uid: 5}

    await entity._async_set_task_priority(stored.uid, 1)
    assert entity._calendar.todos[0].priority == 1
    assert entity.extra_state_attributes["task_priorities"] == {stored.uid: 1}
    await entity._async_set_task_priority(stored.uid)
    assert entity._calendar.todos[0].priority is None
    assert entity.extra_state_attributes["task_priorities"] == {}


@pytest.mark.asyncio
async def test_quick_assignee_uses_username_and_rejects_ambiguous_partial_names(tmp_path, mock_hass):
    users = [
        SimpleNamespace(
            id="one", name="Edison Montes", is_active=True, system_generated=False,
            credentials=[SimpleNamespace(auth_provider_type="homeassistant", data={"username": "edison"})],
        ),
        SimpleNamespace(
            id="two", name="Edith Pérez", is_active=True, system_generated=False, credentials=[],
        ),
    ]
    mock_hass.auth.async_get_users = AsyncMock(return_value=users)
    entity = _make_entity(tmp_path, mock_hass)
    assert await entity._async_resolve_quick_assignee("edison") == "one"
    assert await entity._async_resolve_quick_assignee("perez") == "two"
    with pytest.raises(ServiceValidationError, match="ambiguous"):
        await entity._async_resolve_quick_assignee("edi")


@pytest.mark.asyncio
async def test_create_shopping_item_expands_quantity_tag(tmp_path, mock_hass):
    """A shopping quantity tag overrides the form's default quantity."""
    entity = _make_shopping_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(
        summary="Bebida #2 //Sin azúcar",
        description="[quantity:1]",
        status=TodoItemStatus.NEEDS_ACTION,
    ))

    stored = entity._calendar.todos[0]
    assert stored.summary == "Bebida"
    assert entity.extra_state_attributes["task_details"][stored.uid]["quantity_value"] == "2"
    assert entity.extra_state_attributes["task_details"][entity._calendar.todos[0].uid]["notes"] == "Sin azúcar"


@pytest.mark.asyncio
async def test_create_shopping_item_parses_natural_quantity_and_unit(tmp_path, mock_hass):
    """A trailing amount is removed from the product name and stored as metadata."""
    entity = _make_shopping_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(summary="aceitunas 250 g"))

    stored = entity._calendar.todos[0]
    assert stored.summary == "Aceitunas"
    assert entity._attr_todo_items[0].summary == "Aceitunas (250)"
    assert entity.extra_state_attributes["task_details"][stored.uid] == {
        "summary": "Aceitunas",
        "quantity": "250 g",
        "quantity_value": "250",
        "unit": "g",
        "category": "canned_jarred",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("tag", ['@Panadería', '@"Panaderia"', '@bakery'])
async def test_shopping_category_tag_overrides_form_and_automatic_category(tmp_path, mock_hass, tag):
    entity = _make_shopping_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(
        summary=f"aceitunas 250 g {tag} // Para la cena",
        description="[quantity:1] [category:produce] [category_mode:manual]",
    ))
    stored = entity._calendar.todos[0]
    details = entity.extra_state_attributes["task_details"][stored.uid]
    assert stored.summary == "Aceitunas"
    assert details["quantity_value"] == "250"
    assert details["unit"] == "g"
    assert details["category"] == "bakery"
    assert details["category_mode"] == "manual"
    assert details["notes"] == "Para la cena"


@pytest.mark.asyncio
async def test_category_tags_resolve_custom_and_renamed_labels_and_reject_unknown(tmp_path, mock_hass):
    entity = _make_shopping_entity(tmp_path, mock_hass)
    await entity._async_add_shopping_category("Feria local")
    entity.rename_shopping_category("produce", "Verdulería")
    for tag, expected in [('@feria-local', "Feria local"), ('@verduleria', "produce")]:
        await entity.async_create_todo_item(TodoItem(summary=f"manzanas 2 kg {tag}"))
        stored = entity._calendar.todos[-1]
        assert entity.extra_state_attributes["task_details"][stored.uid]["category"] == expected
    count = len(entity._calendar.todos)
    with pytest.raises(ServiceValidationError, match="Unknown or ambiguous"):
        await entity.async_create_todo_item(TodoItem(summary="pan @Inexistente"))
    assert len(entity._calendar.todos) == count


@pytest.mark.asyncio
@pytest.mark.parametrize("tag", ["@frutas-y-verduras", "@FRUTAS-Y-VERDURAS", '@"Frutas y verduras"'])
async def test_hyphenated_category_tag_resolves_to_internal_category(tmp_path, mock_hass, tag):
    entity = _make_shopping_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(summary=f"manzanas 2 kg {tag}"))
    stored = entity._calendar.todos[0]
    details = entity.extra_state_attributes["task_details"][stored.uid]
    assert stored.summary == "Manzanas"
    assert details["category"] == "produce"
    assert details["category_mode"] == "manual"
    assert details["quantity_value"] == "2"
    assert details["unit"] == "kg"


@pytest.mark.asyncio
async def test_delete_todo_item(tmp_path: Path, mock_hass) -> None:
    """Deleting a task removes it from the entity's todo list."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(summary="Temporary task", status=TodoItemStatus.NEEDS_ACTION)
    await entity.async_create_todo_item(item)
    await entity.async_update()
    uid = entity._attr_todo_items[0].uid
    await entity.async_delete_todo_items([uid])
    await entity.async_update()
    assert entity._attr_todo_items == []


@pytest.mark.asyncio
async def test_update_todo_item_status(tmp_path: Path, mock_hass) -> None:
    """Marking a non-recurring task completed sets its status."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(summary="One-off task", status=TodoItemStatus.NEEDS_ACTION)
    await entity.async_create_todo_item(item)
    await entity.async_update()
    task = entity._attr_todo_items[0]

    updated = TodoItem(uid=task.uid, summary=task.summary, status=TodoItemStatus.COMPLETED)
    await entity.async_update_todo_item(updated)
    await entity.async_update()
    completed = next(t for t in entity._attr_todo_items if t.uid == task.uid)
    assert completed.status == TodoItemStatus.COMPLETED
    assert completed.completed is not None


@pytest.mark.asyncio
async def test_completed_task_cleanup_runs_at_startup_and_daily(tmp_path, mock_hass, monkeypatch):
    """Purge only expired completed tasks and persist the result."""
    from custom_components.better_todo import todo as todo_module

    entity = _make_entity(tmp_path, mock_hass)
    now = datetime.datetime(2028, 2, 29, 10, tzinfo=datetime.UTC)
    monkeypatch.setattr(todo_module.dt_util, "now", lambda: now)
    unsubscribe = MagicMock()
    schedule = MagicMock(return_value=unsubscribe)
    entity.async_on_remove = MagicMock()
    monkeypatch.setattr(todo_module, "async_track_time_interval", schedule)

    def stored_task(uid, status, completion=None):
        task = _ha_item_to_ical(TodoItem(uid=uid, summary=uid, status=status))
        task.completed = completion
        return task

    complete = TodoItemStatus.COMPLETED
    open_status = TodoItemStatus.NEEDS_ACTION
    january = datetime.datetime(2028, 1, 31, 10, tzinfo=datetime.UTC)
    entity._calendar.todos.extend([
        stored_task("expired", complete, january - datetime.timedelta(minutes=1)),
        stored_task("limit", complete, january),
        stored_task("legacy", complete),
        stored_task("open", open_status, january),
    ])
    await entity.async_added_to_hass()
    assert [item.uid for item in entity._attr_todo_items] == ["limit", "legacy", "open"]
    entity.async_on_remove.assert_called_once_with(unsubscribe)
    _, callback, interval = schedule.call_args.args
    assert interval == datetime.timedelta(days=1)
    await callback(now + interval)
    assert [item.uid for item in entity._attr_todo_items] == ["legacy", "open"]
    restored = IcsCalendarStream.calendar_from_ics(await entity._store.async_load())
    assert [item.uid for item in restored.todos] == ["legacy", "open"]


@pytest.mark.asyncio
@pytest.mark.parametrize("shopping", [False, True])
async def test_weekly_retention_cleans_completed_items_and_updates_list_totals(tmp_path, mock_hass, shopping):
    entry = SimpleNamespace(options={CONF_COMPLETED_RETENTION_MONTHS: 2, CONF_COMPLETED_RETENTION_WEEKS: 2})
    entity = _make_shopping_entity(tmp_path, mock_hass, entry) if shopping else _make_entity(tmp_path, mock_hass)
    entity._config_entry = entry
    now = datetime.datetime(2026, 12, 30, 12, tzinfo=datetime.UTC)
    for uid, days, status in [
        ("old", 15, TodoItemStatus.COMPLETED),
        ("boundary", 14, TodoItemStatus.COMPLETED),
        ("recent", 13, TodoItemStatus.COMPLETED),
        ("open", 20, TodoItemStatus.NEEDS_ACTION),
    ]:
        todo = _ha_item_to_ical(TodoItem(uid=uid, summary=uid, status=status))
        todo.completed = now - datetime.timedelta(days=days)
        entity._calendar.todos.append(todo)
    await entity.async_update()
    assert len(entity._attr_todo_items) == 4
    await entity._async_cleanup_completed(now)
    assert [item.uid for item in entity._attr_todo_items] == ["boundary", "recent", "open"]
    await entity._async_cleanup_completed(now + datetime.timedelta(seconds=1))
    assert [item.uid for item in entity._attr_todo_items] == ["recent", "open"]
    restored = IcsCalendarStream.calendar_from_ics(await entity._store.async_load())
    assert [todo.uid for todo in restored.todos] == ["recent", "open"]


def test_weekly_retention_keeps_local_wall_time_across_daylight_saving():
    from zoneinfo import ZoneInfo
    from custom_components.better_todo.todo import _completion_expired
    zone = ZoneInfo("America/New_York")
    completed = datetime.datetime(2026, 3, 1, 12, tzinfo=zone)
    boundary = datetime.datetime(2026, 3, 8, 12, tzinfo=zone).astimezone(datetime.UTC)
    assert not _completion_expired(completed, boundary, zone, 1, weeks=1)
    assert _completion_expired(completed, boundary + datetime.timedelta(seconds=1), zone, 1, weeks=1)


@pytest.mark.asyncio
async def test_failed_cleanup_keeps_the_completed_task(tmp_path, mock_hass):
    """A failed write leaves the calendar intact."""
    entity = _make_entity(tmp_path, mock_hass)
    task = _ha_item_to_ical(TodoItem(uid="old", status=TodoItemStatus.COMPLETED))
    task.completed = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)
    entity._calendar.todos.append(task)
    await entity._async_save()
    original = await entity._store.async_load()
    entity._store.async_store = AsyncMock(side_effect=OSError("write failed"))

    assert not await entity._async_purge_completed(datetime.datetime(2026, 3, 1, tzinfo=datetime.UTC))
    assert entity._calendar.todos == [task]
    assert await entity._store.async_load() == original


@pytest.mark.asyncio
async def test_disabled_cleanup_preserves_tasks_until_reenabled(tmp_path, mock_hass, monkeypatch):
    """Both startup and daily cleanup respect changes to the enabled option."""
    from custom_components.better_todo import todo as todo_module

    entry = SimpleNamespace(
        options={CONF_COMPLETED_CLEANUP_ENABLED: False}, add_update_listener=MagicMock(),
    )
    entity = _make_entity(tmp_path, mock_hass)
    entity._config_entry = entry
    now = datetime.datetime(2026, 11, 25, 12, tzinfo=datetime.UTC)
    monkeypatch.setattr(todo_module.dt_util, "now", lambda: now)
    task = _ha_item_to_ical(TodoItem(uid="old", status=TodoItemStatus.COMPLETED))
    task.completed = now.replace(month=7)
    entity._calendar.todos.append(task)
    await entity._async_save()
    saved = await entity._store.async_load()

    await entity.async_added_to_hass()
    await entity._async_cleanup_completed(now + datetime.timedelta(days=1))
    assert [item.uid for item in entity._attr_todo_items] == ["old"]
    assert await entity._store.async_load() == saved

    entry.options = {CONF_COMPLETED_CLEANUP_ENABLED: True}
    await entity._async_cleanup_completed(now + datetime.timedelta(days=2))
    assert entity._attr_todo_items == []
    assert IcsCalendarStream.calendar_from_ics(await entity._store.async_load()).todos == []


# ---------------------------------------------------------------------------
# Recurrence tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_set_task_recurrence_service(tmp_path: Path, mock_hass) -> None:
    """set_task_recurrence service sets RRULE on a task."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(
        summary="Weekly standup",
        status=TodoItemStatus.NEEDS_ACTION,
        due=datetime.date(2025, 6, 2),
    )
    await entity.async_create_todo_item(item)
    await entity.async_update()
    uid = entity._attr_todo_items[0].uid

    await entity._async_set_task_recurrence(
        item=uid, rrule="FREQ=WEEKLY;BYDAY=MO"
    )

    attrs = entity.extra_state_attributes
    assert uid in attrs.get("task_recurrence", {})
    assert "WEEKLY" in attrs["task_recurrence"][uid]


@pytest.mark.asyncio
@pytest.mark.parametrize("timed", [False, True])
async def test_recurring_task_auto_advances(tmp_path: Path, mock_hass, monkeypatch, timed) -> None:
    """Completing an unbounded series records each occurrence and advances it."""
    from custom_components.better_todo import todo as todo_module

    entity = _make_entity(tmp_path, mock_hass)
    now = datetime.datetime(2026, 11, 25, 12, tzinfo=datetime.UTC)
    monkeypatch.setattr(todo_module.dt_util, "now", lambda: now)
    due = now if timed else now.date()
    day = datetime.timedelta(days=1)
    item = TodoItem(
        summary="Daily standup", status=TodoItemStatus.NEEDS_ACTION, due=due,
        description="[category:Work]\n\nPrepare notes",
    )
    await entity.async_create_todo_item(item)
    uid = entity._attr_todo_items[0].uid

    await entity._async_set_task_recurrence(item=uid, rrule="FREQ=DAILY")

    # Complete one due today and another early. Both should advance forward.
    for _ in range(2):
        active = next(task for task in entity._attr_todo_items if task.uid == uid)
        await entity.async_update_todo_item(replace(active, status=TodoItemStatus.COMPLETED))

    active, *completed = entity._attr_todo_items
    assert active.uid == uid
    assert active.status is TodoItemStatus.NEEDS_ACTION
    assert active.due == due + 2 * day
    assert entity.extra_state_attributes["task_recurrence"].keys() == {uid}
    assert len({task.uid for task in entity._attr_todo_items}) == 3
    assert [task.due for task in completed] == [due, due + day]
    for task in completed:
        assert task.summary == active.summary
        assert task.status is TodoItemStatus.COMPLETED
        assert task.completed == now
        assert task.description == "Prepare notes"
        assert entity.extra_state_attributes["task_details"][task.uid]["category"] == "Work"

    await entity._async_cleanup_completed(now.replace(month=12, day=26))
    assert [task.uid for task in entity._attr_todo_items] == [uid]


@pytest.mark.asyncio
async def test_reopening_latest_occurrence_restores_recurring_task_after_reload(tmp_path, mock_hass, monkeypatch):
    from custom_components.better_todo import todo as todo_module

    now = datetime.datetime(2026, 12, 15, 12, tzinfo=datetime.UTC)
    monkeypatch.setattr(todo_module.dt_util, "now", lambda: now)
    entity = _make_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(summary="Daily task", due=now.date()))
    active = entity._attr_todo_items[0]
    await entity._async_set_task_recurrence(item=active.uid, rrule="FREQ=DAILY")
    await entity.async_update_todo_item(replace(active, status=TodoItemStatus.COMPLETED))
    entity._calendar = IcsCalendarStream.calendar_from_ics(await entity._store.async_load())
    await entity.async_update()
    _, completed = entity._attr_todo_items
    await entity.async_update_todo_item(replace(completed, status=TodoItemStatus.NEEDS_ACTION))
    [restored] = entity._attr_todo_items
    assert restored.uid == active.uid
    assert restored.due == now.date()
    assert restored.status is TodoItemStatus.NEEDS_ACTION
    assert "DAILY" in entity.extra_state_attributes["task_recurrence"][active.uid]


@pytest.mark.asyncio
async def test_final_recurring_occurrence_is_only_completed_once(tmp_path, mock_hass, monkeypatch):
    """A series with no future occurrence keeps a single completed record."""
    from custom_components.better_todo import todo as todo_module

    now = datetime.datetime(2026, 11, 25, 12, tzinfo=datetime.UTC)
    monkeypatch.setattr(todo_module.dt_util, "now", lambda: now)
    entity = _make_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(summary="Last task", due=now.date()))
    uid = entity._attr_todo_items[0].uid
    await entity._async_set_task_recurrence(item=uid, rrule="FREQ=DAILY;COUNT=1")
    updated = replace(entity._attr_todo_items[0], status=TodoItemStatus.COMPLETED)
    await entity.async_update_todo_item(updated)
    await entity.async_update_todo_item(updated)

    [completed] = entity._attr_todo_items
    assert completed.uid == uid
    assert completed.due == now.date()
    assert completed.status is TodoItemStatus.COMPLETED
    assert completed.completed is not None


@pytest.mark.asyncio
async def test_failed_recurring_completion_rolls_back(tmp_path, mock_hass, monkeypatch):
    """A failed write keeps both the saved calendar and the active occurrence intact."""
    from custom_components.better_todo import todo as todo_module

    now = datetime.datetime(2026, 11, 25, 12, tzinfo=datetime.UTC)
    monkeypatch.setattr(todo_module.dt_util, "now", lambda: now)
    entity = _make_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(summary="Repeat task", due=now.date()))
    await entity._async_set_task_recurrence(item=entity._attr_todo_items[0].uid, rrule="FREQ=DAILY")
    [active] = entity._attr_todo_items
    original = await entity._store.async_load()
    entity._store.async_store = AsyncMock(side_effect=OSError("write failed"))

    with pytest.raises(OSError, match="write failed"):
        await entity.async_update_todo_item(replace(active, status=TodoItemStatus.COMPLETED))

    await entity.async_update()
    assert entity._attr_todo_items == [active]
    assert await entity._store.async_load() == original


@pytest.mark.asyncio
async def test_remove_recurrence(tmp_path: Path, mock_hass) -> None:
    """Passing empty rrule removes recurrence from a task."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(
        summary="Weekly report",
        status=TodoItemStatus.NEEDS_ACTION,
        due=datetime.date(2025, 6, 2),
    )
    await entity.async_create_todo_item(item)
    await entity.async_update()
    uid = entity._attr_todo_items[0].uid

    await entity._async_set_task_recurrence(item=uid, rrule="FREQ=WEEKLY")
    await entity._async_set_task_recurrence(item=uid, rrule="")

    attrs = entity.extra_state_attributes
    assert uid not in attrs.get("task_recurrence", {})


@pytest.mark.asyncio
async def test_setup_entry_adds_default_shopping_list_once(tmp_path, mock_hass) -> None:
    """Setting up entries always includes one default Shopping List entity."""
    mock_hass.data = {}
    mock_hass.config.path = lambda *parts: str(tmp_path.joinpath(*parts))
    added_entities: list[list[BetterTodoListEntity]] = []

    def _add_entities(entities, update_before_add=False) -> None:  # noqa: ANN001, ARG001
        added_entities.append(list(entities))

    entry_one = SimpleNamespace(
        unique_id=None,
        runtime_data=_make_entity(tmp_path / "my_tasks", mock_hass)._store,
        title="My Tasks",
        entry_id="entry-1",
        domain="better_todo",
        data={CONF_STORAGE_KEY: "my_tasks"},
        options={},
    )
    await async_setup_entry(mock_hass, entry_one, _add_entities)

    entry_two = SimpleNamespace(
        unique_id=None,
        runtime_data=_make_entity(tmp_path / "work", mock_hass)._store,
        title="Work",
        entry_id="entry-2",
        domain="better_todo",
        data={CONF_STORAGE_KEY: "work"},
        options={},
    )
    await async_setup_entry(mock_hass, entry_two, _add_entities)

    first_names = [entity._attr_name for entity in added_entities[0]]
    second_names = [entity._attr_name for entity in added_entities[1]]
    assert "My Tasks" in first_names
    assert any(
        isinstance(e, ShoppingListTodoListEntity) for e in added_entities[0]
    ), "First setup must include a ShoppingListTodoListEntity"
    assert second_names == ["Work"]

    # Change the first entry's options after setup and run the next daily cleanup.
    entry_one.options = {CONF_COMPLETED_RETENTION_MONTHS: 2}
    completed_at = datetime.datetime(2028, 1, 31, 10, tzinfo=datetime.UTC)
    for entity in [*added_entities[0], *added_entities[1]]:
        entity.hass = mock_hass
        task = _ha_item_to_ical(TodoItem(summary="Done", status=TodoItemStatus.COMPLETED))
        task.completed = completed_at
        entity._calendar.todos.append(task)
        await entity._async_cleanup_completed(datetime.datetime(2028, 3, 1, tzinfo=datetime.UTC))
        assert bool(entity._calendar.todos) == (entity in added_entities[0])

    limit = datetime.datetime(2028, 3, 31, 10, tzinfo=datetime.UTC)
    for entity in added_entities[0]:
        assert not await entity._async_purge_completed(limit)
        assert await entity._async_purge_completed(limit + datetime.timedelta(seconds=1))


@pytest.mark.parametrize(
    ("product", "category"),
    [
        ("Manzanas verdes", "produce"),
        ("2 botellas de leche", "dairy_eggs"),
        ("Papel higiénico", "household"),
        ("Cat food", "pets"),
        ("Camarones congelados", "frozen"),
        ("Atún en lata", "canned_jarred"),
        ("Salmón", "seafood"),
        ("Leche de avena", "plant_based"),
        ("Pañales", "baby"),
        ("Harina de arroz", "baking"),
        ("Pasta dental", "personal_care"),
        ("Jugo de naranja", "beverages"),
        ("Algo totalmente nuevo", "other"),
    ],
)
def test_shopping_products_are_automatically_categorized(
    product: str, category: str
) -> None:
    """Product matching is predefined, accent-insensitive and has a fallback."""
    assert _shopping_category_for_product(product) == category


@pytest.mark.asyncio
async def test_shopping_item_stores_quantity_category_and_no_due_date(
    tmp_path: Path, mock_hass
) -> None:
    """Creating a product applies shopping metadata and removes deadlines."""
    entity = _make_shopping_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(
        summary="Leche entera",
        due=datetime.date(2026, 12, 1),
        description="[quantity:2 L]\n\nComprar fría",
        status=TodoItemStatus.NEEDS_ACTION,
    ))

    item = entity._attr_todo_items[0]
    assert item.due is None
    assert item.summary == "Leche entera (2)"
    assert item.description is None
    assert entity.extra_state_attributes["task_details"][item.uid] == {
        "summary": "Leche entera",
        "quantity": "2 L",
        "quantity_value": "2",
        "unit": "L",
        "category": "dairy_eggs",
        "notes": "Comprar fría",
    }
    assert entity.extra_state_attributes["shopping_categories"][-1] == "other"
    await entity.async_update_todo_item(replace(item, summary="Leche entera (3)"))
    assert entity._attr_todo_items[0].summary == "Leche entera (3)"
    assert _decode_description(entity._calendar.todos[0].description) == (
        "3 L", "dairy_eggs", "Comprar fría",
    )

    await entity.async_create_todo_item(TodoItem(summary="Bebida (2)"))
    assert entity._attr_todo_items[-1].summary == "Bebida (2)"
    assert entity._calendar.todos[-1].summary == "Bebida"


@pytest.mark.asyncio
async def test_renaming_shopping_item_moves_it_to_new_category(
    tmp_path: Path, mock_hass
) -> None:
    """Changing a product name automatically recalculates its category."""
    entity = _make_shopping_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(
        summary="Pan integral",
        description="[quantity:1]",
        status=TodoItemStatus.NEEDS_ACTION,
    ))
    original = entity._attr_todo_items[0]

    await entity.async_update_todo_item(TodoItem(
        uid=original.uid,
        summary="Shampoo",
        due=datetime.date(2026, 12, 1),
        description=original.description,
        status=original.status,
    ))

    updated = entity._attr_todo_items[0]
    assert updated.due is None
    assert entity.extra_state_attributes["task_details"][updated.uid]["category"] == (
        "personal_care"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("product", "description", "unit"),
    [
        ("Leche entera", "[quantity:2]", "L"),
        ("Arroz", "[quantity:2]", "kg"),
        ("Queso", "[quantity:2]", "g"),
        ("Huevos", "[quantity:2]", "u"),
        ("Agua mineral", "[quantity:2] [unit:mL]", "mL"),
    ],
)
async def test_new_shopping_units_are_suggested_and_can_be_cleared(
    tmp_path: Path, mock_hass, product: str, description: str, unit: str
) -> None:
    entity = _make_shopping_entity(tmp_path, mock_hass)
    await entity.async_create_todo_item(TodoItem(summary=product, description=description))
    item = entity._attr_todo_items[0]
    assert entity.extra_state_attributes["task_details"][item.uid]["unit"] == unit

    await entity.async_update_todo_item(replace(item, description="[quantity:3] [unit:oz]"))
    assert entity.extra_state_attributes["task_details"][item.uid]["unit"] == "oz"
    item = entity._attr_todo_items[0]
    await entity.async_update_todo_item(replace(item, description="[quantity:3]"))
    assert "unit" not in entity.extra_state_attributes["task_details"][item.uid]


@pytest.mark.asyncio
async def test_shopping_list_learns_manual_product_category(
    tmp_path: Path, mock_hass
) -> None:
    """A manual move becomes the default category for that product name."""
    entry = SimpleNamespace(options={})
    entity = _make_shopping_entity(tmp_path, mock_hass, entry)
    await entity.async_create_todo_item(TodoItem(
        summary="Leche entera",
        description="[quantity:1 L]",
        status=TodoItemStatus.NEEDS_ACTION,
    ))
    original = entity._attr_todo_items[0]
    await entity.async_update_todo_item(TodoItem(
        uid=original.uid,
        summary=original.summary,
        description=(
            "[quantity:1 L] [category:produce] [category_mode:manual]"
        ),
        status=original.status,
    ))

    await entity.async_create_todo_item(TodoItem(
        summary="LECHE ENTERA",
        description="[quantity:2 L]",
        status=TodoItemStatus.NEEDS_ACTION,
    ))

    categories = entity.extra_state_attributes["task_details"]
    assert all(details["category"] == "produce" for details in categories.values())
    saved_options = mock_hass.config_entries.async_update_entry.call_args.kwargs["options"]
    assert saved_options[CONF_SHOPPING_CATEGORY_OVERRIDES] == {
        "leche entera": "produce"
    }


@pytest.mark.asyncio
async def test_custom_shopping_categories_survive_reload_and_are_learned(tmp_path, mock_hass):
    """An empty category persists and can later become a learned destination."""
    entry = SimpleNamespace(options={CONF_COMPLETED_RETENTION_MONTHS: 3})
    mock_hass.config_entries.async_update_entry.side_effect = (
        lambda entry, *, options: setattr(entry, "options", options)
    )
    entity = _make_shopping_entity(tmp_path, mock_hass, entry)
    await entity._async_add_shopping_category("  Feria local  ")
    assert entry.options[CONF_SHOPPING_CUSTOM_CATEGORIES] == ["Feria local"]
    assert entry.options[CONF_COMPLETED_RETENTION_MONTHS] == 3

    entity = _make_shopping_entity(tmp_path, mock_hass, entry)
    assert "Feria local" in entity.extra_state_attributes["shopping_categories"]
    with pytest.raises(ServiceValidationError, match="already exists"):
        await entity._async_add_shopping_category("FÉRIA LOCAL")
    with pytest.raises(ServiceValidationError, match="without brackets"):
        await entity._async_add_shopping_category("Feria [local]")

    await entity.async_create_todo_item(TodoItem(summary="Manzanas"))
    item = entity._attr_todo_items[0]
    await entity.async_update_todo_item(replace(
        item, description="[quantity:2] [category:Feria local] [category_mode:manual]"
    ))
    assert entity.extra_state_attributes["task_details"][item.uid]["category"] == "Feria local"

    await entity._async_rename_shopping_category("Feria local", "Mercado")
    await entity._async_rename_shopping_category("produce", "Vegetales frescos")
    labels = {"Feria local": "Mercado", "produce": "Vegetales frescos"}
    assert entry.options[CONF_SHOPPING_CATEGORY_LABELS] == labels
    assert entity.extra_state_attributes["task_details"][item.uid]["category"] == "Feria local"
    with pytest.raises(ServiceValidationError, match="already exists"):
        await entity._async_rename_shopping_category("produce", "MÉRCADO")
    with pytest.raises(ServiceValidationError, match="does not exist"):
        await entity._async_rename_shopping_category("unknown-category", "Nueva")

    entity = _make_shopping_entity(tmp_path, mock_hass, entry)
    assert entity.extra_state_attributes["shopping_category_labels"] == labels
    await entity.async_create_todo_item(TodoItem(summary="MANZANAS"))
    item = entity._attr_todo_items[0]
    assert entity.extra_state_attributes["task_details"][item.uid]["category"] == "Feria local"


# ---------------------------------------------------------------------------
# Description encode/decode helper tests
# ---------------------------------------------------------------------------


def test_encode_description_quantity_and_category() -> None:
    """Encoding quantity and category produces the expected format."""
    result = _encode_description("2 kg", "Meat", None)
    assert result == "[quantity:2 kg] [category:Meat]"


def test_encode_description_with_notes() -> None:
    """Notes are appended after a blank line."""
    result = _encode_description("500 g", "Dairy", "Pick up at the corner shop")
    assert result == "[quantity:500 g] [category:Dairy]\n\nPick up at the corner shop"


def test_encode_description_with_unit_and_repeat() -> None:
    """Unit and repeat tags are encoded when provided."""
    result = _encode_description(
        "2",
        "Meat",
        "Pick up at the corner shop",
        unit="kg",
        repeat="FREQ=WEEKLY;BYDAY=MO",
    )
    assert (
        result
        == "[quantity:2] [unit:kg] [category:Meat] [repeat:FREQ=WEEKLY;BYDAY=MO]\n\n"
        "Pick up at the corner shop"
    )


def test_encode_description_notes_only() -> None:
    """When only notes are provided the result is just the notes string."""
    result = _encode_description(None, None, "Remember to check expiry date")
    assert result == "Remember to check expiry date"


def test_encode_description_all_none_returns_none() -> None:
    """Encoding nothing returns None."""
    assert _encode_description(None, None, None) is None


def test_decode_description_quantity_and_category() -> None:
    """Decoding a fully-encoded description returns all fields."""
    desc = "[quantity:2] [unit:kg] [category:Meat]\n\nPick up at the butcher"
    qty, cat, notes = _decode_description(desc)
    assert qty == "2 kg"
    assert cat == "Meat"
    assert notes == "Pick up at the butcher"


def test_decode_description_metadata_only() -> None:
    """Decoding metadata-only description leaves notes as None."""
    desc = "[quantity:1] [unit:L] [category:Beverages]"
    qty, cat, notes = _decode_description(desc)
    assert qty == "1 L"
    assert cat == "Beverages"
    assert notes is None


def test_decode_description_legacy_format() -> None:
    """Legacy Quantity/Category lines remain supported."""
    desc = "Quantity: 2 kg\nCategory: Meat\n\nLegacy note"
    qty, cat, notes = _decode_description(desc)
    assert qty == "2 kg"
    assert cat == "Meat"
    assert notes == "Legacy note"


def test_decode_description_none_input() -> None:
    """Decoding None returns a triple of None."""
    assert _decode_description(None) == (None, None, None)


def test_decode_description_plain_notes() -> None:
    """A plain description with no markers is treated as notes."""
    desc = "Just a plain note"
    qty, cat, notes = _decode_description(desc)
    assert qty is None
    assert cat is None
    assert notes == "Just a plain note"


def test_encode_decode_roundtrip() -> None:
    """Encoding then decoding preserves all fields."""
    qty_in, cat_in, notes_in = "3 units", "Electronics", "Handle with care"
    encoded = _encode_description(qty_in, cat_in, notes_in)
    qty_out, cat_out, notes_out = _decode_description(encoded)
    assert qty_out == qty_in
    assert cat_out == cat_in
    assert notes_out == notes_in


# ---------------------------------------------------------------------------
# set_task_details service tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_set_task_details_quantity_and_category(tmp_path: Path, mock_hass) -> None:
    """set_task_details sets quantity and category on the description field."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(summary="Buy groceries", status=TodoItemStatus.NEEDS_ACTION)
    await entity.async_create_todo_item(item)
    await entity.async_update()
    uid = entity._attr_todo_items[0].uid

    call = ServiceCall({ATTR_ITEM: uid, ATTR_QUANTITY: "2 kg", ATTR_CATEGORY: "Meat"})
    await entity._async_set_task_details(call)
    await entity.async_update()

    task = next(t for t in entity._attr_todo_items if t.uid == uid)
    assert task.description is None
    assert _decode_description(entity._calendar.todos[0].description) == ("2 kg", "Meat", None)


@pytest.mark.asyncio
async def test_set_task_details_exposed_in_attributes(tmp_path: Path, mock_hass) -> None:
    """set_task_details makes quantity/category available via extra_state_attributes."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(summary="Pick up parcel", status=TodoItemStatus.NEEDS_ACTION)
    await entity.async_create_todo_item(item)
    await entity.async_update()
    uid = entity._attr_todo_items[0].uid

    call = ServiceCall({ATTR_ITEM: uid, ATTR_QUANTITY: "1", ATTR_CATEGORY: "Logistics"})
    await entity._async_set_task_details(call)

    attrs = entity.extra_state_attributes
    details = attrs.get("task_details", {})
    assert uid in details
    assert details[uid]["quantity"] == "1"
    assert details[uid]["category"] == "Logistics"


@pytest.mark.asyncio
async def test_set_task_details_explicit_unit(tmp_path: Path, mock_hass) -> None:
    """set_task_details supports explicit unit and exposes it in attributes."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(summary="Buy flour", status=TodoItemStatus.NEEDS_ACTION)
    await entity.async_create_todo_item(item)
    await entity.async_update()
    uid = entity._attr_todo_items[0].uid

    call = ServiceCall(
        {ATTR_ITEM: uid, ATTR_QUANTITY: "2", ATTR_UNIT: "kg", ATTR_CATEGORY: "Bakery"}
    )
    await entity._async_set_task_details(call)
    await entity.async_update()

    task = next(t for t in entity._attr_todo_items if t.uid == uid)
    assert task.description is None
    attrs = entity.extra_state_attributes
    details = attrs.get("task_details", {})
    assert details[uid]["quantity"] == "2 kg"
    assert details[uid]["unit"] == "kg"


@pytest.mark.asyncio
async def test_set_task_details_preserves_unchanged_fields(tmp_path: Path, mock_hass) -> None:
    """Calling set_task_details with one field does not wipe the others."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(summary="Monthly budget", status=TodoItemStatus.NEEDS_ACTION)
    await entity.async_create_todo_item(item)
    await entity.async_update()
    uid = entity._attr_todo_items[0].uid

    # First call: set both quantity and category
    await entity._async_set_task_details(
        ServiceCall({ATTR_ITEM: uid, ATTR_QUANTITY: "5", ATTR_CATEGORY: "Finance"})
    )
    # Second call: update only the category
    await entity._async_set_task_details(
        ServiceCall({ATTR_ITEM: uid, ATTR_CATEGORY: "Accounting"})
    )

    attrs = entity.extra_state_attributes
    details = attrs.get("task_details", {})
    assert details[uid]["quantity"] == "5"        # preserved
    assert details[uid]["category"] == "Accounting"  # updated


@pytest.mark.asyncio
async def test_set_task_details_with_notes(tmp_path: Path, mock_hass) -> None:
    """Notes are stored alongside structured metadata."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(summary="Team lunch", status=TodoItemStatus.NEEDS_ACTION)
    await entity.async_create_todo_item(item)
    await entity.async_update()
    uid = entity._attr_todo_items[0].uid

    call = ServiceCall(
        {ATTR_ITEM: uid, ATTR_CATEGORY: "Work", ATTR_NOTES: "Book the usual place"}
    )
    await entity._async_set_task_details(call)
    await entity.async_update()

    task = next(t for t in entity._attr_todo_items if t.uid == uid)
    assert task.description == "Book the usual place"
    await entity.async_update_todo_item(replace(task, description="Book somewhere new"))
    assert entity._attr_todo_items[0].description == "Book somewhere new"
    assert entity.extra_state_attributes["task_details"][uid]["category"] == "Work"


@pytest.mark.asyncio
async def test_set_task_recurrence_updates_repeat_tag(tmp_path: Path, mock_hass) -> None:
    """set_task_recurrence syncs [repeat:*] in task description."""
    entity = _make_entity(tmp_path, mock_hass)
    item = TodoItem(summary="Weekly standup", status=TodoItemStatus.NEEDS_ACTION)
    await entity.async_create_todo_item(item)
    await entity.async_update()
    uid = entity._attr_todo_items[0].uid

    await entity._async_set_task_recurrence(
        item=uid, rrule="FREQ=WEEKLY;BYDAY=MO"
    )
    await entity.async_update()
    task = next(t for t in entity._attr_todo_items if t.uid == uid)
    assert task.description is None
    assert "[repeat:FREQ=WEEKLY;BYDAY=MO]" in entity._calendar.todos[0].description


@pytest.mark.asyncio
async def test_set_task_details_unknown_uid_logs_warning(
    tmp_path: Path, mock_hass, caplog
) -> None:
    """set_task_details logs a warning when the UID does not exist."""
    import logging

    entity = _make_entity(tmp_path, mock_hass)
    call = ServiceCall({ATTR_ITEM: "nonexistent-uid", ATTR_QUANTITY: "1"})
    with caplog.at_level(logging.WARNING):
        await entity._async_set_task_details(call)
    assert "nonexistent-uid" in caplog.text


# ---------------------------------------------------------------------------
# Shopping List entity feature tests
# ---------------------------------------------------------------------------


def test_shopping_list_entity_has_no_due_date_features(tmp_path: Path, mock_hass) -> None:
    """ShoppingListTodoListEntity must not advertise due-date features."""
    from custom_components.better_todo.store import BetterTodoListStore
    from homeassistant.components.todo import TodoListEntityFeature

    path = tmp_path / "shopping.ics"
    store = BetterTodoListStore(mock_hass, path)
    calendar = IcsCalendarStream.calendar_from_ics(_EMPTY_ICS)
    entity = ShoppingListTodoListEntity(
        store=store,
        calendar=calendar,
        name="Shopping List",
        unique_id="shopping-uid-001",
    )

    features = entity._attr_supported_features
    assert not (features & TodoListEntityFeature.SET_DUE_DATE_ON_ITEM), (
        "Shopping List must not support SET_DUE_DATE_ON_ITEM"
    )
    assert not (features & TodoListEntityFeature.SET_DUE_DATETIME_ON_ITEM), (
        "Shopping List must not support SET_DUE_DATETIME_ON_ITEM"
    )
    assert features & TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM, (
        "Shopping List must still support SET_DESCRIPTION_ON_ITEM"
    )


def test_shopping_list_entity_uses_translation_key_for_name(tmp_path: Path, mock_hass) -> None:
    """ShoppingListTodoListEntity must rely on translation key for friendly name."""
    from custom_components.better_todo.store import BetterTodoListStore

    path = tmp_path / "shopping.ics"
    store = BetterTodoListStore(mock_hass, path)
    calendar = IcsCalendarStream.calendar_from_ics(_EMPTY_ICS)
    entity = ShoppingListTodoListEntity(
        store=store,
        calendar=calendar,
        name="Shopping List",
        unique_id="shopping-uid-translation",
    )

    assert entity._attr_translation_key == "shopping_list"
    assert entity._attr_name is None
    assert entity._attr_has_entity_name is True


@pytest.mark.asyncio
async def test_setup_entry_shopping_list_uses_shopping_entity(tmp_path, mock_hass) -> None:
    """The default Shopping List entity must be a ShoppingListTodoListEntity."""
    mock_hass.data = {}
    added_entities: list[list[BetterTodoListEntity]] = []

    def _add_entities(entities, update_before_add=False) -> None:  # noqa: ANN001, ARG001
        added_entities.append(list(entities))

    entry = SimpleNamespace(
        unique_id=None,
        runtime_data=_make_entity(tmp_path, mock_hass)._store,
        title="My Tasks",
        entry_id="entry-shopping-test",
        domain="better_todo",
        data={CONF_STORAGE_KEY: "my_tasks"},
        options={},
    )
    await async_setup_entry(mock_hass, entry, _add_entities)

    all_entities = added_entities[0]
    shopping = next(
        (e for e in all_entities if isinstance(e, ShoppingListTodoListEntity)), None
    )
    assert shopping is not None, "Default Shopping List entity must be created"
    assert isinstance(shopping, ShoppingListTodoListEntity), (
        "Default Shopping List must be a ShoppingListTodoListEntity"
    )
