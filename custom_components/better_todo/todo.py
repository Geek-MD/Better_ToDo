"""Better To-do platform – TodoListEntity with recurring-task (RRULE) support.

Key design decisions
--------------------
* Storage format: iCalendar (.ics) via the ``ical`` library (same as local_todo).
* Recurrence: An RRULE is stored directly on the VTODO component. Completing
  a recurring task records the finished occurrence and advances the active
  task's due date when another occurrence is scheduled.
* Custom service ``better_todo.set_task_recurrence`` lets automations set or
  clear the RRULE string on any task by its UID.
* Extra state attributes expose per-task recurrence info so custom Lovelace
  cards can display/edit it.
"""
from __future__ import annotations

import asyncio
import copy
import dataclasses
import datetime
import hashlib
import logging
import re
import unicodedata
from calendar import monthrange
from contextlib import nullcontext
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any

import voluptuous as vol
from ical.calendar import Calendar
from ical.calendar_stream import IcsCalendarStream
from ical.exceptions import CalendarError
from ical.store import TodoStore
from ical.todo import Todo

# TodoStatus location changed in ical 13.x (Python ≥3.13)
try:
    from ical.todo_types import TodoStatus  # ical ≥13
except ModuleNotFoundError:
    from ical.todo import TodoStatus  # ical ≤12  # type: ignore[no-redef]

from ical.types.priority import Priority
from ical.types.recur import Recur

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.entity_platform import (
    AddEntitiesCallback,
    async_get_current_platform,
)
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_CATEGORY,
    ATTR_ITEM,
    ATTR_NOTES,
    ATTR_PRIORITY,
    ATTR_QUANTITY,
    ATTR_RRULE,
    ATTR_UNIT,
    CONF_COMPLETED_CLEANUP_ENABLED,
    CONF_COMPLETED_RETENTION_MONTHS,
    CONF_COMPLETED_RETENTION_WEEKS,
    CONF_SHOPPING_CATEGORY_LABELS,
    CONF_SHOPPING_CATEGORY_OVERRIDES,
    CONF_SHOPPING_CUSTOM_CATEGORIES,
    CONF_SHOPPING_SYNC_TARGETS,
    CONF_TASK_SYNC_TARGETS,
    DATA_DEFAULT_LIST_ADDED,
    DEFAULT_COMPLETED_RETENTION_MONTHS,
    DEFAULT_SHOPPING_LIST_KEY,
    DEFAULT_SHOPPING_LIST_NAME,
    DESC_CATEGORY_PREFIX,
    DESC_TAG_CATEGORY_MODE,
    DESC_QUANTITY_PREFIX,
    DESC_TAG_CATEGORY,
    DESC_TAG_QUANTITY,
    DESC_TAG_REPEAT,
    DESC_TAG_UNIT,
    SERVICE_SET_TASK_DETAILS,
    SERVICE_SET_TASK_PRIORITY,
    SERVICE_SET_TASK_RECURRENCE,
    SHOPPING_CATEGORIES,
    SHOPPING_HISTORY_STORAGE_PATH,
    STORAGE_PATH,
)
from .external_lists import ALEXA_DIRECT
from .list_sync import ListSync
from .shopping_suggestions import Purchase, PurchaseHistory
from .shopping_amounts import parse_spoken_amount
from .shopping_sync import ShoppingSync
from .store import BetterTodoListStore

_LOGGER = logging.getLogger(__name__)
_ASSIGNEE_CATEGORY_PREFIX = "better-todo-assignee:"
_RECURRENCE_ORIGIN_PREFIX = "better-todo-recurrence-origin:"
_SHOPPING_REVIEW_PREFIX = "better-todo-shopping-review:"

_QUICK_TAG_RE = re.compile(
    r'(?<!\S)(?:(?P<note>//)|(?P<tag>\*\*|[*!#+@])'
    r'(?:"(?P<quoted>(?:\\.|[^"\\])+)"(?=\s|$)|(?P<value>[^"\s]\S*)))'
)
_QUICK_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")
_SHOPPING_TITLE_QUANTITY_RE = re.compile(r"(.+) \((\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?)\)")
_MAX_PRIORITY = 5
_QUICK_INTERVAL_RE = re.compile(r"(?P<count>\d+)(?P<unit>[a-z]+)")
_WEEKDAYS = {
    "lunes": (0, "MO"),
    "monday": (0, "MO"),
    "martes": (1, "TU"),
    "tuesday": (1, "TU"),
    "miercoles": (2, "WE"),
    "wednesday": (2, "WE"),
    "jueves": (3, "TH"),
    "thursday": (3, "TH"),
    "viernes": (4, "FR"),
    "friday": (4, "FR"),
    "sabado": (5, "SA"),
    "saturday": (5, "SA"),
    "domingo": (6, "SU"),
    "sunday": (6, "SU"),
}
_INTERVAL_UNITS = {
    "dia": "DAILY",
    "dias": "DAILY",
    "day": "DAILY",
    "days": "DAILY",
    "semana": "WEEKLY",
    "semanas": "WEEKLY",
    "week": "WEEKLY",
    "weeks": "WEEKLY",
    "mes": "MONTHLY",
    "meses": "MONTHLY",
    "month": "MONTHLY",
    "months": "MONTHLY",
    "ano": "YEARLY",
    "anos": "YEARLY",
    "year": "YEARLY",
    "years": "YEARLY",
}


@dataclasses.dataclass(frozen=True)
class _QuickTags:
    """Metadata extracted from a newly entered task or product name."""

    summary: str
    quantity: str | None = None
    unit: str | None = None
    category: str | None = None
    priority: int | None = None
    assignee: str | None = None
    location: str | None = None
    note: str | None = None
    due: datetime.date | datetime.datetime | None = None
    rrule: str | None = None


# Built-in category names accepted by quick tags in every panel language.
_QUICK_CATEGORY_LABELS: dict[str, tuple[str, ...]] = {
    "produce": ("Fruit and vegetables", "Frutas y verduras", "Obst und Gemüse", "Fruits et légumes", "Frutas e legumes",),
    "bakery": ("Bakery", "Panadería", "Bäckerei", "Boulangerie", "Padaria",),
    "meat_seafood": ("Meat", "Carnes", "Fleisch", "Viandes", "Carnes",),
    "seafood": ("Seafood", "Pescados y mariscos", "Fisch und Meeresfrüchte", "Poissons et fruits de mer", "Peixes e frutos do mar",),
    "deli": ("Deli and prepared foods", "Fiambres y comidas preparadas", "Feinkost und Fertiggerichte", "Charcuterie et plats préparés", "Frios e pratos prontos",),
    "plant_based": ("Plant-based", "Productos vegetales", "Pflanzliche Produkte", "Produits végétaux", "Produtos vegetais",),
    "grains_legumes": ("Grains and legumes", "Cereales y legumbres", "Getreide und Hülsenfrüchte", "Céréales et légumineuses", "Grãos e leguminosas",),
    "canned_jarred": ("Canned and jarred foods", "Conservas", "Konserven", "Conserves", "Conservas",),
    "condiments_spices": ("Condiments and spices", "Condimentos y especias", "Würzmittel und Gewürze", "Condiments et épices", "Condimentos e especiarias",),
    "baking": ("Baking supplies", "Repostería", "Backzutaten", "Ingrédients de pâtisserie", "Ingredientes para confeitaria",),
    "breakfast": ("Breakfast foods", "Desayuno", "Frühstück", "Petit-déjeuner", "Café da manhã",),
    "snacks_sweets": ("Snacks and sweets", "Snacks y dulces", "Snacks und Süßigkeiten", "En-cas et confiseries", "Lanches e doces",),
    "coffee_tea": ("Coffee and tea", "Café e infusiones", "Kaffee und Tee", "Café et thé", "Café e chá",),
    "health": ("Health and supplements", "Salud y suplementos", "Gesundheit und Nahrungsergänzung", "Santé et compléments", "Saúde e suplementos",),
    "baby": ("Baby", "Bebés", "Baby", "Bébé", "Bebês",),
    "dairy_eggs": ("Dairy and eggs", "Lácteos y huevos", "Milchprodukte und Eier", "Produits laitiers et œufs", "Laticínios e ovos",),
    "pantry": ("Pantry", "Despensa", "Vorrat", "Épicerie", "Despensa",),
    "frozen": ("Frozen foods", "Congelados", "Tiefkühlkost", "Surgelés", "Congelados",),
    "beverages": ("Beverages", "Bebidas", "Getränke", "Boissons", "Bebidas",),
    "household": ("Household", "Hogar y limpieza", "Haushalt", "Maison", "Casa e limpeza",),
    "personal_care": ("Personal care", "Cuidado personal", "Körperpflege", "Hygiène", "Cuidados pessoais",),
    "pets": ("Pets", "Mascotas", "Haustiere", "Animaux", "Animais",),
    "other": ("Other", "Otros", "Sonstiges", "Autres", "Outros",),
}

def _quick_value(value: str) -> str:
    """Normalize a human quick-tag value for accent-insensitive matching."""
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _uppercase_first_letter(value: str) -> str:
    """Uppercase the first letter without changing the rest of the text."""
    for index, char in enumerate(value):
        if char.isalpha():
            return f"{value[:index]}{char.upper()}{value[index + 1:]}"
    return value


_QUICK_SHOPPING_UNITS = {
    "u": "u",
    "g": "g",
    "kg": "kg",
    "ml": "mL",
    "l": "L",
    "oz": "oz",
    "lb": "lb",
    "lbs": "lb",
    "fl oz": "fl oz",
    "floz": "fl oz",
    "pt": "pt",
    "qt": "qt",
    "gal": "gal",
    "st": "st",
    "in": "in",
    "ft": "ft",
    "yd": "yd",
    **{f"{system} {unit}": f"{label} {unit}"
       for system, label in (("us", "US"), ("imp", "imp")) for unit in ("fl oz", "pt", "qt", "gal")},
    "cm": "cm",
    "m": "m",
}
_QUICK_SHOPPING_AMOUNT_RE = re.compile(
    r"(?P<name>.+?)\s+(?P<quantity>\d+\s+\d+/\d+|\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?)\s*"
    rf"(?P<unit>{'|'.join(_QUICK_SHOPPING_UNITS)})$",
    re.IGNORECASE,
)
_NATURAL_DUE_RE = re.compile(
    r"(?P<summary>.+?)\s+"
    r"(?:(?:(?:el|on)\s+)?(?P<day>hoy|mañana|today|tomorrow|"
    r"lunes|monday|martes|tuesday|miércoles|miercoles|wednesday|"
    r"jueves|thursday|viernes|friday|sábado|sabado|saturday|"
    r"domingo|sunday)(?:\s+(?:a\s+las?|at)\s+(?P<day_time>"
    r"(?:[01]?\d|2[0-3]):[0-5]\d))?|"
    r"(?P<tonight>esta\s+noche|tonight)|"
    r"(?:a\s+las?|at)\s+(?P<time>(?:[01]?\d|2[0-3]):[0-5]\d)|"
    r"(?:el\s+|on\s+)?(?P<date>\d{1,2}/\d{1,2}/(?:\d{2}|\d{4}))|"
    r"(?:en\s+|in\s+)(?P<count>\d+)\s*(?P<interval>"
    r"días?|dias?|days?|semanas?|weeks?))$",
    re.IGNORECASE,
)
_NATURAL_WEEKDAY_PATTERN = (
    r"lunes|monday|mondays|martes|tuesday|tuesdays|"
    r"miércoles|miercoles|wednesday|wednesdays|jueves|thursday|thursdays|"
    r"viernes|friday|fridays|sábados?|sabados?|saturdays?|domingos?|sundays?"
)
_NATURAL_WEEKDAY_SEPARATOR = r"(?:\s*,\s*|\s+(?:y|e|and)\s+|\s+)"
_NATURAL_WEEKDAY_LIST = (
    rf"(?:{_NATURAL_WEEKDAY_PATTERN})"
    rf"(?:{_NATURAL_WEEKDAY_SEPARATOR}(?:{_NATURAL_WEEKDAY_PATTERN}))*"
)
_NATURAL_WEEKLY_RE = re.compile(
    rf"(?P<summary>.+?)\s+(?:todos\s+los|cada|every)\s+"
    rf"(?P<days>{_NATURAL_WEEKDAY_LIST})"
    r"(?:\s+(?:a\s+las?|at)\s+(?P<time>(?:[01]?\d|2[0-3]):[0-5]\d))?$",
    re.IGNORECASE,
)
_NATURAL_MULTI_WEEKDAY_RE = re.compile(
    rf"(?P<summary>.+?)\s+(?P<days>(?:{_NATURAL_WEEKDAY_PATTERN})"
    rf"{_NATURAL_WEEKDAY_SEPARATOR}(?:{_NATURAL_WEEKDAY_PATTERN})"
    rf"(?:{_NATURAL_WEEKDAY_SEPARATOR}(?:{_NATURAL_WEEKDAY_PATTERN}))*)"
    r"(?:\s+(?:a\s+las?|at)\s+(?P<time>(?:[01]?\d|2[0-3]):[0-5]\d))?$",
    re.IGNORECASE,
)
_NATURAL_ORDINAL_RE = re.compile(
    rf"(?P<summary>.+?)\s+(?:(?:el|the)\s+)?"
    r"(?P<ordinal>primer|primero|segundo|tercer|tercero|cuarto|último|ultimo|"
    r"first|second|third|fourth|last)\s+"
    rf"(?P<day>{_NATURAL_WEEKDAY_PATTERN})\s+(?:de\s+cada|of\s+every)\s+"
    r"(?P<period>semana|mes|week|month)"
    r"(?:\s+(?:a\s+las?|at)\s+(?P<time>(?:[01]?\d|2[0-3]):[0-5]\d))?$",
    re.IGNORECASE,
)


