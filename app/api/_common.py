"""Helpers shared by API routers."""

from __future__ import annotations

from typing import NoReturn

from fastapi import HTTPException


def not_implemented(phase: str) -> NoReturn:
    """Raise HTTP 501 naming the phase that will implement the endpoint."""
    raise HTTPException(status_code=501, detail=f"Not implemented yet - planned in Phase {phase}")
