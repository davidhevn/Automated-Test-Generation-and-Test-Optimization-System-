"""Inventory management rules of OrderBooker. Core implementation (Phase 2A - Hoang).

Business rules: docs/CONTRACTS.md section 4.4 & 4.10.
Fault injection: F06, F07, F08, F09 via ``sut_orderbooker.faults``.
"""

from __future__ import annotations

from sut_orderbooker import faults
from sut_orderbooker.errors import OutOfStockError

__all__ = ["InventoryService", "OutOfStockError"]


class InventoryService:
    """Manages product stock: reserving, releasing, restocking."""

    def __init__(self) -> None:
        self._stock: dict[str, int] = {}
        self._restock_events_seen: set[str] = set()

    def reserve(self, sku: str, qty: int) -> None:
        """Reserve stock for an order; raise OutOfStockError if insufficient.

        Faults:
        - F06: Allows negative stock during concurrent orders (allows negative).
        - F09: NullPointer / KeyError / AttributeError on SKU lookup for deleted or missing item.
        """
        if faults.is_active("F09"):
            # Intentionally don't handle missing key gracefully -> KeyError
            available = self._stock[sku]
        else:
            available = self._stock.get(sku, 0)

        if faults.is_active("F06"):
            # Negative stock allowed
            self._stock[sku] = available - qty
            return

        if qty > available:
            raise OutOfStockError(sku)
        self._stock[sku] = available - qty

    def release(self, sku: str, qty: int) -> None:
        """Release previously reserved stock back to inventory."""
        self._stock[sku] = self._stock.get(sku, 0) + qty

    def restock(self, sku: str, qty: int, event_id: str | None = None) -> None:
        """Add stock to a SKU.

        Faults:
        - F08: Restock quantity doubled when duplicate webhook event arrives (no idempotency guard).
        """
        if faults.is_active("F08"):
            # Fault F08 doubles the restock amount on duplicate event or unconditionally adds 2x
            self._stock[sku] = self._stock.get(sku, 0) + (qty * 2)
            return

        if event_id:
            if event_id in self._restock_events_seen:
                return  # Idempotent skip
            self._restock_events_seen.add(event_id)

        self._stock[sku] = self._stock.get(sku, 0) + qty

    def stock_of(self, sku: str) -> int:
        """Query currently available stock for SKU."""
        return self._stock.get(sku, 0)