def _natural_weekday_code(value: str) -> str | None:
    """Return an iCalendar weekday code for a natural weekday token."""
    normalized = _quick_value(value)
    aliases = {
        "mondays": "monday", "tuesdays": "tuesday", "wednesdays": "wednesday",
        "thursdays": "thursday", "fridays": "friday", "saturdays": "saturday",
        "sundays": "sunday", "sabados": "sabado", "domingos": "domingo",
    }
    normalized = aliases.get(normalized, normalized)
    weekday = _WEEKDAYS.get(normalized)
    return weekday[1] if weekday else None


def _natural_recurrence_due(
    now: datetime.datetime,
    weekday_codes: list[str],
    time_value: str | None,
    ordinal: int | None = None,
) -> datetime.date | datetime.datetime:
    """Find the first future occurrence for a natural recurrence."""
    target_time = None
    if time_value:
        hour, minute = (int(part) for part in time_value.split(":"))
        target_time = datetime.time(hour, minute)
    codes_by_weekday = {code: weekday for weekday, code in _WEEKDAYS.values()}
    target_weekdays = {codes_by_weekday[code] for code in weekday_codes}
    for offset in range(367):
        candidate = now.date() + datetime.timedelta(days=offset)
        if candidate.weekday() not in target_weekdays:
            continue
        if ordinal is not None:
            if ordinal > 0 and (candidate.day - 1) // 7 + 1 != ordinal:
                continue
            if ordinal < 0 and (candidate + datetime.timedelta(days=7)).month == candidate.month:
                continue
        if target_time is None:
            if offset:
                return candidate
            continue
        result = datetime.datetime.combine(candidate, target_time, tzinfo=now.tzinfo)
        if result > now:
            return result
    raise ValueError("Could not resolve the next natural recurrence")


def _extract_natural_recurrence(
    value: str, now: datetime.datetime
) -> tuple[str, str, datetime.date | datetime.datetime] | None:
    """Extract common weekly or ordinal recurrence phrases from a task name."""
    if ordinal_match := _NATURAL_ORDINAL_RE.fullmatch(value):
        code = _natural_weekday_code(ordinal_match.group("day"))
        if code is None:
            return None
        period = _quick_value(ordinal_match.group("period"))
        if period in {"semana", "week"}:
            rrule = f"FREQ=WEEKLY;BYDAY={code}"
            ordinal = None
        else:
            ordinal_values = {
                "primer": 1, "primero": 1, "segundo": 2,
                "tercer": 3, "tercero": 3, "cuarto": 4, "ultimo": -1,
                "first": 1, "second": 2, "third": 3, "fourth": 4, "last": -1,
            }
            ordinal = ordinal_values[_quick_value(ordinal_match.group("ordinal"))]
            rrule = f"FREQ=MONTHLY;BYDAY={ordinal}{code}"
        due = _natural_recurrence_due(
            now, [code], ordinal_match.group("time"), ordinal
        )
        return ordinal_match.group("summary").rstrip(), rrule, due

    match = (
        _NATURAL_WEEKLY_RE.fullmatch(value)
        or _NATURAL_MULTI_WEEKDAY_RE.fullmatch(value)
    )
    if not match:
        return None
    codes = [
        code for token in re.findall(_NATURAL_WEEKDAY_PATTERN, match.group("days"), re.IGNORECASE)
        if (code := _natural_weekday_code(token)) is not None
    ]
    codes = list(dict.fromkeys(codes))
    if not codes:
        return None
    rrule = f"FREQ=WEEKLY;BYDAY={','.join(codes)}"
    due = _natural_recurrence_due(now, codes, match.group("time"))
    return match.group("summary").rstrip(), rrule, due


def _extract_natural_due(
    value: str, now: datetime.datetime
) -> tuple[str, datetime.date | datetime.datetime] | None:
    """Extract an untagged deadline phrase at the end of a task name."""
    match = _NATURAL_DUE_RE.fullmatch(value)
    if not match:
        return None
    summary = match.group("summary").rstrip()
    if day := match.group("day"):
        normalized_day = _quick_value(day)
        if normalized_day in {"hoy", "today"}:
            due: datetime.date | datetime.datetime = now.date()
        else:
            due = _quick_due(day, now)  # type: ignore[assignment]
        if due is None:
            return None
        if time_value := match.group("day_time"):
            hour, minute = (int(part) for part in time_value.split(":"))
            due_date = due.date() if isinstance(due, datetime.datetime) else due
            due = datetime.datetime.combine(
                due_date, datetime.time(hour, minute), tzinfo=now.tzinfo
            )
    elif match.group("tonight"):
        due = now.replace(hour=20, minute=0, second=0, microsecond=0)
    elif time_value := match.group("time"):
        parsed_time = _quick_due(time_value, now)
        if parsed_time is None:
            return None
        due = parsed_time
    elif date_value := match.group("date"):
        parsed_date = _quick_due(date_value, now)
        if parsed_date is None:
            return None
        due = parsed_date
    else:
        count = int(match.group("count"))
        interval = _quick_value(match.group("interval"))
        days = count * (7 if interval.startswith(("semana", "week")) else 1)
        due = now.date() + datetime.timedelta(days=days)
    return summary, due


def _quick_due(value: str, now: datetime.datetime) -> datetime.date | datetime.datetime | None:
    """Resolve a supported human deadline in the configured local timezone."""
    normalized = _quick_value(value)
    today = now.date()
    if normalized in {"manana", "tomorrow"}:
        return today + datetime.timedelta(days=1)
    if normalized in {"noche", "tonight"}:
        return now.replace(hour=20, minute=0, second=0, microsecond=0)
    if match := re.fullmatch(r"(?P<hour>[01]?\d|2[0-3]):(?P<minute>[0-5]\d)", normalized):
        due = now.replace(
            hour=int(match.group("hour")), minute=int(match.group("minute")),
            second=0, microsecond=0,
        )
        return due if due > now else due + datetime.timedelta(days=1)
    if normalized in _WEEKDAYS:
        weekday, _ = _WEEKDAYS[normalized]
        days = (weekday - today.weekday()) % 7 or 7
        return today + datetime.timedelta(days=days)
    if match := re.fullmatch(r"(?P<count>\d+)(?:dias?|days?)", normalized):
        return today + datetime.timedelta(days=int(match.group("count")))
    if match := re.fullmatch(
        r"(?P<day>\d{1,2})/(?P<month>\d{1,2})/(?P<year>\d{2}|\d{4})",
        normalized,
    ):
        year = int(match.group("year"))
        if year < 100:
            year += 2000
        try:
            return datetime.date(year, int(match.group("month")), int(match.group("day")))
        except ValueError:
            return None
    return None


def _quick_recurrence(
    value: str, now: datetime.datetime
) -> tuple[str, datetime.date | datetime.datetime] | None:
    """Resolve a supported recurrence tag and its first due date."""
    normalized = _quick_value(value)
    today = now.date()
    if match := re.fullmatch(r"(?P<hour>[01]?\d|2[0-3]):(?P<minute>[0-5]\d)", normalized):
        due = now.replace(
            hour=int(match.group("hour")), minute=int(match.group("minute")),
            second=0, microsecond=0,
        )
        if due <= now:
            due += datetime.timedelta(days=1)
        return "FREQ=DAILY;INTERVAL=1", due
    if normalized in _WEEKDAYS:
        weekday, code = _WEEKDAYS[normalized]
        days = (weekday - today.weekday()) % 7 or 7
        return f"FREQ=WEEKLY;BYDAY={code}", today + datetime.timedelta(days=days)
    match = _QUICK_INTERVAL_RE.fullmatch(normalized)
    if not match or match.group("unit") not in _INTERVAL_UNITS:
        return None
    count = int(match.group("count"))
    if count < 1:
        return None
    frequency = _INTERVAL_UNITS[match.group("unit")]
    if frequency == "DAILY":
        first_due = today + datetime.timedelta(days=count)
    elif frequency == "WEEKLY":
        first_due = today + datetime.timedelta(weeks=count)
    else:
        months = count * (12 if frequency == "YEARLY" else 1)
        year, month_index = divmod(today.year * 12 + today.month - 1 + months, 12)
        month = month_index + 1
        first_due = today.replace(
            year=year,
            month=month,
            day=min(today.day, monthrange(year, month)[1]),
        )
    return f"FREQ={frequency};INTERVAL={count}", first_due


