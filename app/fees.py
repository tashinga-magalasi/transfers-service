from decimal import ROUND_HALF_UP, Decimal

FEE_RATE = Decimal("0.03")   # 3 %
MIN_FEE = Decimal("2.00")    # USD
CENT = Decimal("0.01")


def calculate_fee(amount) -> Decimal:
    """Fee = 3% of amount, never less than USD 2.00, rounded half-up to whole cents.

    Problems in the original function, all fixed here:
      1. Rate was 0.3 (30%) instead of 0.03 (3%).
      2. `fee == 2` compared instead of assigning, so the minimum was never applied.
      3. round(fee) rounds to whole dollars, not cents.
      4. Floats give inexact money maths; Decimal is exact.
      5. No input checks; bad input now raises ValueError.
    """
    try:
        value = Decimal(str(amount))
    except Exception as exc:
        raise ValueError(f"amount is not a number: {amount!r}") from exc
    if not value.is_finite() or value <= 0:
        raise ValueError("amount must be a positive number")

    fee = max(value * FEE_RATE, MIN_FEE)
    return fee.quantize(CENT, rounding=ROUND_HALF_UP)
