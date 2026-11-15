"""Phase 3 - EP / 6-point BVA / Decision Table generator and the pytest file writer."""

from __future__ import annotations

import subprocess
import sys
import textwrap
from collections import Counter
from pathlib import Path

import pytest

from app.engine.combinatorial_gen import (
    CombinatorialTestGenerator,
    DecisionTableError,
    generate_from_spec_file,
    main,
    write_pytest_file,
)
from app.engine.interfaces import GeneratedTest, ReviewRequiredError, ReviewStatus, Technique
from app.engine.spec_parser import load_spec, parse_spec

ROOT = Path(__file__).resolve().parents[2]
PRICING_SPEC = ROOT / "specs" / "pricing.spec.yaml"
INVENTORY_SPEC = ROOT / "specs" / "inventory.spec.yaml"


def _gen(path: Path = PRICING_SPEC) -> CombinatorialTestGenerator:
    return CombinatorialTestGenerator(load_spec(path))


def _inputs(tests: list[GeneratedTest], function: str, technique: Technique) -> list:
    return [t.inputs for t in tests if t.target_function == function and t.technique == technique]


# --------------------------------------------------------------------------- BVA
def test_bva_int_produces_six_points_around_min_and_max():
    tests = _gen().generate_bva()
    values = [i["qty"] for i in _inputs(tests, "validate_quantity", Technique.BVA)]
    assert values == [0, 1, 2, 99, 100, 101]


def test_bva_out_of_range_points_expect_the_declared_exception():
    tests = [t for t in _gen().generate_bva() if t.target_function == "validate_quantity"]
    expected = {t.inputs["qty"]: t.expected for t in tests}
    assert expected[0] == {"raises": "InvalidQuantityError"}
    assert expected[101] == {"raises": "InvalidQuantityError"}
    assert expected[1] == 1 and expected[100] == 100  # spec says `returns: {echo: qty}`


def test_bva_float_uses_step_without_rounding_noise():
    tests = _gen().generate_bva()
    values = [i["subtotal"] for i in _inputs(tests, "validate_subtotal", Technique.BVA)]
    assert values == [0.0, 0.01, 0.02, 9999.99, 10000.0, 10000.01]


def test_bva_one_sided_raises_skips_unpredictable_points():
    tests = _gen(INVENTORY_SPEC).generate_bva()
    reserve = [t for t in tests if t.target_function == "reserve"]
    # `when: above_max` -> qty below min (0) has no specified outcome and is not generated
    assert [t.inputs["qty"] for t in reserve] == [1, 2, 9, 10, 11]
    assert reserve[-1].expected == {"raises": "OutOfStockError"}
    assert reserve[0].expected == {"no_raise": True}


# --------------------------------------------------------------------------- EP
def test_ep_numeric_has_one_representative_per_partition():
    tests = [t for t in _gen().generate_ep() if t.target_function == "validate_quantity"]
    assert [t.inputs["qty"] for t in tests] == [-9, 50, 110]
    assert [t.expected for t in tests] == [
        {"raises": "InvalidQuantityError"},
        50,
        {"raises": "InvalidQuantityError"},
    ]


def test_ep_enum_covers_every_value_and_takes_expectation_from_decision_table():
    tests = [t for t in _gen().generate_ep() if t.target_function == "calculate_discount"]
    tiers = {t.inputs["tier"] for t in tests}
    coupons = {t.inputs["coupon"] for t in tests}
    flashes = {t.inputs["is_flash_sale"] for t in tests}
    assert tiers == {"STANDARD", "SILVER", "GOLD"}
    assert coupons == {"NONE", "WELCOME10", "VIP20"}
    assert flashes == {False, True}
    gold = next(t for t in tests if t.inputs["tier"] == "GOLD")
    assert gold.expected == 0.10


def test_ep_does_not_emit_duplicate_inputs():
    tests = _gen().generate_ep()
    keys = [(t.target_function, tuple(sorted(t.inputs.items()))) for t in tests]
    assert len(keys) == len(set(keys))


