"""Spec parser (YAML/JSON -> validated ``ModuleSpec``) and AST signature extractor. Owner: Phase 3.

The spec format is defined in docs/CONTRACTS.md section 4.3 (extensions: section 4.9).
Every name that ends up in generated Python source (package, module, function, class, exception,
parameter) must be a plain identifier, so an uploaded spec can never inject code.
"""

from __future__ import annotations

import ast
import keyword
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

Scalar = int | float | str | bool | None


class SpecValidationError(ValueError):
    """The spec file is missing, is not valid YAML/JSON or breaks the spec contract."""


def _check_identifier(value: str, what: str = "name") -> str:
    if not value.isidentifier() or keyword.iskeyword(value):
        raise ValueError(f"{what} {value!r} is not a valid Python identifier")
    return value


Identifier = Annotated[str, AfterValidator(_check_identifier)]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class ParamSpec(_Model):
    """One parameter and its input domain."""

    name: Identifier
    type: Literal["int", "float", "enum", "bool", "const"]
    min: float | None = None
    max: float | None = None
    step: float | None = None
    values: list[Scalar] | None = None
    value: Scalar = None

    @model_validator(mode="after")
    def _domain_is_consistent(self) -> ParamSpec:
        if self.type in ("int", "float"):
            if self.min is None or self.max is None:
                raise ValueError(f"numeric parameter {self.name!r} needs both min and max")
            if self.min > self.max:
                raise ValueError(f"parameter {self.name!r}: min must be <= max")
            if self.step is None:
                self.step = 1 if self.type == "int" else 0.01
            if self.step <= 0:
                raise ValueError(f"parameter {self.name!r}: step must be > 0")
            if self.type == "int":
                self.min, self.max, self.step = int(self.min), int(self.max), int(self.step)
        if self.type == "enum":
            if not self.values:
                raise ValueError(f"enum parameter {self.name!r} needs non-empty values")
            if len(set(map(repr, self.values))) != len(self.values):
                raise ValueError(f"enum parameter {self.name!r} has duplicate values")
        if self.type == "bool":
            self.values = [False, True]
        return self

    def domain(self) -> list[Scalar] | None:
        """Finite domain (enum / bool / const) or ``None`` for numeric ranges."""
        if self.type in ("enum", "bool"):
            return list(self.values or [])
        if self.type == "const":
            return [self.value]
        return None

    def default(self) -> Scalar:
        """Nominal value used while another parameter is being varied."""
        if self.type in ("enum", "bool"):
            return (self.values or [None])[0]
        if self.type == "const":
            return self.value
        return None  # numeric nominal value is computed by the generator


class RaisesSpec(_Model):
    exception: Identifier
    when: Literal["out_of_range", "below_min", "above_max"] = "out_of_range"


class SetupCall(_Model):
    """A method called on a fresh instance before the call under test (class targets only)."""

    call: Identifier
    args: dict[str, Scalar] = Field(default_factory=dict)

    @field_validator("args")
    @classmethod
    def _arg_names(cls, v: dict[str, Scalar]) -> dict[str, Scalar]:
        for k in v:
            _check_identifier(k, "setup argument")
        return v


class DecisionRule(_Model):
    when: dict[str, Scalar]
    expect: Any


class DecisionTableSpec(_Model):
    conditions: list[str]
    rules: list[DecisionRule] = Field(default_factory=list)


class ReturnsSpec(_Model):
    echo: str  # the function returns the value of this parameter unchanged


class FunctionSpec(_Model):
    name: Identifier
    class_name: str | None = Field(default=None, alias="class")
    setup: list[SetupCall] = Field(default_factory=list)
    params: list[ParamSpec]
    raises: RaisesSpec | None = None
    returns: ReturnsSpec | None = None
    decision_table: DecisionTableSpec | None = None

    @field_validator("class_name")
    @classmethod
    def _cls(cls, v: str | None) -> str | None:
        return None if v is None else _check_identifier(v, "class")

    @model_validator(mode="after")
    def _cross_checks(self) -> FunctionSpec:
        names = [p.name for p in self.params]
        if len(set(names)) != len(names):
            raise ValueError(f"function {self.name!r} has duplicate parameter names")
        if self.setup and not self.class_name:
            raise ValueError(f"function {self.name!r}: setup requires a class")
        if self.returns and self.returns.echo not in names:
            raise ValueError(f"function {self.name!r}: returns.echo must name a parameter")
        dt = self.decision_table
        if dt is not None:
            by_name = {p.name: p for p in self.params}
            for cond in dt.conditions:
                if cond not in by_name:
                    raise ValueError(f"decision table condition {cond!r} is not a parameter")
                if by_name[cond].domain() is None:
                    raise ValueError(f"decision table condition {cond!r} must be enum/bool/const")
            for i, rule in enumerate(dt.rules, start=1):
                if set(rule.when) != set(dt.conditions):
                    raise ValueError(f"rule {i} must set exactly the conditions {dt.conditions}")
                for cond, val in rule.when.items():
                    if val not in (by_name[cond].domain() or []):
                        raise ValueError(
                            f"rule {i}: value {val!r} of {cond!r} is outside its domain"
                        )
        return self

    def param(self, name: str) -> ParamSpec:
        return next(p for p in self.params if p.name == name)