def _parse_quick_tags(summary: str, *, shopping: bool, now: datetime.datetime) -> _QuickTags:
    """Extract valid quick tags and leave unsupported text untouched."""
    values: dict[str, Any] = {}
    spans: list[tuple[int, int]] = []
    due_date: datetime.date | None = None
    due_time: datetime.time | None = None
    time_fallback_date: datetime.date | None = None
    for match in _QUICK_TAG_RE.finditer(summary):
        if match.group("note"):
            note = summary[match.end():].strip()
            if note:
                values["note"] = note
                spans.append((match.start(), len(summary)))
            break
        tag = match.group("tag")
        quoted = match.group("quoted")
        if quoted is not None:
            quoted = re.sub(r'\\(["\\])', r'\1', quoted)
        value = quoted if quoted is not None else match.group("value")
        if shopping and tag == "#" and _QUICK_NUMBER_RE.fullmatch(value):
            values["quantity"] = value.replace(",", ".")
        elif shopping and tag == "@" and value.strip():
            values["category"] = value.strip() if quoted is not None else value.replace("_", " ")
        elif (
            not shopping and tag == "!" and re.fullmatch(r"[1-9]", value)
            and int(value) <= _MAX_PRIORITY
        ):
            values.setdefault("priority", int(value))
        elif not shopping and tag in {"+", "@"} and value.strip():
            key = "assignee" if tag == "+" else "location"
            values[key] = value.strip() if quoted is not None else value.replace("_", " ")
        elif not shopping and tag == "*" and (due := _quick_due(value, now)) is not None:
            if isinstance(due, datetime.datetime):
                due_time = due.timetz()
                if ":" in value:
                    time_fallback_date = due.date()
                else:
                    due_date = due.date()
            else:
                due_date = due
        elif not shopping and tag == "**" and (recurrence := _quick_recurrence(value, now)):
            values["rrule"], recurrence_due = recurrence
            due_date = (
                recurrence_due.date()
                if isinstance(recurrence_due, datetime.datetime)
                else recurrence_due
            )
            if isinstance(recurrence_due, datetime.datetime):
                due_time = recurrence_due.timetz()
        else:
            continue
        spans.append(match.span())
    if due_time is not None:
        target_date = due_date or time_fallback_date or now.date()
        values["due"] = datetime.datetime.combine(target_date, due_time)
    elif due_date is not None:
        values["due"] = due_date
    cleaned = summary
    for start, end in reversed(spans):
        cleaned = cleaned[:start] + cleaned[end:]
    cleaned = " ".join(cleaned.split())
    if shopping and (amount := _QUICK_SHOPPING_AMOUNT_RE.fullmatch(cleaned)):
        cleaned = amount.group("name").rstrip()
        quantity_text = amount.group("quantity").replace(",", ".")
        if mixed := re.fullmatch(r"(\d+)\s+(\d+/\d+)", quantity_text):
            try:
                quantity_fraction = Fraction(mixed[1]) + Fraction(mixed[2])
                quantity_text = format(Decimal(quantity_fraction.numerator) / Decimal(quantity_fraction.denominator), "f")
                if "." in quantity_text:
                    quantity_text = quantity_text.rstrip("0").rstrip(".")
            except ZeroDivisionError:
                pass
        values.setdefault("quantity", quantity_text)
        values["unit"] = _QUICK_SHOPPING_UNITS[amount.group("unit").casefold()]
    elif not shopping and "due" not in values:
        if natural_recurrence := _extract_natural_recurrence(cleaned, now):
            cleaned, values["rrule"], values["due"] = natural_recurrence
        elif natural_due := _extract_natural_due(cleaned, now):
            cleaned, values["due"] = natural_due
    values["summary"] = _uppercase_first_letter(cleaned)
    return _QuickTags(**values)

def _append_quick_note(description: str | None, note: str | None) -> str | None:
    """Append quick-tag prose after any existing notes or structured metadata."""
    if not note:
        return description
    return f"{description.rstrip()}\n\n{note}" if description else f"\n{note}"


# Ordered from the most specific groups to the broadest. Product names are
# normalized before matching, so accented and mixed-case names work too.
_SHOPPING_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "frozen": (
        "congelado", "congelada", "congelados", "congeladas", "helado", "hielo",
        "frozen", "ice cream", "surgeles", "glace", "tiefkuhl", "eis", "sorvete",
    ),
    "canned_jarred": (
        "en conserva", "en lata", "enlatado", "enlatados", "conserva", "conservas",
        "mermelada", "aceitunas", "canned", "jarred", "jam", "olives", "konserve", "geleia",
    ),
    "baby": (
        "panal", "panales", "papilla", "formula infantil", "toallitas de bebe",
        "diaper", "diapers", "baby wipes", "baby food", "infant formula",
        "windeln", "lingettes bebe", "fraldas",
    ),
    "plant_based": (
        "tofu", "tempeh", "seitan", "leche vegetal", "leche de soya", "leche de soja",
        "leche de almendras", "leche de avena", "bebida vegetal", "oat milk",
        "soy milk", "almond milk", "plant based", "lait vegetal", "hafermilch",
        "leite vegetal",
    ),
    "deli": (
        "jamon", "salame", "salami", "mortadela", "embutido", "fiambre", "sandwich",
        "comida preparada", "deli", "cold cuts", "ham", "charcuterie", "aufschnitt", "presunto",
    ),
    "seafood": (
        "pescado", "salmon", "atun", "marisco", "mariscos", "camaron", "camarones",
        "merluza", "reineta", "fish", "seafood", "shrimp", "tuna", "poisson",
        "crevettes", "fisch", "peixe",
    ),
    "health": (
        "vitamina", "vitaminas", "suplemento", "protector solar", "curitas",
        "termometro", "vitamins", "supplements", "bandages", "sunscreen",
        "sonnencreme", "pansements",
    ),
    "snacks_sweets": (
        "snack", "snacks", "galleta", "galletas", "papas fritas", "chocolate",
        "chocolates", "caramelo", "gomitas", "mani", "cookies", "chips", "candy",
        "popcorn", "biscuits", "schokolade", "biscoito",
    ),
    "coffee_tea": (
        "cafe", "te", "infusion", "mate", "coffee", "tea", "kaffee", "cha",
    ),
    "breakfast": (
        "cereal", "cereales", "granola", "avena", "muesli", "oatmeal", "oats", "haferflocken",
    ),
    "condiments_spices": (
        "ketchup", "mayonesa", "mostaza", "pimienta", "oregano", "comino", "vinagre",
        "sal", "especia", "especias", "mustard", "mayonnaise", "pepper", "vinegar",
        "seasoning", "spices", "senf", "moutarde",
    ),
    "baking": (
        "harina", "azucar", "levadura", "polvo de hornear", "bicarbonato",
        "flour", "sugar", "yeast", "baking powder", "farine", "mehl", "farinha",
    ),
    "beverages": (
        "agua", "jugo", "zumo", "bebida", "refresco", "gaseosa", "cerveza", "vino",
        "water", "juice", "soda", "beer", "wine", "boisson", "biere", "eau",
        "getrank", "wasser", "bier", "suco", "refrigerante",
    ),
    "produce": (
        "fruta", "frutas", "verdura", "verduras", "manzana", "manzanas", "platano", "banana",
        "naranja", "limon", "tomate", "lechuga", "cebolla", "papa", "patata",
        "zanahoria", "palta", "aguacate", "fruit", "vegetable", "apple", "orange",
        "lemon", "lettuce", "onion", "potato", "carrot", "avocado",
        "obst", "gemuse",
    ),
    "bakery": (
        "pan", "hallulla", "marraqueta", "tortilla", "croissant", "pastel", "torta",
        "bread", "bakery", "cake", "boulangerie", "baguette", "brot", "backerei",
        "padaria", "bolo",
    ),
    "meat_seafood": (
        "carne", "pollo", "pavo", "cerdo", "vacuno", "hamburguesa",
        "meat", "chicken", "turkey", "pork", "beef", "viande", "fleisch", "frango",
    ),
    "dairy_eggs": (
        "leche", "queso", "yogur", "yogurt", "mantequilla", "huevo", "huevos",
        "crema", "milk", "cheese", "butter", "egg", "eggs", "lait", "fromage",
        "oeuf", "milch", "kase", "ei", "eier", "queijo", "ovo", "ovos",
    ),
    "household": (
        "detergente", "lavaloza", "limpiador", "cloro", "esponja", "servilleta",
        "papel higienico", "bolsa basura", "basura", "cleaner", "detergent", "sponge",
        "toilet paper", "trash bag", "essuie", "lessive", "reiniger", "waschmittel",
        "papel higienico", "saco de lixo",
    ),
    "personal_care": (
        "shampoo", "champu", "jabon", "desodorante", "dentifrico", "pasta dental",
        "cepillo dental", "afeitadora", "soap", "deodorant", "toothpaste", "toothbrush",
        "savon", "zahnpasta", "seife", "sabonete",
    ),
    "pets": (
        "mascota", "perro", "gato", "alimento perro", "alimento gato", "arena gato",
        "pet", "dog food", "cat food", "cat litter", "chien", "chat", "tierfutter",
        "hundefutter", "katzenfutter", "racao",
    ),
    "grains_legumes": (
        "arroz", "pasta", "fideo", "fideos", "quinoa", "lenteja", "lentejas",
        "poroto", "porotos", "garbanzo", "garbanzos", "rice", "beans", "lentils",
        "chickpeas", "legume", "riz", "reis", "feijao",
    ),
    "pantry": (
        "aceite", "salsa", "miel", "oil", "sauce", "honey", "huile", "sucre", "zucker", "acucar",
    ),
}

_SHOPPING_UNIT_KEYWORDS = {
    "L": (
        "leche", "milk", "lait", "milch", "leite", "agua", "water", "wasser",
        "jugo", "zumo", "juice", "suco", "aceite", "oil", "huile", "vinagre",
        "vinegar", "vino", "wine", "cerveza", "beer", "caldo",
    ),
    "kg": (
        "arroz", "rice", "harina", "flour", "azucar", "sugar", "papas", "patatas",
        "potatoes", "carne", "meat", "beef", "pollo", "chicken", "pescado", "fish",
        "salmon", "camarones", "shrimp",
    ),
    "g": (
        "queso", "cheese", "fromage", "queijo", "mantequilla", "butter", "jamon", "ham",
        "salame", "salami",
    ),
}


def _normalize_product_name(value: str) -> str:
    """Return a case- and accent-insensitive product name for matching."""
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return " ".join(
        re.sub(r"[^a-z0-9]+", " ", "".join(
            char for char in decomposed if not unicodedata.combining(char)
        )).split()
    )


def _shopping_match(
    product_name: str, rules: dict[str, tuple[str, ...]], fallback: str
) -> str:
    """Return the first matching group using whole words or phrases."""
    normalized = f" {_normalize_product_name(product_name)} "
    for group, keywords in rules.items():
        if any(f" {keyword} " in normalized for keyword in keywords):
            return group
    return fallback


def _shopping_category_for_product(product_name: str) -> str:
    """Choose one predefined Shopping List category for a product name."""
    return _shopping_match(product_name, _SHOPPING_CATEGORY_KEYWORDS, "other")


def _shopping_unit_for_product(product_name: str) -> str:
    """Suggest a purchase unit for a new product."""
    category = _shopping_category_for_product(product_name)
    if category in {"canned_jarred", "baby", "pets", "personal_care", "household"}:
        return "u"
    return _shopping_match(product_name, _SHOPPING_UNIT_KEYWORDS, "u")


def _completion_expired(
    completed: datetime.datetime, now: datetime.datetime, zone: datetime.tzinfo, months: int,
    *, weeks: int | None = None,
) -> bool:
    """Check retention in local calendar months or seven-day weeks."""
    if completed.tzinfo is None:
        completed = completed.replace(tzinfo=datetime.UTC)
    local = completed.astimezone(zone)
    if weeks is not None:
        return (now.astimezone(zone) - local).total_seconds() > weeks * 7 * 24 * 60 * 60
    year, month_index = divmod(local.year * 12 + local.month - 1 + months, 12)
    if year > datetime.MAXYEAR:
        return False
    month = month_index + 1
    day = min(local.day, monthrange(year, month)[1])
    return local.replace(year=year, month=month, day=day).astimezone(datetime.UTC) < now


def _get_assignee(todo: Todo) -> str | None:
    """Read the assignment from the task's reserved iCalendar category."""
    return next(
        (
            category.removeprefix(_ASSIGNEE_CATEGORY_PREFIX)
            for category in todo.categories
            if category.startswith(_ASSIGNEE_CATEGORY_PREFIX)
        ),
        None,
    )


def _set_assignee(todo: Todo, user_id: str | None) -> None:
    """Set or clear the assignment while retaining other category values."""
    categories = [
        category for category in todo.categories
        if not category.startswith(_ASSIGNEE_CATEGORY_PREFIX)
    ]
    if user_id:
        categories.append(f"{_ASSIGNEE_CATEGORY_PREFIX}{user_id}")
    todo.categories = categories

# HA status  ←→  iCal status mappings
_ICS_STATUS_TO_HA: dict[TodoStatus, TodoItemStatus] = {
    TodoStatus.IN_PROCESS: TodoItemStatus.NEEDS_ACTION,
    TodoStatus.NEEDS_ACTION: TodoItemStatus.NEEDS_ACTION,
    TodoStatus.COMPLETED: TodoItemStatus.COMPLETED,
    TodoStatus.CANCELLED: TodoItemStatus.COMPLETED,
}
_HA_STATUS_TO_ICS: dict[TodoItemStatus, TodoStatus] = {
    TodoItemStatus.NEEDS_ACTION: TodoStatus.NEEDS_ACTION,
    TodoItemStatus.COMPLETED: TodoStatus.COMPLETED,
}


