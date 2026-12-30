"""Learn purchase intervals from completed shopping items."""
from __future__ import annotations

from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction
import json
from typing import TypedDict

from .store import BetterTodoListStore

_HISTORY_DAYS = 365


class Purchase(TypedDict):
    key: str
    summary: str
    day: str
    quantity: str | None
    unit: str | None


def _next_purchase_day(*purchases: date) -> date | None:
    """Learn from two distinct dates and adapt the interval with each purchase."""
    dates = sorted(set(purchases))
    if len(dates) < 2:
        return None
    last = dates[-1]
    # Preserve recent calendar-month patterns, including month-end purchases.
    recent = dates[-3:]
    month_numbers = [day.year * 12 + day.month - 1 for day in recent]
    month_intervals = [second - first for first, second in zip(month_numbers, month_numbers[1:])]
    months = month_intervals[-1]
    if months > 0 and all(interval == months for interval in month_intervals):
        end = month_numbers[-1]
        month_ends = [monthrange(day.year, day.month)[1] for day in recent]
        anchor = max(day.day for day in recent)
        if all(day.day == limit for day, limit in zip(recent, month_ends, strict=True)):
            anchor = 31
        if all(day.day == min(anchor, limit) for day, limit in zip(recent, month_ends, strict=True)):
            year, month_index = divmod(end + months, 12)
            month = month_index + 1
            return date(year, month, min(anchor, monthrange(year, month)[1]))

    intervals = [(second - first).days for first, second in zip(dates, dates[1:])]
    estimate = float(intervals[0])
    for interval in intervals[1:]:
        estimate = (estimate + interval) / 2
    return last + timedelta(days=max(1, round(estimate)))


class PurchaseHistory:
    """Persist completed purchases independently of shopping list cleanup."""

    def __init__(self, store: BetterTodoListStore) -> None:
        self._store = store
        self._purchases: dict[str, Purchase] = {}
        self._dismissed: dict[str, str] = {}
        self._loaded = False
        self.suggestions: dict[str, Purchase] = {}

    async def async_refresh(
        self, today: date, completed: dict[str, Purchase], reopened: set[str], pending: set[str],
    ) -> None:
        """Merge the calendar snapshot and calculate which products are due."""
        if not self._loaded:
            content = await self._store.async_load()
            if content:
                data = json.loads(content)
                self._purchases = data["purchases"]
                self._dismissed = data["dismissed"]
            self._loaded = True

        cutoff = (today - timedelta(days=_HISTORY_DAYS)).isoformat()
        purchases = {
            uid: purchase for uid, purchase in (self._purchases | completed).items()
            if uid not in reopened and purchase["day"] >= cutoff
        }
        dismissed = {key: day for key, day in self._dismissed.items() if day >= cutoff}
        if purchases != self._purchases or dismissed != self._dismissed:
            await self._async_save(purchases, dismissed)

        by_product: dict[str, dict[date, Purchase]] = defaultdict(dict)
        for purchase in purchases.values():
            day = date.fromisoformat(purchase["day"])
            if day <= today:
                by_product[purchase["key"]][day] = purchase
        due: list[tuple[date, Purchase]] = []
        for key, days in by_product.items():
            if key in pending or len(days) < 2:
                continue
            dates = sorted(days)
            last = dates[-1]
            next_purchase = _next_purchase_day(*dates)
            if next_purchase is not None and next_purchase <= today and dismissed.get(key, "") < last.isoformat():
                due.append((next_purchase, days[last]))
        due.sort(key=lambda result: (result[0], result[1]["key"]))
        self.suggestions = {
            f"{purchase['key']}:{purchase['day']}": purchase for _, purchase in due
        }

    def habitual_amount(self, key: str) -> tuple[str, str | None] | None:
        """Prefer the most frequent amount seen at least twice; break ties by recency."""
        recent = sorted(
            (purchase for purchase in self._purchases.values() if purchase["key"] == key),
            key=lambda purchase: purchase["day"], reverse=True,
        )
        counts: dict[tuple[Fraction, str], list[Purchase]] = defaultdict(list)
        for purchase in recent:
            try:
                quantity = Fraction((purchase["quantity"] or "").replace(",", ".").replace(" ", ""))
            except (ValueError, ZeroDivisionError):
                continue
            if quantity > 0:
                counts[(quantity, (purchase["unit"] or "").casefold())].append(purchase)
        if counts:
            # Insertion order is newest-first, so max keeps the most recent tie.
            purchases = max(counts.values(), key=len)
            if len(purchases) >= 2:
                latest = purchases[0]
                return latest["quantity"] or "", latest["unit"]
        return None

    async def async_dismiss(self, suggestion_id: str) -> None:
        """Suppress this cycle until there is a newer completed purchase."""
        purchase = self.suggestions[suggestion_id]
        await self._async_save(
            self._purchases, self._dismissed | {purchase["key"]: purchase["day"]},
        )
        del self.suggestions[suggestion_id]

    async def _async_save(
        self, purchases: dict[str, Purchase], dismissed: dict[str, str],
    ) -> None:
        await self._store.async_store(json.dumps({"purchases": purchases, "dismissed": dismissed}))
        self._purchases = purchases
        self._dismissed = dismissed
