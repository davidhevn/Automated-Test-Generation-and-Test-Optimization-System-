"""Inventory service. STUB (Phase 1) - implemented in Phase 2.

Rules: stock may never become negative; a failed ``reserve`` must roll back.
"""

from __future__ import annotations

from sut_orderbooker.errors import OutOfStockError

__all__ = ["InventoryService", "OutOfStockError"]


class InventoryService:
    def reserve(self, sku: str, qty: int) -> None:
        raise NotImplementedError("Phase 2")

    def release(self, sku: str, qty: int) -> None:
        raise NotImplementedError("Phase 2")

    def restock(self, sku: str, qty: int) -> None:
        raise NotImplementedError("Phase 2")

    def stock_of(self, sku: str) -> int:
        raise NotImplementedError("Phase 2")
