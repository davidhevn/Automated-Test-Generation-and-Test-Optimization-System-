"""EP / 6-point BVA / Decision Table generator and pytest file writer. Owner: Phase 3.

Usage::

    python -m app.engine.combinatorial_gen specs/pricing.spec.yaml --out tests/generated_unit/

Expected-value convention of ``GeneratedTest.expected`` (docs/CONTRACTS.md 4.2 / 4.9):

* ``{"raises": "ErrorName"}`` - the call must raise that SUT exception;
* ``{"no_raise": True}``      - the call must complete (the spec gives no return value);
* anything else               - the return value (floats compared with ``pytest.approx``).

The generator only emits a test when the spec determines its outcome; e.g. with
``raises.when: above_max`` the points below ``min`` are skipped rather than guessed.
"""

from __future__ import annotations

import argparse
import itertools
import keyword
import os
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

from app.engine.interfaces import (
    GeneratedTest,
    ReviewRequiredError,
    ReviewStatus,
    Technique,
)
from app.engine.spec_parser import (
    FunctionSpec,
    ModuleSpec,
    ParamSpec,
    SpecValidationError,
    load_spec,
)

DEFAULT_PACKAGE = "sut_orderbooker"
_SKIP = object()  # outcome not determined by the spec -> no test generated
_SCALARS = (bool, int, float, str, type(None))


class DecisionTableError(ValueError):
    """The decision table contains contradictory rules (same conditions, different outcome)."""


@dataclass
class DecisionTableReport:
    """Completeness / consistency analysis of one decision table."""

    function: str
    conditions: list[str]
    total_combinations: int
    rule_count: int
    missing: list[dict[str, Any]] = field(default_factory=list)
    duplicates: list[dict[str, Any]] = field(default_factory=list)
    conflicts: list[dict[str, Any]] = field(default_factory=list)

    @property
    def is_complete(self) -> bool:
        return not (self.missing or self.duplicates or self.conflicts)


# --------------------------------------------------------------------------- numeric helpers
def _dec(x: float) -> Decimal:
    return Decimal(str(x))


def _to_value(p: ParamSpec, d: Decimal) -> int | float:
    return int(d) if p.type == "int" else float(d)


def _nominal(p: ParamSpec) -> int | float:
    mid = (_dec(p.min) + _dec(p.max)) / 2
    if p.type == "int":
        return int(mid.to_integral_value(rounding=ROUND_FLOOR))
    return float(mid.quantize(_dec(p.step), rounding=ROUND_HALF_UP))


def _bva_points(p: ParamSpec) -> list[tuple[str, int | float]]:
    lo, hi, st = _dec(p.min), _dec(p.max), _dec(p.step)
    raw = [
        ("min-step", lo - st),
        ("min", lo),
        ("min+step", lo + st),
        ("max-step", hi - st),
        ("max", hi),
        ("max+step", hi + st),
    ]
    seen: set[Decimal] = set()
    points = []
    for label, d in raw:
        if d not in seen:
            seen.add(d)
            points.append((label, _to_value(p, d)))
    return points


def _ep_points(p: ParamSpec) -> list[tuple[str, int | float]]:
    lo, hi, st = _dec(p.min), _dec(p.max), _dec(p.step)
    return [
        ("invalid partition below min", _to_value(p, lo - 10 * st)),
        ("valid partition", _nominal(p)),
        ("invalid partition above max", _to_value(p, hi + 10 * st)),
    ]


def _fmt(inputs: dict[str, Any]) -> str:
    return ", ".join(f"{k}={v!r}" for k, v in inputs.items())


def _describe_expected(expected: Any) -> str:
    if isinstance(expected, dict) and "raises" in expected:
        return f"raises {expected['raises']}"
    if isinstance(expected, dict) and expected.get("no_raise"):
        return "completes without error"
    return f"returns {expected!r}"