# ---------------------------------------------------------------------------
# Helper: convert HA TodoItem → ical Todo
# ---------------------------------------------------------------------------

def _ha_item_to_ical(item: TodoItem) -> Todo:
    """Convert a HA ``TodoItem`` to an ``ical.Todo``."""
    todo = Todo()
    if item.uid:
        todo.uid = item.uid
    if item.summary:
        todo.summary = item.summary
    if item.status:
        todo.status = _HA_STATUS_TO_ICS.get(item.status, TodoStatus.NEEDS_ACTION)

    # RFC 5545 §3.8.2.3: DUE is the *exclusive* end – ical adds +1 day for
    # date-only values, so we must pass the raw date here (the library adjusts).
    todo.due = item.due
    todo.description = item.description
    return todo


# ---------------------------------------------------------------------------
# Description field helpers (tag-based metadata encoding)
# ---------------------------------------------------------------------------

_DESC_TAG_RE = re.compile(r"\[(?P<tag>[a-z_]+):(?P<value>[^\]]+)\]")


def _split_quantity_and_unit(quantity: str | None) -> tuple[str | None, str | None]:
    """Split a free-text quantity into quantity and optional unit."""
    if not quantity:
        return None, None
    parts = quantity.strip().split(maxsplit=1)
    if not parts:
        return None, None
    if len(parts) == 1:
        return parts[0], None
    return parts[0], parts[1].strip() or None


def _join_quantity_and_unit(quantity: str | None, unit: str | None) -> str | None:
    """Join quantity and unit for legacy quantity consumers."""
    quantity_str = quantity.strip() if quantity else ""
    unit_str = unit.strip() if unit else ""
    if quantity_str and unit_str:
        return f"{quantity_str} {unit_str}"
    return quantity_str or None


def _shopping_quantity_parts(
    quantity: str | None, unit: str | None
) -> tuple[str | None, str | None]:
    """Read older shopping quantities stored together with their unit."""
    if quantity and not unit:
        combined = re.fullmatch(
            r"(\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?)\s*([^\W\d_].*)",
            quantity,
        )
        if combined:
            return combined.group(1), combined.group(2)
    return quantity, unit


def _try_parse_tag_line(line: str) -> dict[str, str] | None:
    """Parse a line containing only ``[tag:value]`` tokens."""
    matches = list(_DESC_TAG_RE.finditer(line))
    if not matches:
        return None
    consumed = _DESC_TAG_RE.sub("", line).strip()
    if consumed:
        return None
    parsed: dict[str, str] = {}
    for match in matches:
        tag = match.group("tag").strip().lower()
        value = match.group("value").strip()
        if tag and value:
            parsed[tag] = value
    return parsed or None


def _decode_description_structured(
    description: str | None,
) -> tuple[str | None, str | None, str | None, str | None, str | None]:
    """Parse description into ``(quantity, unit, category, repeat, notes)``."""
    if not description:
        return None, None, None, None, None

    quantity: str | None = None
    unit: str | None = None
    category: str | None = None
    repeat: str | None = None
    notes_lines: list[str] = []
    in_metadata = True

    for line in description.splitlines():
        if in_metadata:
            parsed_tags = _try_parse_tag_line(line.strip())
            if parsed_tags is not None:
                if quantity is None and parsed_tags.get(DESC_TAG_QUANTITY):
                    quantity = parsed_tags[DESC_TAG_QUANTITY]
                if unit is None and parsed_tags.get(DESC_TAG_UNIT):
                    unit = parsed_tags[DESC_TAG_UNIT]
                if category is None and parsed_tags.get(DESC_TAG_CATEGORY):
                    category = parsed_tags[DESC_TAG_CATEGORY]
                if repeat is None and parsed_tags.get(DESC_TAG_REPEAT):
                    repeat = parsed_tags[DESC_TAG_REPEAT]
                continue

            if line.startswith(DESC_QUANTITY_PREFIX):
                quantity_legacy, unit_legacy = _split_quantity_and_unit(
                    line[len(DESC_QUANTITY_PREFIX):].strip()
                )
                if quantity is None:
                    quantity = quantity_legacy
                if unit is None:
                    unit = unit_legacy
            elif line.startswith(DESC_CATEGORY_PREFIX):
                if category is None:
                    category = line[len(DESC_CATEGORY_PREFIX):].strip() or None
            elif line.strip() == "":
                in_metadata = False
            else:
                in_metadata = False
                notes_lines.append(line)
        else:
            notes_lines.append(line)

    notes = "\n".join(notes_lines).strip() or None
    return quantity, unit, category, repeat, notes


def _encode_description(
    quantity: str | None,
    category: str | None,
    notes: str | None,
    *,
    unit: str | None = None,
    repeat: str | None = None,
    category_mode: str | None = None,
) -> str | None:
    """Build the internal iCalendar description from metadata and notes::

        [quantity:2] [unit:kg] [category:Meat] [repeat:FREQ=WEEKLY;BYDAY=MO]

        Notes go here on a separate paragraph.
    """
    tags: list[str] = []

    quantity_value = quantity.strip() if quantity else ""
    unit_value = unit.strip() if unit else ""
    if quantity_value:
        tags.append(f"[{DESC_TAG_QUANTITY}:{quantity_value}]")
    if unit_value:
        tags.append(f"[{DESC_TAG_UNIT}:{unit_value}]")

    category_value = category.strip() if category else ""
    if category_value:
        tags.append(f"[{DESC_TAG_CATEGORY}:{category_value}]")

    category_mode_value = category_mode.strip() if category_mode else ""
    if category_mode_value:
        tags.append(f"[{DESC_TAG_CATEGORY_MODE}:{category_mode_value}]")

    repeat_value = repeat.strip() if repeat else ""
    if repeat_value:
        tags.append(f"[{DESC_TAG_REPEAT}:{repeat_value}]")

    metadata = " ".join(tags)
    notes_stripped = notes.strip() if notes else ""
    if metadata and notes_stripped:
        return f"{metadata}\n\n{notes_stripped}"
    return metadata or notes_stripped or None


def _description_tag(description: str | None, wanted: str) -> str | None:
    """Read one leading structured-description tag without changing its API."""
    if not description:
        return None
    for line in description.splitlines():
        parsed = _try_parse_tag_line(line.strip())
        if parsed is None:
            break
        if value := parsed.get(wanted):
            return value
    return None


def _description_with_recurrence(description: str | None, rrule: str | None) -> str | None:
    """Replace the recurrence tag while keeping other metadata and notes."""
    quantity, unit, category, _, notes = _decode_description_structured(description)
    return _encode_description(
        quantity, category, notes, unit=unit, repeat=rrule,
        category_mode=_description_tag(description, DESC_TAG_CATEGORY_MODE),
    )


def _decode_description(
    description: str | None,
) -> tuple[str | None, str | None, str | None]:
    """Legacy-compatible parser returning ``(quantity, category, notes)``."""
    quantity, unit, category, _repeat, notes = _decode_description_structured(description)
    return _join_quantity_and_unit(quantity, unit), category, notes


# ---------------------------------------------------------------------------
# Platform setup
# ---------------------------------------------------------------------------

