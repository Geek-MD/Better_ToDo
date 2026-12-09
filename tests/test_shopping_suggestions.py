"""Tests for purchase patterns and dismissal across purchase cycles."""
from datetime import date

import pytest

from custom_components.better_todo.shopping_suggestions import Purchase, PurchaseHistory
from custom_components.better_todo.store import BetterTodoListStore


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