# --------------------------------------------------------------------------- DT
def test_dt_generates_one_test_per_rule_with_expected_value():
    tests = _gen().generate_dt()
    assert len(tests) == 18
    gold_vip = next(
        t for t in tests if t.inputs == {"tier": "GOLD", "coupon": "VIP20", "is_flash_sale": False}
    )
    assert gold_vip.expected == 0.20
    assert all(t.technique == Technique.DT for t in tests)


def _dt_spec(rules: str):
    return parse_spec(
        textwrap.dedent(
            """
            module: m
            functions:
              - name: f
                params:
                  - {name: a, type: bool}
                  - {name: b, type: enum, values: [X, Y]}
                decision_table:
                  conditions: [a, b]
                  rules:
            """
        )
        + textwrap.indent(textwrap.dedent(rules), " " * 6)
    )


def test_dt_analysis_reports_missing_and_duplicate_rules():
    spec = _dt_spec(
        """
        - {when: {a: true, b: X}, expect: 1}
        - {when: {a: true, b: X}, expect: 1}
        - {when: {a: false, b: X}, expect: 2}
        """
    )
    (report,) = CombinatorialTestGenerator(spec).analyze_decision_tables()
    assert report.total_combinations == 4
    assert {(m["a"], m["b"]) for m in report.missing} == {(True, "Y"), (False, "Y")}
    assert report.duplicates == [{"a": True, "b": "X"}]
    assert report.conflicts == []
    assert not report.is_complete


def test_dt_conflicting_rules_raise_error_on_generation():
    spec = _dt_spec(
        """
        - {when: {a: true, b: X}, expect: 1}
        - {when: {a: true, b: X}, expect: 2}
        """
    )
    with pytest.raises(DecisionTableError, match="conflict"):
        CombinatorialTestGenerator(spec).generate_dt()


def test_pricing_decision_table_is_complete():
    (report,) = _gen().analyze_decision_tables()
    assert report.is_complete and report.total_combinations == 18


# --------------------------------------------------------------------------- generate_all / ids
def test_generate_all_meets_phase3_volume_target_of_40_tests():
    total = len(_gen().generate_all()) + len(_gen(INVENTORY_SPEC).generate_all())
    assert total >= 40


def test_generated_test_ids_are_unique_and_follow_pattern():
    tests = _gen().generate_all()
    ids = [t.test_id for t in tests]
    assert len(ids) == len(set(ids))
    assert ids[0].startswith("TC-EP-PRI-")
    assert Counter(t.technique for t in tests).keys() == {Technique.EP, Technique.BVA, Technique.DT}
    assert all(t.review_status == ReviewStatus.NOT_REQUIRED for t in tests)


# --------------------------------------------------------------------------- write_pytest_file
def _ai_test(status: ReviewStatus, code: str | None = "def test_ai():\n    assert True\n"):
    return GeneratedTest(
        test_id="TC-AI-001",
        technique=Technique.AI,
        target_module="pricing_engine",
        target_function="validate_quantity",
        inputs={},
        expected=None,
        code=code,
        review_status=status,
    )


@pytest.mark.parametrize(
    "status", [ReviewStatus.PENDING_REVIEW, ReviewStatus.REJECTED, ReviewStatus.NOT_REQUIRED]
)
def test_write_pytest_file_refuses_unapproved_ai_tests(tmp_path, status):
    out = tmp_path / "test_x.py"
    with pytest.raises(ReviewRequiredError):
        write_pytest_file([_ai_test(status)], str(out))
    assert not out.exists()


def test_write_pytest_file_requires_code_for_approved_ai_test(tmp_path):
    with pytest.raises(ValueError, match="code"):
        write_pytest_file([_ai_test(ReviewStatus.APPROVED, code=None)], str(tmp_path / "t.py"))


def test_write_pytest_file_emits_valid_python_with_parametrize_ids(tmp_path):
    out = tmp_path / "test_pricing.py"
    tests = _gen().generate_all() + [_ai_test(ReviewStatus.APPROVED)]
    path = write_pytest_file(tests, str(out))
    source = Path(path).read_text(encoding="utf-8")
    compile(source, path, "exec")
    assert "@pytest.mark.parametrize" in source
    assert 'id="TC-BVA-PRI-001"' in source
    assert "def test_ai():" in source


