"""Authentication and customer management for OrderBooker. Core implementation (Phase 2A - Hoang).

Business rules: docs/CONTRACTS.md section 4.4 & 4.10.
Fault injection: F14, F15, F16 via ``sut_orderbooker.faults``.
"""

from __future__ import annotations

import secrets

from sut_orderbooker import faults
from sut_orderbooker.errors import AccountLockedError, InvalidCredentialsError

__all__ = ["AccountLockedError", "AuthService", "InvalidCredentialsError"]


class AuthService:
    """Manages customer registration, login credentials, and lockout after 5 failures."""

    MAX_FAILURES = 5

    def __init__(self) -> None:
        self._users: dict[str, dict] = {}
        self._active_sessions: dict[str, str] = {}  # token -> email

    def register(self, email: str, password: str) -> None:
        """Register a user with email and password. Email is case-insensitive.

        Faults:
        - F16: Case-sensitive email check allows duplicate user registration with differing cases.
        """
        key = email.strip() if faults.is_active("F16") else email.strip().lower()
        if key in self._users:
            raise ValueError(f"User already exists: {email}")

        self._users[key] = {
            "password": password,
            "failures": 0,
            "locked": False,
        }

    def login(self, email: str, password: str) -> str:
        """Authenticate user; raise InvalidCredentialsError or AccountLockedError.

        Locks account on the 5th consecutive failure.
        Faults:
        - F14: Account lockout triggers on 6th failed attempt instead of 5th.
        """
        key = email.strip() if faults.is_active("F16") else email.strip().lower()
        user = self._users.get(key)
        if user is None:
            raise InvalidCredentialsError(email)

        if user["locked"]:
            raise AccountLockedError(email)

        lockout_limit = 6 if faults.is_active("F14") else self.MAX_FAILURES

        if password != user["password"]:
            user["failures"] += 1
            if user["failures"] >= lockout_limit:
                user["locked"] = True
                raise AccountLockedError(email)
            raise InvalidCredentialsError(email)

        # Success: reset failures and issue session token
        user["failures"] = 0
        token = secrets.token_hex(16)
        self._active_sessions[token] = key
        return token

    def reset_password(self, email: str, new_password: str) -> None:
        """Reset password for a user.

        Faults:
        - F15: Session JWT/token remains valid after password reset (fails to revoke session).
        """
        key = email.strip() if faults.is_active("F16") else email.strip().lower()
        user = self._users.get(key)
        if user is None:
            raise InvalidCredentialsError(email)

        user["password"] = new_password
        user["failures"] = 0
        user["locked"] = False

        if faults.is_active("F15"):
            # Do not revoke existing sessions
            return

        # Revoke all active sessions for this user
        tokens_to_revoke = [tok for tok, em in self._active_sessions.items() if em == key]
        for tok in tokens_to_revoke:
            self._active_sessions.pop(tok, None)

    def validate_session(self, token: str) -> bool:
        """Check if session token is currently valid."""
        return token in self._active_sessions
