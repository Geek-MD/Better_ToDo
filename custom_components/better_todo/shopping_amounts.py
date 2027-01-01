"""Conservative parsing of Spanish spoken shopping amounts."""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import re
import unicodedata


def _fold(value: str) -> str:
    return "".join(char for char in unicodedata.normalize("NFKD", value.casefold())
                   if not unicodedata.combining(char))


_SMALL = dict(zip(
    "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince "
    "dieciseis diecisiete dieciocho diecinueve veinte veintiuno veintidos veintitres veinticuatro "
    "veinticinco veintiseis veintisiete veintiocho veintinueve".split(), range(30), strict=True,
))
_SMALL.update({"un": 1, "una": 1, "veintiun": 21, "veintiuna": 21})
_TENS = dict(zip("treinta cuarenta cincuenta sesenta setenta ochenta noventa".split(), range(30, 100, 10), strict=True))
_HUNDREDS = {"cien": 100, "ciento": 100, "doscientos": 200, "trescientos": 300,
             "cuatrocientos": 400, "quinientos": 500, "seiscientos": 600,
             "setecientos": 700, "ochocientos": 800, "novecientos": 900}
_HUNDREDS.update({word[:-2] + "as": value for word, value in list(_HUNDREDS.items()) if word.endswith("os")})
_UNITS = {"g": "g", "gr": "g", "gramo": "g", "gramos": "g", "kg": "kg", "kilo": "kg",
          "kilos": "kg", "kilogramo": "kg", "kilogramos": "kg", "l": "L", "litro": "L",
          "litros": "L", "ml": "mL", "mililitro": "mL", "mililitros": "mL",
          "u": "u", "unidad": "u", "unidades": "u", "oz": "oz", "onza": "oz", "onzas": "oz",
          "lb": "lb", "libra": "lb", "libras": "lb"}


def _integer(words: list[str]) -> int | None:
    if not words:
        return None
    if len(words) == 1:
        word = words[0]
        if word.isdecimal():
            return int(word) if len(word) <= 6 else None
        return _SMALL.get(word, _TENS.get(word, _HUNDREDS.get(word, 1000 if word == "mil" else None)))
    if "mil" in words:
        index = words.index("mil")
        left = _integer(words[:index]) if index else 1
        right = _integer(words[index + 1:]) if index < len(words) - 1 else 0
        if left is not None and right is not None and 0 < left < 1000 and 0 <= right < 1000:
            return left * 1000 + right
        return None
    if words[0] in _HUNDREDS and words[0] != "cien":
        rest = _integer(words[1:])
        return _HUNDREDS[words[0]] + rest if rest is not None and 0 < rest < 100 else None
    if len(words) == 3 and words[0] in _TENS and words[1] == "y":
        rest = _SMALL.get(words[2], 0)
        return _TENS[words[0]] + rest if 0 < rest < 10 else None
    return None


def _number(words: list[str]) -> Fraction | None:
    if words in (["medio"], ["media"]):
        return Fraction(1, 2)
    if words == ["un", "cuarto"]:
        return Fraction(1, 4)
    if words == ["tres", "cuartos"]:
        return Fraction(3, 4)
    if len(words) > 2 and words[-2] == "y" and words[-1] in {"medio", "media"}:
        whole = _integer(words[:-2])
        return Fraction(whole) + Fraction(1, 2) if whole is not None else None
    if len(words) == 1 and re.fullmatch(r"\d{1,6}(?:[.,]\d+)?", words[0]):
        return Fraction(words[0].replace(",", "."))
    separators = [index for index, word in enumerate(words) if word in {"coma", "punto"}]
    if len(separators) == 1:
        index = separators[0]
        whole = _integer(words[:index])
        decimal_words = words[index + 1:]
        if whole is None or not decimal_words:
            return None
        if all(word in _SMALL and _SMALL[word] < 10 for word in decimal_words):
            digits = "".join(str(_SMALL[word]) for word in decimal_words)
        else:
            decimal = _integer(decimal_words)
            if decimal is None or decimal >= 100:
                return None
            digits = str(decimal)
        return Fraction(whole) + Fraction(int(digits), 10 ** len(digits))
    whole = _integer(words)
    return Fraction(whole) if whole is not None else None


def parse_spoken_amount(summary: str) -> tuple[str, str, str] | None:
    """Return (product, numeric quantity, unit) only for an explicit amount phrase."""
    original = summary.split()
    words = [_fold(word) for word in original]

    def result(product: list[str], amount: Fraction | None, unit: str) -> tuple[str, str, str] | None:
        if not product or amount is None or amount <= 0 or amount > 999999:
            return None
        first = _fold(product[0])
        if first in {"a", "al", "de", "en", "por", "cada", "y", "coma", "punto",
                     "medio", "media", "cuarto", "cuartos", "millon", "millones", "mil"}:
            return None
        if first in _UNITS or first in _SMALL or first in _TENS or first in _HUNDREDS:
            return None
        quantity = format(Decimal(amount.numerator) / Decimal(amount.denominator), "f")
        if "." in quantity:
            quantity = quantity.rstrip("0").rstrip(".")
        return " ".join(product), quantity, unit

    for index, word in enumerate(words):
        if word not in _UNITS:
            continue
        amount = _number(words[:index])
        end = index + 1
        if words[end:end + 2] in (["y", "medio"], ["y", "media"]):
            amount = amount + Fraction(1, 2) if amount is not None else None
            end += 2
        if words[end:end + 1] == ["de"]:
            end += 1
        if parsed := result(original[end:], amount, _UNITS[word]):
            return parsed
        # Product followed by its amount, e.g. "queso quinientos gramos".
        if end == len(words):
            for start in range(1, index):
                amount = _number(words[start:index])
                if words[index + 1:] in (["y", "medio"], ["y", "media"]):
                    amount = amount + Fraction(1, 2) if amount is not None else None
                if parsed := result(original[:start], amount, _UNITS[word]):
                    return parsed
    # Unitless counts are restricted to a leading integer. Keep "Uno al día" intact.
    for end in range(min(8, len(words) - 1), 0, -1):
        if words[:end] == ["uno"]:
            continue
        count = _integer(words[:end])
        if parsed := result(original[end:], Fraction(count) if count is not None else None, "u"):
            return parsed
    return None