async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Better To-do todo platform."""
    if config_entry.unique_id == ALEXA_DIRECT:
        if (coordinator := config_entry.runtime_data) is None:
            return
        from homeassistant.helpers.importlib import async_import_module

        alexa_todo = await async_import_module(hass, f"{__package__}.alexa_todo")
        async_add_entities(
            alexa_todo.AlexaTodoList(coordinator, item.id, item.list_type.value.lower())
            for item in coordinator.lists
        )
        return

    store: BetterTodoListStore = config_entry.runtime_data

    # Load .ics in an executor so we don't block the event loop
    ics_content = await store.async_load()
    calendar = await hass.async_add_executor_job(
        IcsCalendarStream.calendar_from_ics, ics_content or _EMPTY_ICS
    )

    name = config_entry.title
    entity = BetterTodoListEntity(
        store=store,
        calendar=calendar,
        name=name,
        unique_id=config_entry.entry_id,
        config_entry=config_entry,
    )

    entities = [entity]

    domain_data = hass.data.setdefault(config_entry.domain, {})
    if not domain_data.get(DATA_DEFAULT_LIST_ADDED):
        shopping_store = BetterTodoListStore(
            hass,
            Path(hass.config.path(STORAGE_PATH.format(key=DEFAULT_SHOPPING_LIST_KEY))),
        )
        shopping_ics_content = await shopping_store.async_load()
        shopping_calendar = await hass.async_add_executor_job(
            IcsCalendarStream.calendar_from_ics, shopping_ics_content or _EMPTY_ICS
        )
        entities.append(
            ShoppingListTodoListEntity(
                store=shopping_store,
                calendar=shopping_calendar,
                name=DEFAULT_SHOPPING_LIST_NAME,
                unique_id=f"{config_entry.domain}_{DEFAULT_SHOPPING_LIST_KEY}",
                config_entry=config_entry,
                purchase_history=PurchaseHistory(BetterTodoListStore(
                    hass, Path(hass.config.path(SHOPPING_HISTORY_STORAGE_PATH)),
                )),
            )
        )
        domain_data[DATA_DEFAULT_LIST_ADDED] = True

    async_add_entities(entities, update_before_add=False)

    # Register the custom recurrence service on the todo platform
    platform = async_get_current_platform()
    platform.async_register_entity_service(
        SERVICE_SET_TASK_RECURRENCE,
        {
            vol.Required(ATTR_ITEM): cv.string,
            vol.Optional(ATTR_RRULE): vol.Any(None, cv.string),
        },
        "_async_set_task_recurrence",
    )
    platform.async_register_entity_service(
        SERVICE_SET_TASK_DETAILS,
        {
            vol.Required(ATTR_ITEM): cv.string,
            vol.Optional(ATTR_QUANTITY): vol.Any(None, cv.string),
            vol.Optional(ATTR_UNIT): vol.Any(None, cv.string),
            vol.Optional(ATTR_CATEGORY): vol.Any(None, cv.string),
            vol.Optional(ATTR_NOTES): vol.Any(None, cv.string),
        },
        "_async_set_task_details",
    )
    platform.async_register_entity_service(
        SERVICE_SET_TASK_PRIORITY,
        {
            vol.Required(ATTR_ITEM): cv.string,
            vol.Optional(ATTR_PRIORITY): vol.Any(
                None, vol.All(int, vol.Range(min=1, max=_MAX_PRIORITY))
            ),
        },
        "_async_set_task_priority",
    )
    platform.async_register_entity_service(
        "add_shopping_category",
        {vol.Required("name"): cv.string},
        "_async_add_shopping_category",
    )
    platform.async_register_entity_service(
        "rename_shopping_category",
        {vol.Required("category"): cv.string, vol.Required("name"): cv.string},
        "_async_rename_shopping_category",
    )
    platform.async_register_entity_service(
        "resolve_shopping_suggestion",
        {vol.Required("suggestion_id"): cv.string, vol.Required("accept"): bool},
        "_async_resolve_shopping_suggestion",
    )
    platform.async_register_entity_service(
        "set_task_assignee",
        {
            vol.Required(ATTR_ITEM): cv.string,
            vol.Optional("user_id"): vol.Any(None, cv.string),
        },
        "_async_set_task_assignee",
    )
    platform.async_register_entity_service(
        "add_assigned_task",
        {
            vol.Required("summary"): cv.string,
            vol.Optional("user_id"): cv.string,
            vol.Optional("description"): cv.string,
            vol.Optional("due_date"): cv.date,
            vol.Optional("due_datetime"): cv.datetime,
            vol.Optional(ATTR_RRULE): cv.string,
        },
        "_async_add_assigned_task",
    )


# Minimal valid empty calendar used when no .ics file exists yet
_EMPTY_ICS = (
    "BEGIN:VCALENDAR\r\n"
    "VERSION:2.0\r\n"
    "PRODID:-//better_todo//better_todo 1.0//EN\r\n"
    "END:VCALENDAR\r\n"
)


# ---------------------------------------------------------------------------
# Entity
# ---------------------------------------------------------------------------

_FULL_FEATURES = (
    TodoListEntityFeature.CREATE_TODO_ITEM
    | TodoListEntityFeature.DELETE_TODO_ITEM
    | TodoListEntityFeature.UPDATE_TODO_ITEM
    | TodoListEntityFeature.MOVE_TODO_ITEM
    | TodoListEntityFeature.SET_DUE_DATE_ON_ITEM
    | TodoListEntityFeature.SET_DUE_DATETIME_ON_ITEM
    | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
)

_SHOPPING_LIST_FEATURES = (
    TodoListEntityFeature.CREATE_TODO_ITEM
    | TodoListEntityFeature.DELETE_TODO_ITEM
    | TodoListEntityFeature.UPDATE_TODO_ITEM
    | TodoListEntityFeature.MOVE_TODO_ITEM
    | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
)


class BetterTodoListEntity(TodoListEntity):
    """A to-do list backed by a local .ics file with RRULE support."""

    _attr_should_poll = False
    _attr_supported_features = _FULL_FEATURES
    _attr_name: str | None

    def __init__(
        self,
        store: BetterTodoListStore,
        calendar: Calendar,
        name: str,
        unique_id: str,
        config_entry: ConfigEntry | None = None,
    ) -> None:
        """Initialize the entity."""
        self._store = store
        self._calendar = calendar
        self._calendar_lock = asyncio.Lock()
        self._config_entry = config_entry
        self._list_sync: ListSync | None = None
        self._attr_name = name
        self._attr_unique_id = unique_id

    # ------------------------------------------------------------------
    # HA lifecycle
    # ------------------------------------------------------------------

    async def async_added_to_hass(self) -> None:
        """Prune expired tasks on startup and schedule a daily check."""
        await super().async_added_to_hass()
        if self._config_entry is not None:
            shopping = isinstance(self, ShoppingListTodoListEntity)
            self._list_sync = ListSync(
                self.hass, self._config_entry, self,
                key=DEFAULT_SHOPPING_LIST_KEY if shopping else self._attr_unique_id,
                option=CONF_SHOPPING_SYNC_TARGETS if shopping else CONF_TASK_SYNC_TARGETS,
                shopping=shopping,
            )
        await self._async_purge_completed(dt_util.now())
        await self.async_update()
        self.async_on_remove(async_track_time_interval(
            self.hass, self._async_cleanup_completed, datetime.timedelta(days=1)
        ))
        if self._list_sync is not None:
            self._list_sync.async_start()

    async def async_will_remove_from_hass(self) -> None:
        """Wait for external operations before unloading the calendar."""
        if self._list_sync is not None:
            await self._list_sync.async_stop()
        await super().async_will_remove_from_hass()

    async def _async_cleanup_completed(self, now: datetime.datetime) -> None:
        """Publish the updated list if the daily cleanup removed any tasks."""
        if await self._async_purge_completed(now):
            await self.async_update_ha_state(force_refresh=True)

    async def _async_purge_completed(self, now: datetime.datetime) -> bool:
        """Remove only completed items with a known, expired completion date."""
        zone = dt_util.get_default_time_zone()
        now = now.astimezone(datetime.UTC)
        async with self._calendar_lock:
            # Read the saved options at cleanup time so changes apply without a reload.
            options = self._config_entry.options if self._config_entry is not None else {}
            if not options.get(CONF_COMPLETED_CLEANUP_ENABLED, True):
                return False
            retention = options.get(
                CONF_COMPLETED_RETENTION_MONTHS, DEFAULT_COMPLETED_RETENTION_MONTHS
            )
            previous = list(self._calendar.todos)
            retained = [
                todo for todo in previous
                if not (
                    todo.status == TodoStatus.COMPLETED
                    and todo.completed is not None
                    and _completion_expired(
                        todo.completed, now, zone, retention,
                        weeks=options.get(CONF_COMPLETED_RETENTION_WEEKS),
                    )
                    and not self._retain_completed_item(todo.uid)
                )
            ]
            if len(retained) == len(previous):
                return False
            # Filter exact records instead of using TodoStore.delete, which can
            # cascade to related tasks that are still open.
            self._calendar.todos[:] = retained
            try:
                await self._async_save()
            except (OSError, CalendarError):
                self._calendar.todos[:] = previous
                _LOGGER.exception("Could not save expired task cleanup for %s", self._attr_name)
                return False
        return True

    def _retain_completed_item(self, uid: str) -> bool:
        """Return whether a completed record must survive automatic cleanup."""
        return self._list_sync is not None and self._list_sync.retains_completion(uid)

    # ------------------------------------------------------------------
    # State helpers
    # ------------------------------------------------------------------

    def _new_todo_store(self) -> TodoStore:
        return TodoStore(self._calendar, tzinfo=dt_util.get_default_time_zone())

    def _find_ical_todo(self, uid: str) -> Todo | None:
        """Return the raw ical.Todo for the given UID, or None."""
        for todo in self._calendar.todos:
            if todo.uid == uid:
                return todo
        return None

    @staticmethod
    def _next_occurrence(todo: Todo) -> datetime.date | datetime.datetime | None:
        """Return the next occurrence date for a recurring todo, or None."""
        due = todo.due
        if not todo.rrule or due is None:
            return None

        now = dt_util.now()
        cutoff: datetime.date
        if isinstance(due, datetime.datetime):
            cutoff = max(due, now if due.tzinfo else now.replace(tzinfo=None))
        else:
            cutoff = max(due, now.date())

        try:
            # The iterator is ordered and rules without an end can be very large.
            return next((occ for occ in todo.as_rrule() or () if occ > cutoff), None)
        except (CalendarError, ValueError):
            return None

    # ------------------------------------------------------------------
    # HA state / extra attributes
    # ------------------------------------------------------------------

    def _public_item_text(self, todo: Todo) -> tuple[str, str | None]:
        """Expose the title and only the user's notes through Home Assistant."""
        return todo.summary or "", _decode_description_structured(todo.description)[-1]

    def _public_item(self, todo: Todo) -> TodoItem:
        summary, description = self._public_item_text(todo)
        return TodoItem(
            uid=todo.uid, summary=summary, description=description, due=todo.due,
            completed=todo.completed,
            status=_ICS_STATUS_TO_HA.get(
                todo.status or TodoStatus.NEEDS_ACTION, TodoItemStatus.NEEDS_ACTION,
            ),
        )

    async def async_update(self) -> None:
        """Rebuild ``_attr_todo_items`` from the in-memory calendar."""
        self._attr_todo_items = [self._public_item(todo) for todo in self._calendar.todos]
        if self._list_sync is not None:
            self._list_sync.async_request()

    def sync_items(self) -> dict[str, TodoItem]:
        """Read the last published calendar snapshot by UID."""
        return {item.uid: item for item in self._attr_todo_items or () if item.uid}

    async def async_import_sync_item(self, item: TodoItem) -> None:
        """Import an external item with its preallocated local UID."""
        await self._async_add_ical_todo(_ha_item_to_ical(item), if_missing=True)

    async def async_is_synced_item_completed(self, uid: str) -> bool:
        """Check the persisted local status of a linked item."""
        async with self._calendar_lock:
            todo = self._find_ical_todo(uid)
            return todo is not None and todo.status == TodoStatus.COMPLETED

    async def async_apply_sync_changes(
        self, uid: str, expected: TodoItem, fields: dict[str, str],
    ) -> TodoItem | None:
        """Apply remote changes if the local item still matches the sync snapshot."""
        item = dataclasses.replace(
            expected,
            summary=fields.get("summary", expected.summary),
            description=fields.get("description", expected.description),
            status=TodoItemStatus(fields["status"]) if "status" in fields else expected.status,
        )
        if not await self._async_update_item(item, expected=expected):
            return None
        return self.sync_items().get(uid)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose per-task recurrence info and description-tag details."""
        recurrence: dict[str, str] = {}
        priorities: dict[str, int] = {}
        details: dict[str, dict[str, str]] = {}
        assignees: dict[str, str] = {}
        locations: dict[str, str] = {}
        shopping = isinstance(self, ShoppingListTodoListEntity)
        for todo in self._calendar.todos:
            if todo.location:
                locations[todo.uid] = todo.location
            if todo.priority:
                priorities[todo.uid] = min(todo.priority, _MAX_PRIORITY)
            if user_id := _get_assignee(todo):
                assignees[todo.uid] = user_id
            if todo.rrule:
                try:
                    recurrence[todo.uid] = todo.rrule.as_rrule_str()
                except (AttributeError, ValueError):
                    recurrence[todo.uid] = str(todo.rrule)
            quantity, unit, category, repeat, notes = _decode_description_structured(
                todo.description
            )
            if quantity is not None or unit is not None or category is not None or repeat is not None or (shopping and notes):
                entry: dict[str, str] = {}
                quantity_joined = _join_quantity_and_unit(quantity, unit)
                if quantity_joined is not None:
                    entry["quantity"] = quantity_joined
                if shopping:
                    entry["summary"] = todo.summary or ""
                    quantity, unit = _shopping_quantity_parts(quantity, unit)
                    entry["quantity_value"] = quantity or "1"
                    if notes:
                        entry["notes"] = notes
                if unit is not None:
                    entry["unit"] = unit
                if category is not None:
                    entry["category"] = category
                    if _description_tag(todo.description, DESC_TAG_CATEGORY_MODE) == "manual":
                        entry["category_mode"] = "manual"
                if repeat is not None:
                    entry["repeat"] = repeat
                details[todo.uid] = entry
        attrs: dict[str, Any] = {}
        if isinstance(self, ShoppingListTodoListEntity):
            attrs["better_todo_shopping_list"] = True
            attrs["shopping_categories"] = self.shopping_categories
            if self.shopping_category_labels:
                attrs["shopping_category_labels"] = self.shopping_category_labels
        else:
            attrs["task_assignees"] = assignees
            attrs["task_priorities"] = priorities
        if locations:
            attrs["task_locations"] = locations
        if recurrence:
            attrs["task_recurrence"] = recurrence
        if details:
            attrs["task_details"] = details
        return attrs

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Create a new task, expanding quick tags from its name."""
        await self._async_create_task(item)

    async def _async_create_task(
        self, item: TodoItem, *, user_id: str | None = None, rrule: str | None = None,
    ) -> None:
        now = dt_util.now().astimezone(dt_util.get_default_time_zone())
        quick = _parse_quick_tags(item.summary or "", shopping=False, now=now)
        if not quick.summary:
            raise ServiceValidationError("A task name is required")
        recurrence = rrule or quick.rrule
        description = _append_quick_note(item.description, quick.note)
        todo = _ha_item_to_ical(dataclasses.replace(
            item,
            summary=quick.summary,
            due=item.due or quick.due,
            description=_description_with_recurrence(description, recurrence) if recurrence else description,
        ))
        todo.location = quick.location
        if quick.priority is not None:
            todo.priority = Priority(quick.priority)
        if user_id is None and quick.assignee:
            user_id = await self._async_resolve_quick_assignee(quick.assignee)
        if user_id:
            _set_assignee(todo, user_id)
        if recurrence:
            try:
                todo.rrule = Recur.from_rrule(recurrence)
            except ValueError as err:
                raise ServiceValidationError("Invalid task recurrence") from err
        await self._async_add_ical_todo(todo)

    async def _async_add_ical_todo(self, todo: Todo, *, if_missing: bool = False) -> None:
        """Persist and publish a new calendar task."""
        async with self._calendar_lock:
            if if_missing and self._find_ical_todo(todo.uid) is not None:
                return
            await self._async_insert_ical_todo(todo)
        await self.async_update_ha_state(force_refresh=True)

    async def _async_insert_ical_todo(self, todo: Todo) -> None:
        """Insert a new item with the calendar lock already held."""
        todo_store = self._new_todo_store()
        previous_todos = self._calendar.todos.copy()
        previous_timezones = self._calendar.timezones.copy()
        try:
            await self.hass.async_add_executor_job(todo_store.add, todo)
            await self._async_save()
        except Exception:
            self._calendar.todos[:] = previous_todos
            self._calendar.timezones[:] = previous_timezones
            raise

    async def _async_resolve_shopping_suggestion(self, suggestion_id: str, accept: bool) -> None:
        """Reject suggestion actions on task lists."""
        raise ServiceValidationError("Suggestions are only available on the Shopping List")

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Update a task and retain completed occurrences when a series advances."""
        await self._async_update_item(item)

    def _advanced_series_for(self, occurrence: Todo) -> Todo | None:
        """Find the series if it is still open at the due date reached on completion."""
        if occurrence.status != TodoStatus.COMPLETED or occurrence.due is None:
            return None
        for category in occurrence.categories:
            if not category.startswith(_RECURRENCE_ORIGIN_PREFIX):
                continue
            uid, _, next_due = category.removeprefix(_RECURRENCE_ORIGIN_PREFIX).rpartition("|")
            series = self._find_ical_todo(uid)
            if (
                series is not None and series.rrule and series.status != TodoStatus.COMPLETED
                and series.due is not None and series.due.isoformat() == next_due
            ):
                return series
        return None

    async def _async_update_item(self, item: TodoItem, *, expected: TodoItem | None = None) -> bool:
        async with self._calendar_lock:
            existing = self._find_ical_todo(item.uid)  # type: ignore[arg-type]
            if expected is not None and (existing is None or self._public_item(existing) != expected):
                return False
            item = self._prepare_item_update(item, existing)
            completed_occurrence = None
            series = (
                self._advanced_series_for(existing)
                if existing is not None and item.status == TodoItemStatus.NEEDS_ACTION else None
            )

            if (
                item.status == TodoItemStatus.COMPLETED
                and existing is not None
                and existing.status != TodoStatus.COMPLETED
            ):
                next_due = self._next_occurrence(existing)
                if next_due is not None:
                    quantity, unit, category, _, notes = _decode_description_structured(
                        existing.description
                    )
                    completed_occurrence = Todo(
                        summary=existing.summary,
                        due=existing.due,
                        location=existing.location,
                        status=TodoStatus.COMPLETED,
                        completed=dt_util.now().astimezone(datetime.UTC),
                        description=_encode_description(quantity, category, notes, unit=unit),
                        categories=[
                            *existing.categories,
                            f"{_RECURRENCE_ORIGIN_PREFIX}{existing.uid}|{next_due.isoformat()}",
                        ],
                        priority=existing.priority,
                    )
                    item = dataclasses.replace(
                        item,
                        status=TodoItemStatus.NEEDS_ACTION,
                        due=next_due,
                    )

            todo = _ha_item_to_ical(item)
            if existing is not None:
                todo.categories = [
                    category for category in existing.categories
                    if item.status != TodoItemStatus.NEEDS_ACTION or not category.startswith(_RECURRENCE_ORIGIN_PREFIX)
                ]
                todo.priority = existing.priority

            # Preserve the RRULE on updates that don't touch recurrence
            if existing is not None and existing.rrule is not None and todo.rrule is None:
                todo.rrule = existing.rrule

            todo_store = self._new_todo_store()
            previous_todos = self._calendar.todos.copy()
            previous_timezones = self._calendar.timezones.copy()
            try:
                if series is not None and existing is not None:
                    restored = Todo(uid=series.uid, due=existing.due)
                    await self.hass.async_add_executor_job(todo_store.edit, series.uid, restored)
                    await self.hass.async_add_executor_job(todo_store.delete, existing.uid)
                else:
                    await self.hass.async_add_executor_job(todo_store.edit, todo.uid, todo)
                    if completed_occurrence is not None:
                        await self.hass.async_add_executor_job(todo_store.add, completed_occurrence)
                await self._async_save()
            except Exception:
                self._calendar.todos[:] = previous_todos
                self._calendar.timezones[:] = previous_timezones
                raise
        await self.async_update_ha_state(force_refresh=True)
        return True

    def _prepare_item_update(self, item: TodoItem, existing: Todo | None) -> TodoItem:
        """Restore internal metadata when a standard client sends plain notes."""
        if existing is None:
            return item
        old = existing.description
        quantity, unit, category, repeat, _ = _decode_description_structured(old)
        new_quantity, new_unit, new_category, new_repeat, notes = (
            _decode_description_structured(item.description)
        )
        return dataclasses.replace(item, description=_encode_description(
            new_quantity or quantity, new_category or category, notes,
            unit=new_unit or unit, repeat=new_repeat or repeat,
            category_mode=(
                _description_tag(item.description, DESC_TAG_CATEGORY_MODE)
                or _description_tag(old, DESC_TAG_CATEGORY_MODE)
            ),
        ))

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Delete tasks by UID."""
        deletion = self._list_sync.async_stage_alexa_deletions(uids) if self._list_sync else nullcontext()
        async with deletion:
            async with self._calendar_lock:
                previous = list(self._calendar.todos)
                todo_store = self._new_todo_store()
                try:
                    for uid in uids:
                        await self.hass.async_add_executor_job(todo_store.delete, uid)
                    await self._async_save()
                except Exception:
                    self._calendar.todos[:] = previous
                    raise
            await self.async_update_ha_state(force_refresh=True)

    async def async_move_todo_item(
        self, uid: str, previous_uid: str | None = None
    ) -> None:
        """Reorder a task (move after *previous_uid*, or to the top if None)."""
        async with self._calendar_lock:
            todos: list[Todo] = list(self._calendar.todos)
            idx = next((i for i, t in enumerate(todos) if t.uid == uid), None)
            if idx is None:
                return
            todo = todos.pop(idx)
            if previous_uid is None:
                todos.insert(0, todo)
            else:
                prev_idx = next(
                    (i for i, t in enumerate(todos) if t.uid == previous_uid),
                    len(todos) - 1,
                )
                todos.insert(prev_idx + 1, todo)
            # Rebuild calendar todos in new order
            self._calendar.todos.clear()
            for t in todos:
                self._calendar.todos.append(t)
            await self._async_save()
        await self.async_update_ha_state(force_refresh=True)

    # ------------------------------------------------------------------
    # Custom service: set_task_details
    # ------------------------------------------------------------------

    async def _async_set_task_details(self, call: ServiceCall) -> None:
        """Handle the ``better_todo.set_task_details`` service call.

        Parameters
        ----------
        call.data[ATTR_ITEM]:     UID of the task to update.
        call.data[ATTR_QUANTITY]: Free-text quantity string (e.g. '2 kg').
                                  Omit or ``None`` to leave unchanged.
        call.data[ATTR_UNIT]:     Optional unit string (e.g. 'kg').
                                  Omit or ``None`` to leave unchanged.
        call.data[ATTR_CATEGORY]: Category label (e.g. 'Meat').
                                  Omit or ``None`` to leave unchanged.
        call.data[ATTR_NOTES]:    Optional free-text notes to store alongside
                                  the structured metadata.
                                  Omit or ``None`` to leave unchanged.
        """
        uid: str = call.data[ATTR_ITEM]
        new_quantity: str | None = call.data.get(ATTR_QUANTITY) or None
        new_unit: str | None = call.data.get(ATTR_UNIT) or None
        new_category: str | None = call.data.get(ATTR_CATEGORY) or None
        new_notes: str | None = call.data.get(ATTR_NOTES) or None

        async with self._calendar_lock:
            existing = self._find_ical_todo(uid)
            if existing is None:
                _LOGGER.warning(
                    "set_task_details: task UID '%s' not found", uid
                )
                return

            # Read back whatever was already stored so callers can update
            # individual fields without wiping the others.
            old_quantity, old_unit, old_category, old_repeat, old_notes = (
                _decode_description_structured(
                existing.description
                )
            )

            parsed_new_quantity, parsed_new_unit = _split_quantity_and_unit(new_quantity)
            quantity = (
                parsed_new_quantity if parsed_new_quantity is not None else old_quantity
            )
            unit = new_unit if new_unit is not None else (
                parsed_new_unit if parsed_new_unit is not None else old_unit
            )
            category = new_category if new_category is not None else old_category
            notes = new_notes if new_notes is not None else old_notes

            existing.description = _encode_description(
                quantity,
                category,
                notes,
                unit=unit,
                repeat=old_repeat,
                category_mode=(
                    "manual"
                    if isinstance(self, ShoppingListTodoListEntity)
                    and new_category is not None
                    else _description_tag(existing.description, DESC_TAG_CATEGORY_MODE)
                ),
            )
            await self._async_save()

        if isinstance(self, ShoppingListTodoListEntity) and new_category is not None:
            self._remember_product_category(existing.summary or "", new_category)
        await self.async_update_ha_state(force_refresh=True)

    # ------------------------------------------------------------------
    # Custom service: set_task_recurrence
    # ------------------------------------------------------------------

    async def _async_set_task_recurrence(
        self, item: str, rrule: str | None = None
    ) -> None:
        """Handle the ``better_todo.set_task_recurrence`` service call.

        Parameters
        ----------
        item:  UID of the task to update.
        rrule: RRULE string (e.g. 'FREQ=WEEKLY;BYDAY=MO') or ``None`` / empty
               string to remove recurrence.

        Home Assistant entity services pass validated service fields as keyword
        arguments to the registered handler, rather than as a ``ServiceCall``.
        """
        uid = item
        rrule_str = rrule or None

        async with self._calendar_lock:
            existing = self._find_ical_todo(uid)
            if existing is None:
                _LOGGER.warning(
                    "set_task_recurrence: task UID '%s' not found", uid
                )
                return

            if rrule_str:
                try:
                    existing.rrule = Recur.from_rrule(rrule_str)
                except ValueError as exc:
                    _LOGGER.error(
                        "set_task_recurrence: invalid RRULE '%s': %s",
                        rrule_str,
                        exc,
                    )
                    return
            else:
                existing.rrule = None

            quantity, unit, category, _repeat, notes = _decode_description_structured(
                existing.description
            )
            existing.description = _encode_description(
                quantity,
                category,
                notes,
                unit=unit,
                repeat=rrule_str,
            )

            await self._async_save()

        await self.async_update_ha_state(force_refresh=True)

    # ------------------------------------------------------------------
    # Shopping List category management
    # ------------------------------------------------------------------

    async def _async_add_shopping_category(self, name: str) -> None:
        """Add a category to the built-in shopping list."""
        if not isinstance(self, ShoppingListTodoListEntity):
            raise ServiceValidationError("Categories can only be added to the Shopping List")
        self.add_shopping_category(name)
        await self.async_update_ha_state(force_refresh=True)

    async def _async_rename_shopping_category(self, category: str, name: str) -> None:
        """Rename a Shopping List category without changing its identifier."""
        if not isinstance(self, ShoppingListTodoListEntity):
            raise ServiceValidationError("Categories can only be edited on the Shopping List")
        self.rename_shopping_category(category, name)
        await self.async_update_ha_state(force_refresh=True)

    # ------------------------------------------------------------------
    # Assignment
    # ------------------------------------------------------------------

    async def _async_set_task_priority(
        self, item: str, priority: int | None = None
    ) -> None:
        """Set a task's iCalendar priority or clear it."""
        if isinstance(self, ShoppingListTodoListEntity):
            raise ServiceValidationError("Shopping list items cannot have a priority")
        async with self._calendar_lock:
            todo = self._find_ical_todo(item)
            if todo is None:
                raise ServiceValidationError("Task not found")
            previous = todo.priority
            todo.priority = Priority(priority) if priority is not None else None
            try:
                await self._async_save()
            except BaseException:
                todo.priority = previous
                raise
        await self.async_update_ha_state(force_refresh=True)

    async def _async_resolve_quick_assignee(self, name: str) -> str:
        """Resolve an active user by ID, username, or an unambiguous name."""
        def normalize(value: str) -> str:
            return " ".join(re.findall(r"[^\W_]+", _quick_value(value)))

        wanted = normalize(name)
        users = [
            user for user in await self.hass.auth.async_get_users()
            if user.is_active and not user.system_generated
        ]
        for user in users:
            if user.id.casefold() == name.casefold():
                return user.id

        exact: list[str] = []
        partial: list[str] = []
        for user in users:
            aliases = {normalize(user.name or "")}
            for credential in getattr(user, "credentials", ()):
                if credential.auth_provider_type == "homeassistant":
                    username = credential.data.get("username")
                    if isinstance(username, str):
                        aliases.add(normalize(username))
            if wanted and wanted in aliases:
                exact.append(user.id)
            elif wanted and any(
                alias.startswith(wanted) or any(word.startswith(wanted) for word in alias.split())
                for alias in aliases
            ):
                partial.append(user.id)
        matches = exact or partial
        if len(matches) != 1:
            reason = "ambiguous" if matches else "not found"
            raise ServiceValidationError(f"Assignee '{name}' was {reason}. Use the full name or username.")
        return matches[0]

    async def _async_validate_assignee(self, user_id: str | None) -> None:
        """Require a human Home Assistant user on regular task lists."""
        if isinstance(self, ShoppingListTodoListEntity):
            raise ServiceValidationError("Shopping list items cannot be assigned")
        if user_id:
            user = await self.hass.auth.async_get_user(user_id)
            if not user or not user.is_active or user.system_generated:
                raise ServiceValidationError("This Home Assistant user cannot be assigned")

    async def _async_set_task_assignee(
        self, item: str, user_id: str | None = None
    ) -> None:
        """Assign an existing task or clear its assignment."""
        await self._async_validate_assignee(user_id)
        async with self._calendar_lock:
            todo = self._find_ical_todo(item)
            if todo is None:
                raise ServiceValidationError("Task not found")
            previous = todo.categories
            _set_assignee(todo, user_id)
            try:
                await self._async_save()
            except BaseException:
                todo.categories = previous
                raise
        await self.async_update_ha_state(force_refresh=True)

    async def _async_add_assigned_task(
        self,
        summary: str,
        user_id: str | None = None,
        description: str = "",
        due_date: datetime.date | None = None,
        due_datetime: datetime.datetime | None = None,
        rrule: str | None = None,
    ) -> None:
        """Create the task and any assignment or recurrence together."""
        if due_date is not None and due_datetime is not None:
            raise ServiceValidationError("Specify a due date or a due date and time")
        if user_id == "":
            raise ServiceValidationError("An assignee is required when specifying a user ID")
        await self._async_validate_assignee(user_id)
        if due_datetime is not None and due_datetime.tzinfo is None:
            due_datetime = due_datetime.replace(tzinfo=dt_util.get_default_time_zone())
        await self._async_create_task(
            TodoItem(
                summary=summary, status=TodoItemStatus.NEEDS_ACTION,
                due=due_datetime or due_date, description=description,
            ),
            user_id=user_id, rrule=rrule,
        )

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    async def _async_save(self) -> None:
        """Serialize the in-memory calendar to the .ics file."""
        content = await self.hass.async_add_executor_job(
            IcsCalendarStream.calendar_to_ics, self._calendar
        )
        await self._store.async_store(content)