# --------------------------------------------------------------------------- generator
class CombinatorialTestGenerator:
    """Derives black-box test cases from a validated ``ModuleSpec``."""

    def __init__(self, spec: ModuleSpec) -> None:
        self.spec = spec
        self.code = spec.module[:3].upper()

    # ----------------------------------------------------------------- public API
    def generate_ep(self) -> list[GeneratedTest]:
        """Equivalence partitioning: below/valid/above for ranges, every enum/bool value."""
        cases: list[tuple[FunctionSpec, dict[str, Any], Any, str]] = []
        for fn in self.spec.functions:
            seen: set[str] = set()
            for p in fn.params:
                if p.type in ("int", "float"):
                    variants = [(label, v) for label, v in _ep_points(p)]
                elif p.type in ("enum", "bool"):
                    variants = [(f"class {p.name}={v!r}", v) for v in p.domain() or []]
                else:
                    continue
                for label, value in variants:
                    inputs = self._defaults(fn) | {p.name: value}
                    key = repr(sorted(inputs.items()))
                    if key in seen:
                        continue
                    expected = self._expect(fn, p, value, inputs)
                    if expected is _SKIP:
                        continue
                    seen.add(key)
                    cases.append((fn, inputs, expected, f"{p.name}: {label}"))
        return self._build(Technique.EP, cases)

    def generate_bva(self) -> list[GeneratedTest]:
        """6-point boundary value analysis for every numeric parameter."""
        cases = []
        for fn in self.spec.functions:
            for p in fn.params:
                if p.type not in ("int", "float"):
                    continue
                for label, value in _bva_points(p):
                    inputs = self._defaults(fn) | {p.name: value}
                    expected = self._expect(fn, p, value, inputs)
                    if expected is not _SKIP:
                        cases.append((fn, inputs, expected, f"{p.name}={value!r} ({label})"))
        return self._build(Technique.BVA, cases)

    def generate_dt(self) -> list[GeneratedTest]:
        """One test per decision-table rule; contradictory tables raise ``DecisionTableError``."""
        cases = []
        for fn in self.spec.functions:
            dt = fn.decision_table
            if dt is None:
                continue
            report = self._analyze(fn)
            if report.conflicts:
                raise DecisionTableError(
                    f"{fn.name}: conflicting rules for {report.conflicts} (same conditions, "
                    "different expected outcome)"
                )
            seen: set[tuple] = set()
            for i, rule in enumerate(dt.rules, start=1):
                key = tuple(rule.when[c] for c in dt.conditions)
                if key in seen:
                    continue
                seen.add(key)
                inputs = self._defaults(fn) | dict(rule.when)
                cases.append((fn, inputs, rule.expect, f"rule R{i}"))
        return self._build(Technique.DT, cases)

    def generate_all(self) -> list[GeneratedTest]:
        return self.generate_ep() + self.generate_bva() + self.generate_dt()

    def analyze_decision_tables(self) -> list[DecisionTableReport]:
        return [self._analyze(fn) for fn in self.spec.functions if fn.decision_table]

    # ----------------------------------------------------------------- internals
    def _defaults(self, fn: FunctionSpec) -> dict[str, Any]:
        return {
            p.name: _nominal(p) if p.type in ("int", "float") else p.default() for p in fn.params
        }

    def _expect(self, fn: FunctionSpec, p: ParamSpec, value: Any, inputs: dict[str, Any]) -> Any:
        if p.type in ("int", "float"):
            below, above = value < p.min, value > p.max
            if below or above:
                r = fn.raises
                if r and (
                    r.when == "out_of_range"
                    or (r.when == "below_min" and below)
                    or (r.when == "above_max" and above)
                ):
                    return {"raises": r.exception}
                return _SKIP
        return self._expect_valid(fn, inputs)

    def _expect_valid(self, fn: FunctionSpec, inputs: dict[str, Any]) -> Any:
        if fn.returns:
            return inputs[fn.returns.echo]
        if fn.decision_table:
            conds = fn.decision_table.conditions
            for rule in fn.decision_table.rules:
                if all(rule.when[c] == inputs[c] for c in conds):
                    return rule.expect
            return _SKIP  # combination missing from the table
        return {"no_raise": True}

    def _analyze(self, fn: FunctionSpec) -> DecisionTableReport:
        dt = fn.decision_table
        assert dt is not None
        domains = [fn.param(c).domain() or [] for c in dt.conditions]
        expects: dict[tuple, list[Any]] = defaultdict(list)
        for rule in dt.rules:
            expects[tuple(rule.when[c] for c in dt.conditions)].append(rule.expect)
        combos = list(itertools.product(*domains))
        as_dict = lambda key: dict(zip(dt.conditions, key, strict=True))  # noqa: E731
        report = DecisionTableReport(
            function=fn.name,
            conditions=list(dt.conditions),
            total_combinations=len(combos),
            rule_count=len(dt.rules),
            missing=[as_dict(k) for k in combos if k not in expects],
        )
        for key, values in expects.items():
            if len(values) > 1:
                if all(v == values[0] for v in values):
                    report.duplicates.append(as_dict(key))
                else:
                    report.conflicts.append(as_dict(key) | {"expects": values})
        return report

    def _build(
        self, technique: Technique, cases: list[tuple[FunctionSpec, dict, Any, str]]
    ) -> list[GeneratedTest]:
        return [
            GeneratedTest(
                test_id=f"TC-{technique.value}-{self.code}-{n:03d}",
                technique=technique,
                target_module=self.spec.module,
                target_function=fn.name,
                inputs=inputs,
                expected=expected,
                description=(
                    f"{technique.value} {fn.name}: {label}; {_fmt(inputs)} -> "
                    f"{_describe_expected(expected)}"
                ),
            )
            for n, (fn, inputs, expected, label) in enumerate(cases, start=1)
        ]


