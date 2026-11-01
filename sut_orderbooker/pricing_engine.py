"""Pricing rules of OrderBooker. STUB (Phase 1) - business logic is implemented in Phase 2.

Business rules: docs/CONTRACTS.md section 4.4. Faults are injected via ``sut_orderbooker.faults``.
"""

from __future__ import annotations

from dataclasses import dataclass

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


@dataclass
class OrderPrice:
    subtotal: float
    discount_rate: float
    discount_amount: float
    tax: float
    shipping: float
    total: float


def validate_quantity(qty: int) -> int:
    """Valid range 1..100, otherwise raise ``InvalidQuantityError``."""
    raise NotImplementedError("Phase 2")


def validate_subtotal(subtotal: float) -> float:
    """Valid range 0.01..10000.00, otherwise raise ``InvalidSubtotalError``."""
    raise NotImplementedError("Phase 2")


def calculate_discount(tier: str, coupon: str, is_flash_sale: bool) -> float:
    """``max(tier_rate, coupon_rate) + 0.15 if flash sale``, capped at 0.30."""
    raise NotImplementedError("Phase 2")


def calculate_tax(amount: float) -> float:
    """8.25 % tax rounded half-up to 2 decimals."""
    raise NotImplementedError("Phase 2")


def calculate_shipping(tier: str, subtotal: float) -> float:
    """Fee 9.99; GOLD free from 100.00, other tiers free from 200.00."""
    raise NotImplementedError("Phase 2")


def price_order(
    unit_price: float, qty: int, tier: str, coupon: str, is_flash_sale: bool
) -> OrderPrice:
    """Full price breakdown of an order."""
    raise NotImplementedError("Phase 2")