class ModuleSpec(_Model):
    package: str = "sut_orderbooker"
    module: Identifier
    functions: list[FunctionSpec] = Field(min_length=1)

    @field_validator("package")
    @classmethod
    def _pkg(cls, v: str) -> str:
        for part in v.split("."):
            _check_identifier(part, "package")
        return v

    @model_validator(mode="after")
    def _unique_functions(self) -> ModuleSpec:
        keys = [(f.class_name, f.name) for f in self.functions]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate function names in spec")
        return self

    def function(self, name: str) -> FunctionSpec:
        return next(f for f in self.functions if f.name == name)

    @property
    def import_path(self) -> str:
        return f"{self.package}.{self.module}"


# --------------------------------------------------------------------------- loading
def _format_errors(exc: ValidationError) -> str:
    lines = []
    for err in exc.errors():
        loc = ".".join(str(p) for p in err["loc"]) or "<root>"
        lines.append(f"{loc}: {err['msg'].removeprefix('Value error, ')}")
    return "invalid spec:\n  " + "\n  ".join(lines)


def parse_spec(text: str) -> ModuleSpec:
    """Parse and validate spec text (YAML; JSON is accepted since it is a YAML subset)."""
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise SpecValidationError(f"spec is not valid YAML/JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise SpecValidationError("spec must be a mapping with 'module' and 'functions'")
    try:
        return ModuleSpec.model_validate(data)
    except ValidationError as exc:
        raise SpecValidationError(_format_errors(exc)) from exc


def load_spec(path: str | Path) -> ModuleSpec:
    """Load and validate a ``*.spec.yaml`` / ``*.json`` file."""
    p = Path(path)
    if not p.is_file():
        raise SpecValidationError(f"spec file not found: {p}")
    return parse_spec(p.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- AST
@dataclass
class FunctionSignature:
    name: str
    params: list[str]
    annotations: dict[str, str] = field(default_factory=dict)
    return_annotation: str | None = None
    class_name: str | None = None
    docstring: str | None = None
    lineno: int = 0


def _signature(node: ast.FunctionDef, class_name: str | None) -> FunctionSignature:
    args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
    if class_name and args and args[0].arg in ("self", "cls"):
        args = args[1:]
    return FunctionSignature(
        name=node.name,
        params=[a.arg for a in args],
        annotations={a.arg: ast.unparse(a.annotation) for a in args if a.annotation},
        return_annotation=ast.unparse(node.returns) if node.returns else None,
        class_name=class_name,
        docstring=ast.get_docstring(node),
        lineno=node.lineno,
    )


def extract_signatures(py_file: str | Path) -> list[FunctionSignature]:
    """Public top-level functions and public methods of top-level classes, in source order."""
    tree = ast.parse(Path(py_file).read_text(encoding="utf-8"))
    result: list[FunctionSignature] = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
            result.append(_signature(node, None))
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and not item.name.startswith("_"):
                    result.append(_signature(item, node.name))
    return result


def check_spec_against_source(spec: ModuleSpec, py_file: str | Path) -> list[str]:
    """Return human-readable mismatches between the spec and the real source (empty = OK)."""
    sigs = {(s.class_name, s.name): s for s in extract_signatures(py_file)}
    problems: list[str] = []
    for fn in spec.functions:
        label = f"{fn.class_name}.{fn.name}" if fn.class_name else fn.name
        sig = sigs.get((fn.class_name, fn.name))
        if sig is None:
            problems.append(f"{label}: not found in {Path(py_file).name}")
            continue
        spec_params = [p.name for p in fn.params]
        if spec_params != sig.params:
            problems.append(f"{label}: spec parameters {spec_params} != source {sig.params}")
        for call in fn.setup:
            if (fn.class_name, call.call) not in sigs:
                problems.append(f"{label}: setup method {call.call!r} not found")
    return problems
