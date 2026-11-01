"""Fault injection switchboard for the OrderBooker SUT (docs/CONTRACTS.md section 4.5).

Usage inside the SUT::

    if faults.is_active("F01"):
        ...  # deliberately wrong behaviour

``FAULTS="F01,F05"`` in the environment activates faults; empty means the golden (correct) SUT.
"""

from __future__ import annotations

import os

FAULT_IDS: tuple[str, ...] = tuple(f"F{i:02d}" for i in range(1, 21))


def _normalise(raw: str) -> str:
    return raw.strip().upper().replace("-", "")


def active_faults() -> frozenset[str]:
    """Return the currently enabled fault IDs (read from ``FAULTS`` on every call)."""
    ids = {_normalise(p) for p in os.environ.get("FAULTS", "").split(",")}
    ids.discard("")
    unknown = sorted(ids - set(FAULT_IDS))
    if unknown:
        raise ValueError(f"Unknown fault id(s) in FAULTS: {', '.join(unknown)}")
    return frozenset(ids)


def is_active(fault_id: str) -> bool:
    """Return True if ``fault_id`` (``F01`` / ``F-01``) is currently enabled."""
    fid = _normalise(fault_id)
    if fid not in FAULT_IDS:
        raise ValueError(f"Unknown fault id: {fault_id}")
    return fid in active_faults()
