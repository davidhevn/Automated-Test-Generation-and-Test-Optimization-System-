"""Refunds. STUB (Phase 1) - implemented in Phase 2.

Rules: allowed within 30 days (day 30 still valid); amount <= amount paid;
audit log keeps `admin_id`.
"""

from __future__ import annotations

from typing import Any

from sut_orderbooker.errors import RefundNotAllowedError

__all__ = ["RefundNotAllowedError", "RefundService"]


class RefundService:
    def refund(self, order_id: str, amount: float, admin_id: str) -> Any:
        raise NotImplementedError("Phase 2")
