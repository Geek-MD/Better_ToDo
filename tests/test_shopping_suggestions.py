"""Tests for purchase patterns and dismissal across purchase cycles."""
from datetime import date

import pytest

from custom_components.better_todo.shopping_suggestions import Purchase, PurchaseHistory, _next_purchase_day
from custom_components.better_todo.store import BetterTodoListStore


@pytest.mark.parametrize(("purchases", "expected"), [
    (("2026-12-03", "2026-12-06", "2026-12-09"), "2026-12-12"),
    (("2026-11-11", "2026-11-25", "2026-12-09"), "2026-12-23"),
    (("2026-09-14", "2026-10-14", "2026-11-14"), "2026-12-14"),
    (("2026-01-31", "2026-02-28", "2026-03-31"), "2026-04-30"),
    (("2026-02-28", "2026-03-31", "2026-04-30"), "2026-05-31"),
    (("2026-07-20", "2026-09-20", "2026-11-20"), "2027-01-20"),
])
def test_purchase_patterns_support_days_weeks_and_calendar_months(purchases, expected):
    assert _next_purchase_day(*(date.fromisoformat(day) for day in purchases)) == date.fromisoformat(expected)


@pytest.mark.asyncio
async def test_weekly_suggestion_is_due_only_after_a_repeated_interval(tmp_path, mock_hass):
    history = PurchaseHistory(BetterTodoListStore(mock_hass, tmp_path / "history.json"))

    def purchase(product: str, day: str) -> Purchase:
        return {"key": product, "summary": product.title(), "day": day, "quantity": None, "unit": None}

    completed = {
        "1": purchase("leche", "2026-11-18"),
        "2": purchase("leche", "2026-11-25"),
        "3": purchase("leche", "2026-12-02"),
        "4": purchase("pan", "2026-11-20"),
        "5": purchase("pan", "2026-11-20"),
        "6": purchase("pan", "2026-12-02"),
        "7": purchase("cafe", "2026-11-18"),
        "8": purchase("cafe", "2026-11-30"),
        "9": purchase("cafe", "2026-12-02"),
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
