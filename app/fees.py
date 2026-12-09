"""Fee calculation for Wiremit transfers (Task 2).

Business rule
-------------
The fee is 3% of the amount, with a minimum fee of USD 2.00.

The original colleague's version had several bugs::

    def calculate_fee(amount):
        fee = amount * 0.3        # (1) 0.3 is 30%, not 3% -> should be 0.03
        if fee < 2:
            fee == 2              # (2) '==' compares, it does not assign; the
                                  #     minimum fee was never applied
        return round(fee)         # (3) round() to a whole dollar drops the cents
                                  #     (e.g. 100 * 0.03 = 3.00 was fine, but
                                  #     250 * 0.03 = 7.5 would round to 8)
                                  # (4) floats are the wrong type for money

This version fixes all of that and uses Decimal so cents are exact.
"""

from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")      # 3%
MIN_FEE = Decimal("2.00")       # minimum fee in USD
CENTS = Decimal("0.01")         # money is rounded to 2 decimal places


def calculate_fee(amount) -> Decimal:
    """Return the Wiremit fee for a transfer ``amount``.

    Accepts anything Decimal can build from (int, float, str, Decimal) and
    always returns a Decimal rounded to 2 decimal places.

    Examples:
        >>> calculate_fee(10)
        Decimal('2.00')
        >>> calculate_fee(100)
        Decimal('3.00')
        >>> calculate_fee(1000)
        Decimal('30.00')
    """
    # Build a Decimal via str() so float inputs like 66.67 don't bring their
    # binary-float noise into the calculation.
    amount = Decimal(str(amount))

    # 3% of the amount, rounded to the nearest cent (half up).
    fee = (amount * FEE_RATE).quantize(CENTS, rounding=ROUND_HALF_UP)

    # Apply the minimum fee.
    if fee < MIN_FEE:
        fee = MIN_FEE

    return fee
