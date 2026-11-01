from __future__ import annotations

import pytest

from sut_orderbooker import faults


def test_no_fault_active_by_default():
    assert faults.active_faults() == frozenset()
    assert not any(faults.is_active(f) for f in faults.FAULT_IDS)


def test_fault_ids_are_f01_to_f20():
    assert faults.FAULT_IDS == tuple(f"F{i:02d}" for i in range(1, 21))


def test_is_active_reads_environment_each_call(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("FAULTS", "F01,F05")
    assert faults.is_active("F01") and faults.is_active("F05")
    assert not faults.is_active("F02")
    monkeypatch.setenv("FAULTS", "F02")
    assert faults.is_active("F02") and not faults.is_active("F01")


@pytest.mark.parametrize("raw", ["F-01", "f01", " F01 ", "f-01"])
def test_fault_id_normalisation(monkeypatch: pytest.MonkeyPatch, raw: str):
    monkeypatch.setenv("FAULTS", raw)
    assert faults.is_active("F01")
    assert faults.is_active("F-01")


def test_unknown_fault_in_query_is_rejected():
    with pytest.raises(ValueError, match="F99"):
        faults.is_active("F99")


def test_unknown_fault_in_environment_is_rejected(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("FAULTS", "F01,F99")
    with pytest.raises(ValueError, match="F99"):
        faults.active_faults()