# --------------------------------------------------------------------------- pytest writer
def _require_identifier(value: str, what: str) -> str:
    if not isinstance(value, str) or not value.isidentifier() or keyword.iskeyword(value):
        raise ValueError(f"{what} {value!r} is not a valid Python identifier")
    return value


def _literal(value: Any) -> str:
    """repr() of a JSON-like literal; anything else could inject code and is refused."""
    if isinstance(value, _SCALARS):
        return repr(value)
    if isinstance(value, list | tuple):
        return "[" + ", ".join(_literal(v) for v in value) + "]"
    if isinstance(value, dict):
        items = ", ".join(f"{_literal(k)}: {_literal(v)}" for k, v in value.items())
        return "{" + items + "}"
    raise ValueError(f"unsupported literal in generated test: {value!r}")


def _kind(expected: Any) -> str:
    if isinstance(expected, dict) and "raises" in expected:
        return "raises"
    if isinstance(expected, dict) and expected.get("no_raise") is True:
        return "no_raise"
    return "returns"


def _check_writable(tests: Sequence[GeneratedTest]) -> None:
    if not tests:
        raise ValueError("no tests to write")
    for t in tests:
        if t.technique == Technique.AI:
            if t.review_status != ReviewStatus.APPROVED:
                raise ReviewRequiredError(
                    f"{t.test_id} is an AI-generated test with status "
                    f"{ReviewStatus(t.review_status).value}; only APPROVED tests may be written"
                )
            if not t.code:
                raise ValueError(f"{t.test_id}: approved AI test has no code")
        elif t.technique == Technique.UI:
            raise ValueError(f"{t.test_id}: UI tests are written by playwright_gen, not here")
        else:
            _require_identifier(t.target_module, "module")
            _require_identifier(t.target_function, "function")
            for k in t.inputs:
                _require_identifier(k, "input name")
            _literal(t.inputs)
            if _kind(t.expected) == "raises":
                _require_identifier(t.expected["raises"], "exception")
            else:
                _literal(t.expected)


