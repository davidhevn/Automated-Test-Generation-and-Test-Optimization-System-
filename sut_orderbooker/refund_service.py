"""Refund processing and inventory restocking for OrderBooker.
Core implementation (Phase 2A - Hoang).

Business rules: docs/CONTRACTS.md section 4.4 & 4.10.
Fault injection: F17, F18, F19, F20 via ``sut_orderbooker.faults``.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sut_orderbooker import faults
from sut_orderbooker.checkout_controller import CheckoutController
from sut_orderbooker.errors import RefundNotAllowedError
from sut_orderbooker.inventory_service import InventoryService

__all__ = ["RefundNotAllowedError", "RefundService"]


class RefundService:
    """Handles order refunds within 30 days, restocking items and writing audit logs."""

    WINDOW = timedelta(days=30)

    def __init__(
        self,
        checkout: CheckoutController | None = None,
        inventory: InventoryService | None = None,
        clock: Any = datetime.now,
    ) -> None:
        self.checkout = checkout if checkout is not None else CheckoutController()
        self.inventory = inventory if inventory is not None else self.checkout.inventory
        self.clock = clock
        self.audit_log: list[dict[str, Any]] = []

    def refund(self, order_id: str, amount: float, admin_id: str) -> dict[str, Any]:
        """Process refund for order_id.

        Faults:
        - F17: Partial refund exceeds original paid amount when coupon applied (fails amount check).
        - F18: Admin refund fails to increment inventory stock count (skips restock).
        - F19: Refund audit log omits administrator user ID on cancel.
        - F20: Boundary error rejects refund on exact 30th day (`< 30` instead of `<= 30`).
        """
        order = self.checkout.orders.get(order_id)
        if order is None or order.get("status") != "PAID":
            raise RefundNotAllowedError(order_id)

        elapsed = self.clock() - order["paid_at"]

        # Fault F20: Boundary error on 30th day (rejects elapsed >= 30 days instead of > 30 days)
        if faults.is_active("F20"):
            if elapsed >= self.WINDOW:
                raise RefundNotAllowedError(order_id)
        else:
            if elapsed > self.WINDOW:
                raise RefundNotAllowedError(order_id)

        # Fault F17: Skips max amount validation, allowing refund > paid
        if not faults.is_active("F17"):
            if amount > order["total"]:
                raise RefundNotAllowedError(order_id)

        # Restock inventory
        if not faults.is_active("F18"):
            for sku, qty in order.get("items", []):
                self.inventory.restock(sku, qty)

        order["status"] = "REFUNDED"

        # Fault F19: Omit admin_id in audit log
        log_admin = None if faults.is_active("F19") else admin_id

        entry = {
            "order_id": order_id,
            "amount": amount,
            "admin_id": log_admin,
            "refunded_at": self.clock(),
        }
        self.audit_log.append(entry)
        return entry
