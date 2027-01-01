"""Tests for purchase patterns and dismissal across purchase cycles."""
from datetime import date

import pytest

from custom_components.better_todo.shopping_suggestions import Purchase, PurchaseHistory, _next_purchase_day
from custom_components.better_todo.store import BetterTodoListStore


@pytest.mark.parametrize(("purchases", "expected"), [
    (("2026-12-01",), None),
    (("2026-12-01", "2026-12-01"), None),
    (("2026-12-01", "2026-12-08"), "2026-12-15"),
    (("2026-12-01", "2026-12-08", "2026-12-12"), "2026-12-18"),
    (("2026-12-01", "2026-12-08", "2026-12-12", "2026-12-14"), "2026-12-18"),
    (("2026-12-01", "2026-12-04", "2026-12-11", "2026-12-22"), "2026-12-30"),
    (("2026-01-31", "2026-02-28"), "2026-03-31"),
    (("2026-12-03", "2026-12-06", "2026-12-09"), "2026-12-12"),
    (("2026-11-11", "2026-11-25", "2026-12-09"), "2026-12-23"),
    (("2026-09-14", "2026-10-14", "2026-11-14"), "2026-12-14"),
    (("2026-01-31", "2026-02-28", "2026-03-31"), "2026-04-30"),
    (("2026-02-28", "2026-03-31", "2026-04-30"), "2026-05-31"),
    (("2026-07-20", "2026-09-20", "2026-11-20"), "2027-01-20"),
])
def test_purchase_patterns_support_days_weeks_and_calendar_months(purchases, expected):
    assert _next_purchase_day(*(date.fromisoformat(day) for day in purchases)) == (
        date.fromisoformat(expected) if expected else None
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(("incoming", "keys", "expected"), [
    ("queso", ["queso"], "queso"),
    ("quesoo", ["queso"], "queso"),
    ("queso", ["queso mantecoso"], "queso mantecoso"),
    ("queso", ["queso mantecoso", "queso fresco"], None),
    ("queso", ["queso", "queso fresco"], "queso"),
    ("pan", ["pan integral"], None),
    ("pollo", ["queso"], None),
    ("leche sin lactosa", ["leche con lactosa"], None),
    ("queso crema", ["queso cremoso"], None),
    ("", ["queso"], None),
])
async def test_history_product_match_requires_a_clear_name_and_two_amounts(tmp_path, mock_hass, incoming, keys, expected):
    history = PurchaseHistory(BetterTodoListStore(mock_hass, tmp_path / "history.json"))
    today = date.today()
    completed = {
        f"{key}-{index}": {"key": key, "summary": key.title(), "day": today.isoformat(),
                           "quantity": "500", "unit": "g"}
        for key in keys for index in range(2)
    }
    await history.async_refresh(today, completed, set(), set())
    match = history.match_product(incoming)
    assert match == ((expected.title(), "500", "g") if expected else None)


@pytest.mark.asyncio
async def test_replenishment_starts_at_two_dates_and_adapts_after_restart(tmp_path, mock_hass):
    store = BetterTodoListStore(mock_hass, tmp_path / "history.json")
    history = PurchaseHistory(store)

    def purchase(day):
        return {"key": "pan", "summary": "Pan", "day": f"2026-12-{day:02}",
                "quantity": "2", "unit": "u"}

    await history.async_refresh(date(2026, 12, 14), {"1": purchase(1), "duplicate": purchase(1)}, set(), set())
    assert not history.suggestions  # Two records on the same date do not define an interval.
    await history.async_refresh(date(2026, 12, 14), {"2": purchase(8)}, set(), set())
    assert not history.suggestions
    await history.async_refresh(date(2026, 12, 15), {}, set(), set())
    assert list(history.suggestions) == ["pan:2026-12-08"]
    await history.async_refresh(date(2026, 12, 15), {"3": purchase(12)}, set(), set())
    assert not history.suggestions  # 7 and 4 days give a rounded estimate of 6 days.
    await history.async_refresh(date(2026, 12, 17), {}, set(), set())
    assert not history.suggestions
    history = PurchaseHistory(store)
    await history.async_refresh(date(2026, 12, 18), {}, set(), set())
    assert list(history.suggestions) == ["pan:2026-12-12"]
    await history.async_refresh(date(2026, 12, 18), {"4": purchase(14)}, set(), {"pan"})
    assert not history.suggestions
    await history.async_refresh(date(2026, 12, 18), {}, set(), set())
    assert list(history.suggestions) == ["pan:2026-12-14"]  # Estimate adapts to 4 days.


@pytest.mark.asyncio
async def test_weekly_suggestion_respects_due_date_pending_items_and_dismissal(tmp_path, mock_hass):
    history = PurchaseHistory(BetterTodoListStore(mock_hass, tmp_path / "history.json"))

    def purchase(product: str, day: str) -> Purchase:
        return {"key": product, "summary": product.title(), "day": day, "quantity": None, "unit": None}

    completed = {
        "1": purchase("leche", "2026-11-18"),
        "2": purchase("leche", "2026-11-25"),
        "3": purchase("leche", "2026-12-02"),
    }
    await history.async_refresh(date(2026, 12, 8), completed, set(), set())
    assert not history.suggestions
    await history.async_refresh(date(2026, 12, 9), {}, set(), {"leche"})
    assert not history.suggestions
    await history.async_refresh(date(2026, 12, 9), {}, set(), set())
    assert list(history.suggestions) == ["leche:2026-12-02"]

    await history.async_dismiss("leche:2026-12-02")
    await history.async_refresh(date(2026, 12, 16), {}, set(), set())
    assert not history.suggestions
    await history.async_refresh(date(2026, 12, 16), {"10": purchase("leche", "2026-12-09")}, set(), set())
    assert list(history.suggestions) == ["leche:2026-12-09"]


@pytest.mark.asyncio
@pytest.mark.parametrize(("amounts", "expected"), [
    (["2", "2.0", "2,0"], ("2,0", "u")),
    (["2", "2", "2", "3", "4"], ("2", "u")),
    (["2", "2", "3", "3", "4"], ("3", "u")),
    (["2", "2"], ("2", "u")),
    (["2"], None),
    ([None, "invalid", "0", "-1", "1/0"], None),
])
async def test_habitual_amount_requires_two_matching_purchases_and_breaks_ties_by_recency(tmp_path, mock_hass, amounts, expected):
    history = PurchaseHistory(BetterTodoListStore(mock_hass, tmp_path / "history.json"))
    completed = {
        str(index): {"key": "uno al dia", "summary": "Uno al día", "day": f"2026-12-{index + 1:02}",
                     "quantity": amount, "unit": "u"}
        for index, amount in enumerate(amounts)
    }
    await history.async_refresh(date(2026, 12, 30), completed, set(), {"uno al dia"})
    assert history.habitual_amount("uno al dia") == expected
