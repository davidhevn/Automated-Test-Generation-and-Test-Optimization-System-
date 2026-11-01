"""Shared exception hierarchy of the OrderBooker SUT (docs/CONTRACTS.md section 4.8)."""

from __future__ import annotations


class OrderBookerError(Exception):
    """Base class of every business-rule error raised by the SUT."""


class InvalidQuantityError(OrderBookerError):
    """Quantity outside the valid range 1..100."""


class InvalidSubtotalError(OrderBookerError):
    """Subtotal outside the valid range 0.01..10000.00."""


class OutOfStockError(OrderBookerError):
    """Requested quantity exceeds available stock (stock may never become negative)."""


class EmptyCartError(OrderBookerError):
    """Checkout attempted with an empty cart."""


class AccountLockedError(OrderBookerError):
    """Account is locked after 5 consecutive failed logins."""


class InvalidCredentialsError(OrderBookerError):
    """Unknown e-mail or wrong password."""


class RefundNotAllowedError(OrderBookerError):
    """Refund outside the 30-day window or above the amount paid."""
