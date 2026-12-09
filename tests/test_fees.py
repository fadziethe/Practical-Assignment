"""Unit tests for the fee calculation (Task 2)."""

from decimal import Decimal

import pytest

from app.fees import calculate_fee


# The exact cases from the brief.
@pytest.mark.parametrize(
    "amount, expected",
    [
        ("10.00", "2.00"),    # 3% = 0.30 -> below minimum -> 2.00
        ("50.00", "2.00"),    # 3% = 1.50 -> below minimum -> 2.00
        ("66.67", "2.00"),    # 3% = 2.0001 -> rounds to 2.00 (== minimum)
        ("100.00", "3.00"),   # 3% = 3.00
        ("1000.00", "30.00"), # 3% = 30.00
    ],
)
def test_calculate_fee_brief_cases(amount, expected):
    assert calculate_fee(amount) == Decimal(expected)


def test_fee_just_above_minimum():
    # 70 * 0.03 = 2.10, which is above the 2.00 minimum.
    assert calculate_fee("70.00") == Decimal("2.10")


def test_fee_rounds_half_up_to_cents():
    # 83.50 * 0.03 = 2.505 -> rounds to 2.51 (not truncated to 2.50).
    assert calculate_fee("83.50") == Decimal("2.51")


def test_fee_accepts_int_and_float():
    assert calculate_fee(100) == Decimal("3.00")
    assert calculate_fee(66.67) == Decimal("2.00")


def test_fee_always_has_two_decimal_places():
    # The result should always be quantized to cents.
    assert str(calculate_fee(100)) == "3.00"
    assert str(calculate_fee(1000)) == "30.00"