# ---------------------------------------------------------------------------
# Shopping List entity (description only – no due date)
# ---------------------------------------------------------------------------

class ShoppingListTodoListEntity(BetterTodoListEntity):
    """Shopping List variant with quantities and automatic categorization."""

    _attr_supported_features = _SHOPPING_LIST_FEATURES
    _attr_has_entity_name = True
    _attr_translation_key = "shopping_list"

    def __init__(
        self,
        store: BetterTodoListStore,
        calendar: Calendar,
        name: str,
        unique_id: str,
        config_entry: ConfigEntry | None = None,
        *,
        purchase_history: PurchaseHistory | None = None,
    ) -> None:
        """Initialize the Shopping List entity with a translated name."""
        super().__init__(store, calendar, name, unique_id, config_entry)
        # Let HA resolve the friendly name from translations instead of using
        # the hard-coded DEFAULT_SHOPPING_LIST_NAME constant.
        self._attr_name = None
        self._purchase_history = purchase_history

        options = config_entry.options if config_entry is not None else {}
        self._shopping_sync: ShoppingSync | None = None
        self._custom_categories: list[str] = list(
            options.get(CONF_SHOPPING_CUSTOM_CATEGORIES, [])
        )
        self._category_labels: dict[str, str] = dict(
            options.get(CONF_SHOPPING_CATEGORY_LABELS, {})
        )
        # Keep categories used by older items available in the picker.
        for todo in calendar.todos:
            _, _, category, _, _ = _decode_description_structured(todo.description)
            if category and category not in self.shopping_categories:
                self._custom_categories.append(category)
        saved_overrides = options.get(CONF_SHOPPING_CATEGORY_OVERRIDES, {})
        self._shopping_category_overrides: dict[str, str] = {
            str(product): str(category)
            for product, category in saved_overrides.items()
            if category in self.shopping_categories
        }

    @property
    def shopping_categories(self) -> list[str]:
        """Return the category catalog in display order."""
        return list(dict.fromkeys((*SHOPPING_CATEGORIES, *self._custom_categories)))

    @property
    def shopping_category_labels(self) -> dict[str, str]:
        """Return names chosen by the user for existing category identifiers."""
        return dict(self._category_labels)

    def _validate_shopping_category_name(self, name: str, exclude: str | None = None) -> str:
        """Trim and validate a category label."""
        name = name.strip()
        if not name or len(name) > 60 or re.search(r"[\[\]\x00-\x1f\x7f]", name):
            raise ServiceValidationError(
                "Use a category name of 1–60 characters without brackets or control characters"
            )

        def key(category: str) -> str:
            return _normalize_product_name(category) or category.casefold()

        name_key = key(name)
        if any(
            name_key in (key(category), key(self._category_labels.get(category, category)))
            for category in self.shopping_categories if category != exclude
        ):
            raise ServiceValidationError("This category already exists")
        return name

    def add_shopping_category(self, name: str) -> None:
        """Validate and persist a category, including while it is empty."""
        name = self._validate_shopping_category_name(name)
        categories = [*self._custom_categories, name]
        if self._config_entry is not None:
            self.hass.config_entries.async_update_entry(
                self._config_entry,
                options={
                    **self._config_entry.options,
                    CONF_SHOPPING_CUSTOM_CATEGORIES: categories,
                },
            )
        self._custom_categories = categories

    def rename_shopping_category(self, category: str, name: str) -> None:
        """Save a category label while preserving products and learned assignments."""
        if category not in self.shopping_categories:
            raise ServiceValidationError("This category does not exist")
        name = self._validate_shopping_category_name(name, exclude=category)
        labels = {**self._category_labels, category: name}
        if self._config_entry is not None:
            self.hass.config_entries.async_update_entry(
                self._config_entry,
                options={
                    **self._config_entry.options,
                    CONF_SHOPPING_CATEGORY_LABELS: labels,
                },
            )
        self._category_labels = labels

    def _resolve_quick_category(self, value: str) -> str:
        """Resolve exact category IDs, translated names, and renamed/custom labels."""
        def category_key(label: str) -> str:
            return re.sub(r"[\W_]+", "-", _quick_value(label)).strip("-")

        key = category_key(value)
        matches = {
            category for category in self.shopping_categories
            if any(
                category_key(label) == key
                for label in (
                    category, self._category_labels.get(category, category),
                    *_QUICK_CATEGORY_LABELS.get(category, ()),
                )
            )
        }
        if len(matches) != 1:
            raise ServiceValidationError("Unknown or ambiguous shopping category")
        return matches.pop()

    def _category_for_product(self, product_name: str) -> str:
        """Use a learned correction before falling back to keyword matching."""
        normalized = _normalize_product_name(product_name)
        return self._shopping_category_overrides.get(
            normalized, _shopping_category_for_product(product_name)
        )

    def _remember_product_category(self, product_name: str, category: str) -> None:
        """Persist a user's category correction for future matching products."""
        normalized = _normalize_product_name(product_name)
        if not normalized or category not in self.shopping_categories:
            return
        if self._shopping_category_overrides.get(normalized) == category:
            return
        self._shopping_category_overrides[normalized] = category
        if self._config_entry is not None:
            self.hass.config_entries.async_update_entry(
                self._config_entry,
                options={
                    **self._config_entry.options,
                    CONF_SHOPPING_CUSTOM_CATEGORIES: list(self._custom_categories),
                    CONF_SHOPPING_CATEGORY_OVERRIDES: dict(
                        self._shopping_category_overrides
                    ),
                },
            )

    def _public_item_text(self, todo: Todo) -> tuple[str, str | None]:
        """Expose only the product name and its explicit quantity."""
        summary = todo.summary or ""
        quantity, unit, _, _, _ = _decode_description_structured(todo.description)
        quantity, _ = _shopping_quantity_parts(quantity, unit)
        return (f"{summary} ({quantity})" if quantity else summary), None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose suggestions to the panel without making them to-do items."""
        attrs = super().extra_state_attributes
        if self._purchase_history is not None:
            attrs["shopping_suggestions"] = [
                {"id": suggestion_id, "summary": purchase["summary"],
                 "quantity": purchase["quantity"], "unit": purchase["unit"]}
                for suggestion_id, purchase in self._purchase_history.suggestions.items()
            ]
            attrs["shopping_edit_suggestions"] = self._shopping_edit_suggestions()
        return attrs

    @staticmethod
    def _shopping_review_token(todo: Todo) -> str:
        """Bind a review to the imported name and amount, excluding unrelated edits."""
        quantity, unit, _, _, _ = _decode_description_structured(todo.description)
        quantity, unit = _shopping_quantity_parts(quantity, unit)
        value = repr((todo.summary, quantity, unit))
        return _SHOPPING_REVIEW_PREFIX + hashlib.sha256(value.encode()).hexdigest()

    def _shopping_edit_suggestions(self) -> list[dict[str, Any]]:
        """Offer habitual amounts only for unchanged, unresolved external imports."""
        if self._purchase_history is None:
            return []
        suggestions = []
        for todo in self._calendar.todos:
            if todo.status == TodoStatus.COMPLETED:
                continue
            token = self._shopping_review_token(todo)
            if token not in todo.categories:
                continue
            key = _normalize_product_name(todo.summary or "")
            amount = self._purchase_history.habitual_amount(key)
            if amount is None:
                continue
            quantity, unit, _, _, _ = _decode_description_structured(todo.description)
            quantity, unit = _shopping_quantity_parts(quantity, unit)
            # Compare decimal/fraction representations without converting units.
            try:
                same_quantity = Fraction((quantity or "1").replace(",", ".").replace(" ", "")) == Fraction(
                    amount[0].replace(",", ".").replace(" ", "")
                )
            except (ValueError, ZeroDivisionError):
                same_quantity = False
            if same_quantity and (unit or "").casefold() == (amount[1] or "").casefold():
                continue
            version = hashlib.sha256(repr((token, amount)).encode()).hexdigest()
            suggestions.append({
                "id": f"edit:{todo.uid}:{version}", "uid": todo.uid,
                "summary": todo.summary, "quantity": amount[0], "unit": amount[1],
                "current_quantity": quantity or "1", "current_unit": unit,
            })
        return suggestions

    async def _async_apply_shopping_edit_suggestion(self, suggestion_id: str, accept: bool) -> None:
        """Resolve an import review atomically by editing the same calendar UID."""
        async with self._calendar_lock:
            await self._async_refresh_purchase_history()
            suggestion = next((
                entry for entry in self._shopping_edit_suggestions() if entry["id"] == suggestion_id
            ), None)
            if suggestion is None:
                raise ServiceValidationError("Shopping suggestion is no longer available")
            existing = self._find_ical_todo(suggestion["uid"])
            assert existing is not None
            updated = copy.deepcopy(existing)
            updated.categories = [
                category for category in existing.categories
                if not category.startswith(_SHOPPING_REVIEW_PREFIX)
            ]
            if accept:
                _, _, category, repeat, notes = _decode_description_structured(existing.description)
                updated.description = _encode_description(
                    suggestion["quantity"], category, notes, unit=suggestion["unit"], repeat=repeat,
                    category_mode=_description_tag(existing.description, DESC_TAG_CATEGORY_MODE),
                )
            previous_todos = self._calendar.todos.copy()
            previous_timezones = self._calendar.timezones.copy()
            try:
                await self.hass.async_add_executor_job(self._new_todo_store().edit, existing.uid, updated)
                await self._async_save()
            except Exception:
                self._calendar.todos[:] = previous_todos
                self._calendar.timezones[:] = previous_timezones
                raise
        await self.async_update_ha_state(force_refresh=True)

    async def _async_refresh_purchase_history(self) -> None:
        """Refresh suggestions while holding the calendar lock."""
        if self._purchase_history is None:
            return
        zone = dt_util.get_default_time_zone()
        completed: dict[str, Purchase] = {}
        reopened: set[str] = set()
        pending: set[str] = set()
        for todo in self._calendar.todos:
            summary = todo.summary or ""
            key = _normalize_product_name(summary) or summary.strip().casefold()
            if todo.status != TodoStatus.COMPLETED:
                pending.add(key)
                reopened.add(todo.uid)
            elif todo.completed and key:
                quantity, unit, _, _, _ = _decode_description_structured(todo.description)
                quantity, unit = _shopping_quantity_parts(quantity, unit)
                completed[todo.uid] = {
                    "key": key, "summary": summary, "day": todo.completed.astimezone(zone).date().isoformat(),
                    "quantity": quantity, "unit": unit,
                }
        try:
            await self._purchase_history.async_refresh(
                dt_util.now().astimezone(zone).date(), completed, reopened, pending,
            )
        except (OSError, ValueError, KeyError, TypeError):
            self._purchase_history.suggestions = {}
            _LOGGER.warning("Could not refresh shopping suggestions", exc_info=True)

    async def async_update(self) -> None:
        """Refresh the shopping list and its separate set of suggestions."""
        async with self._calendar_lock:
            await self._async_refresh_purchase_history()
            await super().async_update()

    async def _async_refresh_suggestions_on_schedule(self, _now: datetime.datetime) -> None:
        await self.async_update_ha_state(force_refresh=True)

    async def _async_resolve_shopping_suggestion(self, suggestion_id: str, accept: bool) -> None:
        if suggestion_id.startswith("edit:"):
            await self._async_apply_shopping_edit_suggestion(suggestion_id, accept)
            return
        async with self._calendar_lock:
            await self._async_refresh_purchase_history()
            history = self._purchase_history
            if history is None or (purchase := history.suggestions.get(suggestion_id)) is None:
                raise ServiceValidationError("Shopping suggestion is no longer available")
            if accept:
                item = self._normalize_item(TodoItem(
                    summary=purchase["summary"], status=TodoItemStatus.NEEDS_ACTION,
                    description=_encode_description(purchase["quantity"], None, None, unit=purchase["unit"]),
                ), suggest_unit=True)
                await self._async_insert_ical_todo(_ha_item_to_ical(item))
            else:
                await history.async_dismiss(suggestion_id)
        await self.async_update_ha_state(force_refresh=True)

    def _normalize_item(self, item: TodoItem, *, suggest_unit: bool = False) -> TodoItem:
        """Remove deadlines and assign the product's predefined category."""
        now = dt_util.now().astimezone(dt_util.get_default_time_zone())
        quick = _parse_quick_tags(item.summary or "", shopping=True, now=now)
        quantity, unit, category, _repeat, notes = _decode_description_structured(
            item.description
        )
        quantity, unit = _shopping_quantity_parts(quantity, unit)
        summary = quick.summary
        if match := _SHOPPING_TITLE_QUANTITY_RE.fullmatch(summary):
            summary = match[1]
            quantity = quantity or match[2]
        quantity = quick.quantity or quantity
        unit = quick.unit or unit
        if suggest_unit:
            unit = unit or _shopping_unit_for_product(summary)
        category_mode = _description_tag(item.description, DESC_TAG_CATEGORY_MODE)
        if quick.category:
            category = self._resolve_quick_category(quick.category)
            category_mode = "manual"
        manual_category = (
            category if category_mode == "manual" and category in self.shopping_categories else None
        )
        return dataclasses.replace(
            item,
            summary=summary,
            due=None,
            description=_encode_description(
                quantity,
                manual_category or self._category_for_product(summary),
                _append_quick_note(notes, quick.note),
                unit=unit,
                category_mode="manual" if manual_category else None,
            ),
        )

    async def async_added_to_hass(self) -> None:
        """Migrate saved products to categorized, deadline-free shopping items."""
        if self._config_entry is not None:
            self._shopping_sync = ShoppingSync(self.hass, self._config_entry, self)
            try:
                await self._shopping_sync.async_load()
            except (OSError, ValueError) as err:
                _LOGGER.warning("Could not read shopping sync links: %s", err)
        changed = False
        async with self._calendar_lock:
            for todo in self._calendar.todos:
                quantity, unit, category, repeat, notes = (
                    _decode_description_structured(todo.description)
                )
                automatic_category = self._category_for_product(todo.summary or "")
                category_mode = _description_tag(
                    todo.description, DESC_TAG_CATEGORY_MODE
                )
                # Preserve explicit overrides from this version and legacy
                # custom categories that were never part of the predefined set.
                manual_category = category_mode == "manual" or (
                    category is not None and category not in SHOPPING_CATEGORIES
                )
                target_category = category if manual_category else automatic_category
                if (
                    todo.due is not None
                    or todo.rrule is not None
                    or category != target_category
                    or repeat is not None
                    or (manual_category and category_mode != "manual")
                ):
                    todo.due = None
                    todo.rrule = None
                    todo.description = _encode_description(
                        quantity,
                        target_category,
                        notes,
                        unit=unit,
                        category_mode="manual" if manual_category else None,
                    )
                    changed = True
            if changed:
                await self._async_save()
            # Preserve purchase history before the initial completed-item cleanup.
            await self._async_refresh_purchase_history()
        await super().async_added_to_hass()
        if self._purchase_history is not None:
            self.async_on_remove(async_track_time_interval(
                self.hass, self._async_refresh_suggestions_on_schedule, datetime.timedelta(hours=1),
            ))
        if self._shopping_sync is not None:
            self._shopping_sync.async_start()

    async def async_will_remove_from_hass(self) -> None:
        """Stop synchronization before Home Assistant unloads the list."""
        if self._shopping_sync is not None:
            await self._shopping_sync.async_stop()
        if self._config_entry is not None:
            self.hass.data[self._config_entry.domain].pop(DATA_DEFAULT_LIST_ADDED, None)
        await super().async_will_remove_from_hass()

    def _retain_completed_item(self, uid: str) -> bool:
        return super()._retain_completed_item(uid) or (
            self._shopping_sync is not None and self._shopping_sync.retains_completion(uid)
        )

    async def async_import_sync_item(self, item: TodoItem) -> None:
        await self.async_import_shopping_item(item)

    async def async_import_shopping_item(self, item: TodoItem) -> None:
        """Import a pending item exactly once, including after an interrupted run."""
        assert item.uid is not None
        async with self._calendar_lock:
            if self._find_ical_todo(item.uid) is not None:
                return
            await self._async_refresh_purchase_history()
            # Parse first without guessing units so explicit external amounts remain authoritative.
            normalized = self._normalize_item(item)
            quantity, unit, category, repeat, notes = _decode_description_structured(normalized.description)
            spoken = None
            if not quantity and not unit and not (
                self._purchase_history is not None
                and self._purchase_history.has_product(_normalize_product_name(normalized.summary or ""))
            ):
                spoken = parse_spoken_amount(normalized.summary or "")
            if spoken is not None:
                summary, quantity, unit = spoken
                normalized = self._normalize_item(dataclasses.replace(
                    normalized, summary=summary, description=_encode_description(
                        quantity, category, notes, unit=unit, repeat=repeat,
                        category_mode=_description_tag(normalized.description, DESC_TAG_CATEGORY_MODE),
                    ),
                ))
            automatic_amount = not quantity and not unit
            match = (
                self._purchase_history.match_product(_normalize_product_name(normalized.summary or ""))
                if self._purchase_history is not None and (automatic_amount or spoken is not None)
                and item.status != TodoItemStatus.COMPLETED else None
            )
            if match is not None:
                summary, history_quantity, history_unit = match
                if automatic_amount:
                    quantity, unit = history_quantity, history_unit
                normalized = self._normalize_item(dataclasses.replace(
                    normalized, summary=summary, description=_encode_description(
                        quantity, category, notes, unit=unit, repeat=repeat,
                        category_mode=_description_tag(normalized.description, DESC_TAG_CATEGORY_MODE),
                    ),
                ))
            else:
                normalized = self._normalize_item(normalized, suggest_unit=True)
            todo = _ha_item_to_ical(normalized)
            if match is None or not automatic_amount:
                todo.categories = [*todo.categories, self._shopping_review_token(todo)]
            await self._async_insert_ical_todo(todo)
        await self.async_update_ha_state(force_refresh=True)

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Create a categorized product with a suggested unit when omitted."""
        normalized = self._normalize_item(item, suggest_unit=True)
        if not normalized.summary:
            raise ServiceValidationError("A product name is required")
        await self._async_add_ical_todo(_ha_item_to_ical(normalized))

    def _prepare_item_update(self, item: TodoItem, existing: Todo | None) -> TodoItem:
        """Retain local shopping details when a client updates the public item."""
        if existing is None:
            return self._normalize_item(item)
        old = existing.description
        old_quantity, old_unit, old_category, _, old_notes = _decode_description_structured(old)
        old_quantity, old_unit = _shopping_quantity_parts(old_quantity, old_unit)
        quantity, unit, category, _, _ = _decode_description_structured(item.description)
        category_mode = _description_tag(item.description, DESC_TAG_CATEGORY_MODE)
        summary = item.summary or existing.summary or ""
        if summary == self._public_item_text(existing)[0]:
            summary = existing.summary or ""
        elif match := _SHOPPING_TITLE_QUANTITY_RE.fullmatch(summary):
            summary = match[1]
            quantity = quantity or match[2]
        if not category and not unit and not _description_tag(item.description, DESC_TAG_QUANTITY):
            unit = old_unit
        if not category:
            category_mode = _description_tag(old, DESC_TAG_CATEGORY_MODE)
        return self._normalize_item(dataclasses.replace(
            item, summary=summary, description=_encode_description(
                quantity or old_quantity, category or old_category, old_notes,
                unit=unit, category_mode=category_mode,
            ),
        ))

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Re-categorize a product whenever its name or details change."""
        category = _description_tag(item.description, DESC_TAG_CATEGORY)
        await super().async_update_todo_item(item)
        if item.status == TodoItemStatus.COMPLETED and self._shopping_sync is not None:
            self._shopping_sync.async_request()
        if (
            category
            and _description_tag(item.description, DESC_TAG_CATEGORY_MODE) == "manual"
        ):
            saved = self._find_ical_todo(item.uid or "")
            if saved is not None:
                self._remember_product_category(saved.summary or "", category)

    async def _async_set_task_recurrence(
        self, item: str, rrule: str | None = None
    ) -> None:
        """Reject recurrence because shopping products never have deadlines."""
        raise ServiceValidationError("Shopping list items cannot recur")
