from __future__ import annotations

import itertools
from pathlib import Path

import yaml

SPEC = Path(__file__).resolve().parents[2] / "specs" / "pricing.spec.yaml"
TIER = {"STANDARD": 0.0, "SILVER": 0.05, "GOLD": 0.10}


def _reference_discount(tier: str, coupon: str, flash: bool) -> float:
    """Independent restatement of the business rule in docs/CONTRACTS.md section 4.4."""
    rate = {"NONE": 0.0, "WELCOME10": 0.10, "VIP20": 0.20 if tier == "GOLD" else 0.0}[coupon]
    return round(min(max(TIER[tier], rate) + (0.15 if flash else 0.0), 0.30), 2)


def _load() -> dict:
    return yaml.safe_load(SPEC.read_text(encoding="utf-8"))


def _function(name: str) -> dict:
    return next(f for f in _load()["functions"] if f["name"] == name)


def test_spec_declares_module_and_pricing_functions():
    spec = _load()
    assert spec["module"] == "pricing_engine"
    assert [f["name"] for f in spec["functions"]] == [
        "validate_quantity",
        "calculate_discount",
        "validate_subtotal",  # added in Phase 3
    ]


def test_validate_quantity_numeric_domain_matches_contract():
    fn = _function("validate_quantity")
    (param,) = fn["params"]
    assert (param["min"], param["max"], param["step"]) == (1, 100, 1)
    assert fn["raises"]["exception"] == "InvalidQuantityError"


def test_decision_table_has_all_18_unique_rules():
    rules = _function("calculate_discount")["decision_table"]["rules"]
    assert len(rules) == 18
    keys = {(r["when"]["tier"], r["when"]["coupon"], r["when"]["is_flash_sale"]) for r in rules}
    full = set(itertools.product(TIER, ["NONE", "WELCOME10", "VIP20"], [False, True]))
    assert keys == full


def test_decision_table_expectations_follow_business_rule():
    for rule in _function("calculate_discount")["decision_table"]["rules"]:
        w = rule["when"]
        assert rule["expect"] == _reference_discount(w["tier"], w["coupon"], w["is_flash_sale"])


def test_contract_anchor_gold_vip20_without_flash_is_20_percent():
    rules = _function("calculate_discount")["decision_table"]["rules"]
    gold_vip = next(
        r
        for r in rules
        if r["when"] == {"tier": "GOLD", "coupon": "VIP20", "is_flash_sale": False}
    )
    assert gold_vip["expect"] == 0.20


def test_discount_cap_is_reached_only_by_gold_vip20_flash():
    capped = [
        r["when"]
        for r in _function("calculate_discount")["decision_table"]["rules"]
        if r["expect"] == 0.30
    ]
    assert capped == [{"tier": "GOLD", "coupon": "VIP20", "is_flash_sale": True}]