def _render(tests: Sequence[GeneratedTest], spec: ModuleSpec | None) -> str:
    det = [t for t in tests if t.technique != Technique.AI]
    ai = [t for t in tests if t.technique == Technique.AI]
    techniques = ", ".join(dict.fromkeys(t.technique.value for t in tests))
    lines = [
        '"""Generated by AutoTestOpt (app/engine/combinatorial_gen.py) - DO NOT EDIT BY HAND.',
        "",
        f"Techniques: {techniques}. Total test cases: {len(tests)}.",
        "Regenerate: python -m app.engine.combinatorial_gen <spec.yaml> --out <dir>",
        '"""',
        "",
        "import pytest",
        "",
    ]
    modules = list(dict.fromkeys(t.target_module for t in det))
    for module in modules:
        pkg = spec.package if spec and spec.module == module else DEFAULT_PACKAGE
        lines.append(f"from {pkg} import {module}")
    if det:
        lines += [
            "",
            "",
            "def _approx(value):",
            "    return pytest.approx(value) if isinstance(value, float) else value",
        ]

    # one call helper per target (handles class instantiation + setup calls)
    helpers: dict[tuple[str, str], str] = {}
    for t in det:
        key = (t.target_module, t.target_function)
        if key in helpers:
            continue
        fn = None
        if spec and spec.module == t.target_module:
            fn = next((f for f in spec.functions if f.name == t.target_function), None)
        helper = f"_call_{t.target_module}_{t.target_function}"
        helpers[key] = helper
        lines += ["", "", f"def {helper}(**kwargs):"]
        if fn and fn.class_name:
            lines.append(f"    obj = {t.target_module}.{fn.class_name}()")
            for call in fn.setup:
                lines.append(f"    obj.{call.call}(**{_literal(call.args)})")
            lines.append(f"    return obj.{fn.name}(**kwargs)")
        else:
            lines.append(f"    return {t.target_module}.{t.target_function}(**kwargs)")

    groups: dict[tuple[str, str, str, str], list[GeneratedTest]] = defaultdict(list)
    for t in det:
        groups[(t.target_module, t.target_function, t.technique.value, _kind(t.expected))].append(t)

    names = Counter()
    for (module, function, tech, kind), items in groups.items():
        helper = helpers[(module, function)]
        base = f"test_{function}_{tech.lower()}_{kind}"
        names[base] += 1
        name = base if names[base] == 1 else f"{base}_{names[base]}"
        lines += ["", ""]
        if kind == "returns":
            lines.append('@pytest.mark.parametrize(("inputs", "expected"), [')
            for t in items:
                lines.append(
                    f"    pytest.param({_literal(t.inputs)}, {_literal(t.expected)}, "
                    f'id="{t.test_id}"),'
                )
            lines += [
                "])",
                f"def {name}(inputs, expected):",
                f"    assert {helper}(**inputs) == _approx(expected)",
            ]
        elif kind == "raises":
            lines.append('@pytest.mark.parametrize(("inputs", "exception"), [')
            for t in items:
                exc = f"{module}.{t.expected['raises']}"
                lines.append(f'    pytest.param({_literal(t.inputs)}, {exc}, id="{t.test_id}"),')
            lines += [
                "])",
                f"def {name}(inputs, exception):",
                "    with pytest.raises(exception):",
                f"        {helper}(**inputs)",
            ]
        else:
            lines.append('@pytest.mark.parametrize("inputs", [')
            for t in items:
                lines.append(f'    pytest.param({_literal(t.inputs)}, id="{t.test_id}"),')
            lines += ["])", f"def {name}(inputs):", f"    {helper}(**inputs)"]

    for t in ai:
        lines += [
            "",
            "",
            f"# --- {t.test_id}: AI-generated, APPROVED in human review "
            f"({t.target_module}.{t.target_function})",
            (t.code or "").rstrip(),
        ]
    return "\n".join(lines) + "\n"


def write_pytest_file(
    tests: list[GeneratedTest], out_path: str, *, spec: ModuleSpec | None = None
) -> str:
    """Write ``tests`` as one pytest module and return its path.

    Raises ``ReviewRequiredError`` if any AI test is not APPROVED (nothing is written then).
    ``spec`` is optional; it supplies the class / setup calls of method targets.
    """
    _check_writable(tests)
    source = _render(tests, spec)
    compile(source, out_path, "exec")  # never leave a broken file behind
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(source)
    os.replace(tmp, path)
    return str(path)


# --------------------------------------------------------------------------- facade + CLI
@dataclass
class GenerationResult:
    path: str
    tests: list[GeneratedTest]
    reports: list[DecisionTableReport]


def generate_from_spec(spec: ModuleSpec, out_dir: str | Path) -> GenerationResult:
    gen = CombinatorialTestGenerator(spec)
    tests = gen.generate_all()
    out = Path(out_dir) / f"test_{spec.module}_ep_bva_dt.py"
    path = write_pytest_file(tests, str(out), spec=spec)
    return GenerationResult(path=path, tests=tests, reports=gen.analyze_decision_tables())


def generate_from_spec_file(spec_path: str | Path, out_dir: str | Path) -> GenerationResult:
    return generate_from_spec(load_spec(spec_path), out_dir)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.engine.combinatorial_gen",
        description="Generate EP / BVA / Decision Table pytest suites from spec files.",
    )
    parser.add_argument("specs", nargs="+", help="spec files (*.spec.yaml / *.json)")
    parser.add_argument("--out", default="tests/generated_unit", help="output directory")
    args = parser.parse_args(argv)

    for spec_path in args.specs:
        try:
            result = generate_from_spec_file(spec_path, args.out)
        except (SpecValidationError, DecisionTableError, ValueError) as exc:
            print(f"error: {spec_path}: {exc}", file=sys.stderr)
            return 2
        counts = Counter(t.technique.value for t in result.tests)
        summary = ", ".join(f"{k}={v}" for k, v in counts.items())
        print(f"{spec_path}: {len(result.tests)} tests ({summary}) -> {result.path}")
        for r in result.reports:
            status = "complete" if r.is_complete else "INCOMPLETE"
            print(
                f"  decision table {r.function}: {r.rule_count} rules / "
                f"{r.total_combinations} combinations - {status}"
            )
            for label, items in (
                ("missing", r.missing),
                ("duplicate", r.duplicates),
                ("conflict", r.conflicts),
            ):
                for item in items:
                    print(f"    {label}: {item}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
