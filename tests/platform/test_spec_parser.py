"""Phase 3 - spec parser (YAML -> validated ModuleSpec) and AST signature extraction."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from app.engine.spec_parser import (
    FunctionSignature,
    ModuleSpec,
    SpecValidationError,
    check_spec_against_source,
    extract_signatures,
    load_spec,
    parse_spec,
)

ROOT = Path(__file__).resolve().parents[2]
PRICING_SPEC = ROOT / "specs" / "pricing.spec.yaml"
INVENTORY_SPEC = ROOT / "specs" / "inventory.spec.yaml"


def _spec(body: str) -> ModuleSpec:
    return parse_spec(textwrap.dedent(body))


# --------------------------------------------------------------------------- loading
def test_load_spec_pricing_returns_module_spec_with_functions():
    spec = load_spec(PRICING_SPEC)
    assert isinstance(spec, ModuleSpec)
    assert spec.module == "pricing_engine"
    assert spec.package == "sut_orderbooker"
    assert [f.name for f in spec.functions][:2] == ["validate_quantity", "calculate_discount"]


def test_load_spec_reads_numeric_domain_and_raises():
    fn = load_spec(PRICING_SPEC).function("validate_quantity")
    (qty,) = fn.params
    assert (qty.type, qty.min, qty.max, qty.step) == ("int", 1, 100, 1)
    assert fn.raises is not None and fn.raises.exception == "InvalidQuantityError"
    assert fn.raises.when == "out_of_range"


def test_load_spec_inventory_supports_class_setup_and_const_params():
    fn = load_spec(INVENTORY_SPEC).function("reserve")
    assert fn.class_name == "InventoryService"
    assert fn.setup and fn.setup[0].call == "restock"
    assert fn.param("sku").type == "const"


def test_load_spec_missing_file_raises_clear_error(tmp_path):
    with pytest.raises(SpecValidationError, match="not found"):
        load_spec(tmp_path / "nope.yaml")


def test_parse_spec_accepts_json_text():
    spec = parse_spec(
        '{"module": "m", "functions": [{"name": "f", "params": '
        '[{"name": "x", "type": "int", "min": 0, "max": 9}]}]}'
    )
    assert spec.function("f").param("x").step == 1


# --------------------------------------------------------------------------- validation
def test_parse_spec_rejects_invalid_yaml_syntax():
    with pytest.raises(SpecValidationError, match="YAML"):
        parse_spec("module: [unclosed")


def test_parse_spec_rejects_numeric_param_without_min_max():
    with pytest.raises(SpecValidationError, match="min"):
        _spec(
            """
            module: m
            functions:
              - name: f
                params: [{name: x, type: int}]
            """
        )


def test_parse_spec_rejects_min_greater_than_max():
    with pytest.raises(SpecValidationError, match="min"):
        _spec(
            """
            module: m
            functions:
              - name: f
                params: [{name: x, type: int, min: 5, max: 1}]
            """
        )


def test_parse_spec_rejects_empty_enum():
    with pytest.raises(SpecValidationError, match="values"):
        _spec(
            """
            module: m
            functions:
              - name: f
                params: [{name: t, type: enum, values: []}]
            """
        )


def test_parse_spec_rejects_non_identifier_names_to_prevent_code_injection():
    with pytest.raises(SpecValidationError, match="identifier"):
        _spec(
            """
            module: "os; import sys"
            functions:
              - name: f
                params: [{name: x, type: int, min: 0, max: 1}]
            """
        )


def test_parse_spec_rejects_decision_table_condition_that_is_not_a_param():
    with pytest.raises(SpecValidationError, match="condition"):
        _spec(
            """
            module: m
            functions:
              - name: f
                params: [{name: a, type: bool}]
                decision_table:
                  conditions: [a, b]
                  rules: []
            """
        )


def test_parse_spec_rejects_rule_value_outside_domain():
    with pytest.raises(SpecValidationError, match="domain"):
        _spec(
            """
            module: m
            functions:
              - name: f
                params: [{name: t, type: enum, values: [A, B]}]
                decision_table:
                  conditions: [t]
                  rules:
                    - {when: {t: C}, expect: 1}
            """
        )


def test_parse_spec_rejects_duplicate_function_names():
    with pytest.raises(SpecValidationError, match="duplicate"):
        _spec(
            """
            module: m
            functions:
              - {name: f, params: [{name: a, type: bool}]}
              - {name: f, params: [{name: a, type: bool}]}
            """
        )


# --------------------------------------------------------------------------- AST
SOURCE = '''
"""Doc."""

def validate_quantity(qty: int) -> int:
    """Valid range 1..100."""
    return qty

def _private(x):
    return x

class InventoryService:
    def reserve(self, sku: str, qty: int) -> None:
        pass

    def _helper(self):
        pass
'''


def test_extract_signatures_returns_public_functions_and_methods(tmp_path):
    src = tmp_path / "mod.py"
    src.write_text(SOURCE, encoding="utf-8")
    sigs = extract_signatures(src)
    assert [(s.class_name, s.name) for s in sigs] == [
        (None, "validate_quantity"),
        ("InventoryService", "reserve"),
    ]
    vq = sigs[0]
    assert isinstance(vq, FunctionSignature)
    assert vq.params == ["qty"]
    assert vq.annotations == {"qty": "int"}
    assert vq.return_annotation == "int"
    assert vq.docstring == "Valid range 1..100."


def test_extract_signatures_drops_self_from_methods(tmp_path):
    src = tmp_path / "mod.py"
    src.write_text(SOURCE, encoding="utf-8")
    reserve = extract_signatures(src)[1]
    assert reserve.params == ["sku", "qty"]


def test_check_spec_against_real_sut_source_has_no_mismatch():
    for spec_file in (PRICING_SPEC, INVENTORY_SPEC):
        spec = load_spec(spec_file)
        source = ROOT / "sut_orderbooker" / f"{spec.module}.py"
        assert check_spec_against_source(spec, source) == []


def test_check_spec_against_source_reports_missing_function_and_param_mismatch(tmp_path):
    src = tmp_path / "m.py"
    src.write_text("def f(a, b):\n    return a\n", encoding="utf-8")
    spec = _spec(
        """
        module: m
        functions:
          - {name: f, params: [{name: a, type: bool}]}
          - {name: g, params: [{name: a, type: bool}]}
        """
    )
    problems = check_spec_against_source(spec, src)
    assert any("f" in p and "parameters" in p for p in problems)
    assert any("g" in p and "not found" in p for p in problems)