def test_write_pytest_file_rejects_empty_list(tmp_path):
    with pytest.raises(ValueError, match="no tests"):
        write_pytest_file([], str(tmp_path / "t.py"))


# --------------------------------------------------------------------------- end-to-end
# A reference implementation of the contract (docs/CONTRACTS.md 4.4) lets us prove that the
# generated suites pass on a correct SUT and detect seeded faults, before Phase 2A lands.
REFERENCE_PRICING = """
class InvalidQuantityError(Exception): pass
class InvalidSubtotalError(Exception): pass
QTY_FAULT = False
TIERS = {"STANDARD": 0.0, "SILVER": 0.05, "GOLD": 0.10}

def validate_quantity(qty):
    hi = 99 if QTY_FAULT else 100
    if not 1 <= qty <= hi:
        raise InvalidQuantityError(qty)
    return qty

def validate_subtotal(subtotal):
    if not 0.01 <= subtotal <= 10000.0:
        raise InvalidSubtotalError(subtotal)
    return subtotal

def calculate_discount(tier, coupon, is_flash_sale):
    rate = {"NONE": 0.0, "WELCOME10": 0.10, "VIP20": 0.20 if tier == "GOLD" else 0.0}[coupon]
    return round(min(max(TIERS[tier], rate) + (0.15 if is_flash_sale else 0.0), 0.30), 2)
"""

REFERENCE_INVENTORY = """
class OutOfStockError(Exception): pass

class InventoryService:
    def __init__(self):
        self._stock = {}
    def restock(self, sku, qty):
        self._stock[sku] = self._stock.get(sku, 0) + qty
    def reserve(self, sku, qty):
        if qty > self._stock.get(sku, 0):
            raise OutOfStockError(sku)
        self._stock[sku] -= qty
    def release(self, sku, qty):
        self._stock[sku] = self._stock.get(sku, 0) + qty
    def stock_of(self, sku):
        return self._stock.get(sku, 0)
"""


def _run_generated_suite(tmp_path: Path, pricing_src: str) -> subprocess.CompletedProcess:
    pkg = tmp_path / "sut_orderbooker"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "pricing_engine.py").write_text(pricing_src, encoding="utf-8")
    (pkg / "inventory_service.py").write_text(REFERENCE_INVENTORY, encoding="utf-8")
    out_dir = tmp_path / "generated"
    out_dir.mkdir()
    for spec in (PRICING_SPEC, INVENTORY_SPEC):
        generate_from_spec_file(spec, out_dir)
    import os

    env = os.environ.copy()
    env["PYTHONPATH"] = str(tmp_path)
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(out_dir)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_generated_suite_passes_on_reference_sut(tmp_path):
    result = _run_generated_suite(tmp_path, REFERENCE_PRICING)
    assert result.returncode == 0, result.stdout + result.stderr
    assert " passed" in result.stdout


def test_generated_suite_detects_off_by_one_boundary_fault(tmp_path):
    result = _run_generated_suite(
        tmp_path, REFERENCE_PRICING.replace("QTY_FAULT = False", "QTY_FAULT = True")
    )
    assert result.returncode == 1
    assert "TC-BVA-PRI-005" in result.stdout  # qty=100 is the boundary that catches it


# --------------------------------------------------------------------------- CLI
def test_cli_writes_file_and_prints_summary(tmp_path, capsys):
    assert main([str(PRICING_SPEC), "--out", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert (tmp_path / "test_pricing_engine_ep_bva_dt.py").is_file()
    assert "BVA" in out and "decision table" in out.lower()


def test_cli_returns_error_code_for_invalid_spec(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("module: m\nfunctions: []\n", encoding="utf-8")
    assert main([str(bad), "--out", str(tmp_path)]) == 2
    assert "error" in capsys.readouterr().err.lower()
