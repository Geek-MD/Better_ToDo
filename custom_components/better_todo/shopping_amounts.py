"""Conservative parsing of Spanish and English spoken shopping amounts."""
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
_EN_SMALL = dict(zip(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen".split(), range(20), strict=True,
))
_EN_SMALL.update({"a": 1, "an": 1})
_EN_TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10), strict=True))
_UNITS = {"g": "g", "gr": "g", "gramo": "g", "gramos": "g", "kg": "kg", "kilo": "kg",
          "kilos": "kg", "kilogramo": "kg", "kilogramos": "kg", "l": "L", "litro": "L",
          "litros": "L", "ml": "mL", "mililitro": "mL", "mililitros": "mL",
          "u": "u", "unidad": "u", "unidades": "u", "oz": "oz", "onza": "oz", "onzas": "oz",
          "lb": "lb", "libra": "lb", "libras": "lb"}
_UNITS.update({
    "gram": "g", "grams": "g", "gramme": "g", "grammes": "g", "kilogram": "kg", "kilograms": "kg",
    "liter": "L", "liters": "L", "litre": "L", "litres": "L",
    "milliliter": "mL", "milliliters": "mL", "millilitre": "mL", "millilitres": "mL",
    "unit": "u", "units": "u", "ounce": "oz", "ounces": "oz", "pound": "lb", "pounds": "lb",
    "lbs": "lb", "stone": "st", "stones": "st", "st": "st",
    "fluid ounce": "fl oz", "fluid ounces": "fl oz", "fl oz": "fl oz", "fl. oz.": "fl oz", "floz": "fl oz",
    "onza fluida": "fl oz", "onzas fluidas": "fl oz", "onza liquida": "fl oz", "onzas liquidas": "fl oz",
    "pint": "pt", "pints": "pt", "pt": "pt", "pts": "pt", "pinta": "pt", "pintas": "pt",
    "quart": "qt", "quarts": "qt", "qt": "qt", "qts": "qt", "cuarto de galon": "qt", "cuartos de galon": "qt",
    "gallon": "gal", "gallons": "gal", "gal": "gal", "gals": "gal", "galon": "gal", "galones": "gal",
    "inch": "in", "inches": "in", "in": "in", "pulgada": "in", "pulgadas": "in",
    "foot": "ft", "feet": "ft", "ft": "ft", "pie": "ft", "pies": "ft",
    "yard": "yd", "yards": "yd", "yd": "yd", "yds": "yd", "yarda": "yd", "yardas": "yd",
})
for _alias, _unit in list(_UNITS.items()):
    if _unit in {"fl oz", "pt", "qt", "gal"}:
        for _prefix, _system in {"us": "US", "u.s.": "US", "american": "US",
                                  "imperial": "imp", "imp": "imp", "uk": "imp", "british": "imp"}.items():
            _UNITS[f"{_prefix} {_alias}"] = f"{_system} {_unit}"
        for _suffix, _system in {"imperial": "imp", "imperiales": "imp",
                                  "estadounidense": "US", "estadounidenses": "US"}.items():
            _UNITS[f"{_alias} {_suffix}"] = f"{_system} {_unit}"
_UNIT_PHRASES = sorted(((tuple(alias.split()), unit) for alias, unit in _UNITS.items()),
                       key=lambda entry: len(entry[0]), reverse=True)
_FRACTIONS = {
    ("medio",): Fraction(1, 2), ("media",): Fraction(1, 2), ("un", "cuarto"): Fraction(1, 4),
    ("tres", "cuartos"): Fraction(3, 4), ("half",): Fraction(1, 2), ("a", "half"): Fraction(1, 2),
    ("one", "half"): Fraction(1, 2), ("half", "a"): Fraction(1, 2),
    ("quarter",): Fraction(1, 4), ("a", "quarter"): Fraction(1, 4), ("one", "quarter"): Fraction(1, 4),
    ("three", "quarters"): Fraction(3, 4),
}


def _spanish_integer(words: list[str]) -> int | None:
    if not words:
        return None
    if len(words) == 1:
        word = words[0]
        if word.isdecimal():
            return int(word) if len(word) <= 6 else None
        return _SMALL.get(word, _TENS.get(word, _HUNDREDS.get(word, 1000 if word == "mil" else None)))
    if "mil" in words:
        index = words.index("mil")
        left = _spanish_integer(words[:index]) if index else 1
        right = _spanish_integer(words[index + 1:]) if index < len(words) - 1 else 0
        if left is not None and right is not None and 0 < left < 1000 and 0 <= right < 1000:
            return left * 1000 + right
        return None
    if words[0] in _HUNDREDS and words[0] != "cien":
        rest = _spanish_integer(words[1:])
        return _HUNDREDS[words[0]] + rest if rest is not None and 0 < rest < 100 else None
    if len(words) == 3 and words[0] in _TENS and words[1] == "y":
        rest = _SMALL.get(words[2], 0)
        return _TENS[words[0]] + rest if 0 < rest < 10 else None
    return None


