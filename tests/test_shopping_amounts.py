"""Spoken amounts preserve product names and numeric meaning."""
import pytest

from custom_components.better_todo.shopping_amounts import parse_spoken_amount


@pytest.mark.parametrize(("text", "expected"), [
    ("dos leches", ("leches", "2", "u")),
    ("un queso", ("queso", "1", "u")),
    ("quinientos gramos de queso", ("queso", "500", "g")),
    ("Queso quinientos gramos", ("Queso", "500", "g")),
    ("doscientos cincuenta gramos de aceitunas", ("aceitunas", "250", "g")),
    ("veintidós unidades de huevos", ("huevos", "22", "u")),
    ("treinta y una unidades de huevos", ("huevos", "31", "u")),
    ("dos litros de leche", ("leche", "2", "L")),
    ("leche dos litros", ("leche", "2", "L")),
    ("medio kilo de queso", ("queso", "0.5", "kg")),
    ("un cuarto kilo de queso", ("queso", "0.25", "kg")),
    ("un kilo y medio de queso", ("queso", "1.5", "kg")),
    ("queso un kilo y medio", ("queso", "1.5", "kg")),
    ("uno coma cinco litros de leche", ("leche", "1.5", "L")),
    ("cero coma cero cinco litros de leche", ("leche", "0.05", "L")),
    ("mil quinientos gramos de arroz", ("arroz", "1500", "g")),
    ("500 gramos de queso", ("queso", "500", "g")),
    ("queso 250 gramos", ("queso", "250", "g")),
    ("Uno al día", None),
    ("dos en uno", None),
    ("un cuarto de queso", None),
    ("cero litros de leche", None),
    ("dos litros", None),
    ("dos y tres litros de leche", None),
    ("queso", None),
])
def test_spoken_amounts(text, expected):
    assert parse_spoken_amount(text) == expected
