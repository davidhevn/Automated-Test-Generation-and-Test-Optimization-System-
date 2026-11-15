"""Pricing rules of OrderBooker. Core implementation (Phase 2A - Hoang).

Business rules: docs/CONTRACTS.md section 4.4 & 4.10.
Fault injection: F01, F02, F03, F04, F05 via ``sut_orderbooker.faults``.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sut_orderbooker import faults
from sut_orderbooker.errors import InvalidQuantityError, InvalidSubtotalError

__all__ = [
    "COUPONS",
    "TIERS",
    "InvalidQuantityError",
    "InvalidSubtotalError",
    "OrderPrice",
    "calculate_discount",
    "calculate_shipping",
    "calculate_tax",
    "price_order",
    "validate_quantity",
    "validate_subtotal",
]

TIERS = ("STANDARD", "SILVER", "GOLD")
COUPONS = ("NONE", "WELCOME10", "VIP20")

TIER_RATES = {
    "STANDARD": 0.0,
    "SILVER": 0.05,
    "GOLD": 0.10,
}


@dataclass
class OrderPrice:
    subtotal: float
    discount_rate: float
    discount_amount: float
    tax: float
    shipping: float
    total: float


def _money(val: float | Decimal) -> float:
    return float(Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def validate_quantity(qty: int) -> int:
    """Valid range 1..100, otherwise raise ``InvalidQuantityError``.

    Faults:
    - F01: Off-by-one upper boundary: allows qty < 100 instead of <= 100 (rejects 100).
    - F02: Missing lower boundary guard: allows qty = 0 free order.
    """
    if faults.is_active("F01"):
        if qty < 1 or qty >= 100:
            raise InvalidQuantityError(qty)
        return qty

    if faults.is_active("F02"):
        if qty < 0 or qty > 100:
            raise InvalidQuantityError(qty)
        return qty

    if not 1 <= qty <= 100:
        raise InvalidQuantityError(qty)
    return qty


def validate_subtotal(subtotal: float) -> float:
    """Valid range 0.01..10000.00, otherwise raise ``InvalidSubtotalError``."""
    if not 0.01 <= subtotal <= 10000.0:
        raise InvalidSubtotalError(subtotal)
    return subtotal


def calculate_discount(tier: str, coupon: str, is_flash_sale: bool) -> float:
    """``max(tier_rate, coupon_rate) + (0.15 if flash sale)``, capped at 0.30.

    - tier: STANDARD 0, SILVER 0.05, GOLD 0.10
    - coupon: NONE 0, WELCOME10 0.10, VIP20 0.20 (only GOLD, other tiers -> 0.0)

    Faults:
    - F03: Discount stacking exceeds 30% cap (uncapped).
    - F05: Expired / invalid coupon edge fault: allows VIP20 for all tiers or unverified.
    """
    tier_rate = TIER_RATES.get(tier, 0.0)

    if faults.is_active("F05"):
        coupon_rate = {"NONE": 0.0, "WELCOME10": 0.10, "VIP20": 0.20}.get(coupon, 0.0)
    else:
        coupon_rate = {
            "NONE": 0.0,
            "WELCOME10": 0.10,
            "VIP20": 0.20 if tier == "GOLD" else 0.0,
        }.get(coupon, 0.0)

    base = max(tier_rate, coupon_rate)
    flash = 0.15 if is_flash_sale else 0.0
    combined = base + flash

    if faults.is_active("F03"):
        return round(combined, 2)  # Missing cap at 0.30

    return round(min(combined, 0.30), 2)


def calculate_tax(amount: float) -> float:
    """8.25 % tax rounded half-up to 2 decimals.

    Faults:
    - F04: Floating-point rounding error on 8.25% calculation (truncates instead of round half-up).
    """
    if faults.is_active("F04"):
        # Intentionally introduce floating point truncation / drift
        return float(int(amount * 0.0825 * 100) / 100.0)

    return _money(Decimal(str(amount)) * Decimal("0.0825"))


def calculate_shipping(tier: str, subtotal: float) -> float:
    """Fee 9.99; GOLD free from 100.00, other tiers free from 200.00.

    (Fault F10 is injected in checkout_controller / shipping threshold for GOLD).
    """
    free_from = 100.0 if tier == "GOLD" else 200.0
    return 0.0 if subtotal >= free_from else 9.99


def price_order(
    unit_price: float, qty: int, tier: str, coupon: str, is_flash_sale: bool
) -> OrderPrice:
    """Full price breakdown of an order."""
    validate_quantity(qty)
    subtotal = validate_subtotal(_money(unit_price * qty))
    discount_rate = calculate_discount(tier, coupon, is_flash_sale)
    discount_amount = _money(subtotal * discount_rate)
    taxable_amount = _money(subtotal - discount_amount)
    tax = calculate_tax(taxable_amount)
    shipping = calculate_shipping(tier, subtotal)
    total = _money(subtotal - discount_amount + tax + shipping)
    return OrderPrice(
        subtotal=subtotal,
        discount_rate=discount_rate,
        discount_amount=discount_amount,
        tax=tax,
        shipping=shipping,
        total=total,
    )
