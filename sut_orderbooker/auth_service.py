"""Authentication. STUB (Phase 1) - implemented in Phase 2.

Rules: account is locked on the 5th consecutive failed login; e-mail is case-insensitive.
"""

from __future__ import annotations

from typing import Any

from sut_orderbooker.errors import AccountLockedError, InvalidCredentialsError

__all__ = ["AccountLockedError", "AuthService", "InvalidCredentialsError"]


class AuthService:
    def login(self, email: str, password: str) -> Any:
        raise NotImplementedError("Phase 2")

    def register(self, email: str, password: str) -> Any:
        raise NotImplementedError("Phase 2")