def _english_integer(words: list[str]) -> int | None:
    if not words or any(not word for word in words):
        return None
    if len(words) == 1:
        if words == ["dozen"]:
            return 12
        return _EN_SMALL.get(words[0], _EN_TENS.get(words[0]))
    if words[-1] == "dozen":
        count = _english_integer(words[:-1])
        return count * 12 if count is not None and 0 < count < 1000 else None
    if words.count("thousand") == 1:
        index = words.index("thousand")
        left = _english_integer(words[:index])
        tail = words[index + 1:]
        if tail[:1] == ["and"]:
            tail = tail[1:]
            if not tail:
                return None
        right = _english_integer(tail) if tail else 0
        if left is not None and right is not None and 0 < left < 1000 and 0 <= right < 1000:
            return left * 1000 + right
        return None
    if len(words) >= 2 and words[1] == "hundred":
        left = _EN_SMALL.get(words[0], 0)
        tail = words[2:]
        if tail[:1] == ["and"]:
            tail = tail[1:]
            if not tail:
                return None
        right = _english_integer(tail) if tail else 0
        return left * 100 + right if 0 < left < 10 and right is not None and 0 <= right < 100 else None
    if len(words) == 2 and words[0] in _EN_TENS:
        rest = _EN_SMALL.get(words[1], 0)
        return _EN_TENS[words[0]] + rest if 0 < rest < 10 else None
    return None


def _integer(words: list[str]) -> int | None:
    if words in (["half", "a", "dozen"], ["half", "dozen"]):
        return 6
    spanish = _spanish_integer(words)
    return spanish if spanish is not None else _english_integer([
        part for word in words for part in word.split("-")
    ])


def _number(words: list[str]) -> Fraction | None:
    words = [part for word in words for part in word.split("-")]
    if tuple(words) in _FRACTIONS:
        return _FRACTIONS[tuple(words)]
    for index, word in enumerate(words):
        if word in {"y", "and"} and tuple(words[index + 1:]) in _FRACTIONS:
            whole = _integer(words[:index])
            return Fraction(whole) + _FRACTIONS[tuple(words[index + 1:])] if whole is not None else None
    if len(words) == 1 and re.fullmatch(r"\d{1,6}(?:[.,]\d+|/\d{1,6})?", words[0]):
        try:
            return Fraction(words[0].replace(",", "."))
        except ZeroDivisionError:
            return None
    if len(words) == 2 and words[0].isdecimal() and len(words[0]) <= 6 and re.fullmatch(r"\d{1,6}/\d{1,6}", words[1]):
        try:
            fraction = Fraction(words[1])
        except ZeroDivisionError:
            return None
        return Fraction(int(words[0])) + fraction if 0 < fraction < 1 else None
    separators = [index for index, word in enumerate(words) if word in {"coma", "punto", "point"}]
    if len(separators) == 1:
        index = separators[0]
        whole = _integer(words[:index])
        decimal_words = words[index + 1:]
        if whole is None or not decimal_words:
            return None
        digit_values = [_SMALL.get(word, _EN_SMALL.get(word)) for word in decimal_words]
        if all(value is not None and value < 10 for value in digit_values):
            digits = "".join(str(value) for value in digit_values)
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
                     "medio", "media", "cuarto", "cuartos", "millon", "millones", "mil",
                     "of", "in", "per", "and", "point", "half", "quarter", "quarters", "hundred", "thousand"}:
            return None
        if first in {"million", "millions", "billion", "billions", "dozen"}:
            return None
        product_words = tuple(_fold(word) for word in product)
        if any(product_words[:len(phrase)] == phrase for phrase, _ in _UNIT_PHRASES):
            return None
        if first in _SMALL or first in _TENS or first in _HUNDREDS or first in _EN_SMALL or first in _EN_TENS:
            return None
        quantity = format(Decimal(amount.numerator) / Decimal(amount.denominator), "f")
        if "." in quantity:
            quantity = quantity.rstrip("0").rstrip(".")
        return " ".join(product), quantity, unit

    for index in range(len(words)):
        matched = next(((phrase, unit) for phrase, unit in _UNIT_PHRASES
                        if tuple(words[index:index + len(phrase)]) == phrase), None)
        if matched is None:
            continue
        phrase, unit = matched
        amount = _number(words[:index])
        end = index + len(phrase)
        extra = Fraction(0)
        if words[end:end + 1] in (["y"], ["and"]):
            for length in (3, 2, 1):
                fraction_words = tuple(words[end + 1:end + 1 + length])
                if len(fraction_words) == length and fraction_words in _FRACTIONS:
                    extra = _FRACTIONS[fraction_words]
                    end += length + 1
                    break
        amount = amount + extra if amount is not None else None
        if words[end:end + 1] in (["de"], ["of"]):
            end += 1
        if parsed := result(original[end:], amount, unit):
            return parsed
        # Product followed by its amount, e.g. "queso quinientos gramos".
        if end == len(words):
            for start in range(1, index):
                amount = _number(words[start:index])
                amount = amount + extra if amount is not None else None
                if parsed := result(original[:start], amount, unit):
                    return parsed
    # Unitless counts are restricted to a leading integer. Keep "Uno al día" intact.
    for end in range(min(12, len(words) - 1), 0, -1):
        if words[:end] == ["uno"]:
            continue
        count = _integer(words[:end])
        if parsed := result(original[end:], Fraction(count) if count is not None else None, "u"):
            return parsed
    return None
