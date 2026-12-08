from decimal import Decimal

import pytest

from app.fees import calculate_fee


@pytest.mark.parametrize(
    "amount, expected",
    [
        ("10.00", "2.00"),     # 0.30 -> minimum applies
        ("50.00", "2.00"),     # 1.50 -> minimum applies
        ("66.67", "2.00"),     # 2.0001 -> 2.00
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
        ("66.66", "2.00"),     # 1.9998 -> minimum applies
        ("70.00", "2.10"),     # just above the minimum
        ("100.50", "3.02"),    # 3.015 rounds half-up to 3.02
        (66.67, "2.00"),       # floats are accepted too
        (100, "3.00"),         # ints too
    ],
)
def test_expected_fees(amount, expected):
    assert calculate_fee(amount) == Decimal(expected)


def test_fee_is_two_decimal_places():
    assert calculate_fee("123.45").as_tuple().exponent == -2


@pytest.mark.parametrize("bad", [0, -5, "abc", None, float("nan"), float("inf")])
def test_invalid_amounts_raise(bad):
    with pytest.raises(ValueError):
        calculate_fee(bad)
