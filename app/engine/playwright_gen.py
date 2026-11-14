"""Playwright E2E test generator from workflow specs (``specs/workflows.yaml``). Owner: Phase 5.

Usage::

    python -m app.engine.playwright_gen specs/workflows.yaml \
        --out tests/e2e_playwright/test_generated_workflows.py

Step vocabulary (every element is addressed by its ``data-testid``)::

    - goto: /login                                   # path relative to the storefront
    - click: login-submit
    - fill: {testid: login-email, value: a@b.c}
    - expect_visible: login-error
    - expect_hidden: account-locked-banner
    - expect_text: {testid: price-total, text: "86.60"}      # exact text
    - expect_contains: {testid: admin-notice, text: refunded}
    - expect_url: /products
    - click_first: {testid_prefix: refund-button-}             # first element whose id starts so
    - expect_first_text: {testid_prefix: order-status-, text: REFUNDED}
    - repeat: {times: 4, steps: [...]}               # unrolled; "{i}" in strings -> 1..times

Generated functions use the ``page`` and ``base_url`` fixtures of tests/e2e_playwright/conftest.py.
Test ids, paths and names are validated and every value is emitted as a JSON/Python string
literal, so a workflow file cannot inject code.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from app.engine.interfaces import GeneratedTest, Technique

DEFAULT_OUT = "tests/e2e_playwright/test_generated_workflows.py"
_TESTID = re.compile(r"^[A-Za-z0-9_-]+$")
_PATH = re.compile(r"^/[A-Za-z0-9_\-./?=&%{}]*$")
_WF_ID = re.compile(r"^WF-\d{1,3}$")

_SIMPLE_ID_STEPS = {"click", "expect_visible", "expect_hidden"}
_PATH_STEPS = {"goto", "expect_url"}
_PAIR_STEPS = {
    "fill": ("testid", "value"),
    "expect_text": ("testid", "text"),
    "expect_contains": ("testid", "text"),
}
_PREFIX_STEPS = {"click_first": (), "expect_first_text": ("text",)}
STEP_TYPES = _SIMPLE_ID_STEPS | _PATH_STEPS | set(_PAIR_STEPS) | set(_PREFIX_STEPS) | {"repeat"}


class WorkflowSpecError(ValueError):
    """The workflow file is not valid YAML or breaks the step vocabulary."""


@dataclass
class Step:
    kind: str
    args: dict[str, Any] = field(default_factory=dict)
    steps: list[Step] = field(default_factory=list)  # only for "repeat"


@dataclass
class Workflow:
    id: str
    name: str
    steps: list[Step]
    description: str = ""

    @property
    def function_name(self) -> str:
        slug = re.sub(r"[^a-z0-9]+", "_", self.name.lower()).strip("_")
        return f"test_{self.id.lower().replace('-', '')}_{slug}"[:80]

    @property
    def test_id(self) -> str:
        return f"TC-UI-{self.id.replace('-', '')}"


# --------------------------------------------------------------------------- parsing
def _testid(value: Any, where: str) -> str:
    if not isinstance(value, str) or not _TESTID.match(value):
        raise WorkflowSpecError(f"{where}: invalid testid {value!r} (letters, digits, - and _)")
    return value


def _path(value: Any, where: str) -> str:
    if not isinstance(value, str) or not _PATH.match(value):
        raise WorkflowSpecError(f"{where}: invalid path {value!r} (must start with '/')")
    return value


def _text(value: Any, where: str) -> str:
    if not isinstance(value, str | int | float) or isinstance(value, bool):
        raise WorkflowSpecError(f"{where}: value must be a string or number, got {value!r}")
    return str(value)


def _parse_step(raw: Any, where: str) -> Step:
    if not isinstance(raw, dict) or len(raw) != 1:
        raise WorkflowSpecError(f"{where}: a step is a mapping with exactly one key")
    ((kind, arg),) = raw.items()
    if kind not in STEP_TYPES:
        raise WorkflowSpecError(f"{where}: unknown step {kind!r}; allowed: {sorted(STEP_TYPES)}")
    if kind in _SIMPLE_ID_STEPS:
        return Step(kind, {"testid": _testid(arg, where)})
    if kind in _PATH_STEPS:
        return Step(kind, {"path": _path(arg, where)})
    if kind in _PAIR_STEPS:
        id_key, val_key = _PAIR_STEPS[kind]
        if not isinstance(arg, dict) or set(arg) != {id_key, val_key}:
            raise WorkflowSpecError(f"{where}: {kind} needs keys {id_key!r} and {val_key!r}")
        return Step(
            kind, {id_key: _testid(arg[id_key], where), val_key: _text(arg[val_key], where)}
        )
    if kind in _PREFIX_STEPS:
        extra = _PREFIX_STEPS[kind]
        if not isinstance(arg, dict) or set(arg) != {"testid_prefix", *extra}:
            raise WorkflowSpecError(f"{where}: {kind} needs keys {['testid_prefix', *extra]}")
        args = {"testid_prefix": _testid(arg["testid_prefix"], where)}
        args |= {k: _text(arg[k], where) for k in extra}
        return Step(kind, args)
    # repeat
    if not isinstance(arg, dict) or set(arg) != {"times", "steps"}:
        raise WorkflowSpecError(f"{where}: repeat needs keys 'times' and 'steps'")
    times = arg["times"]
    if not isinstance(times, int) or isinstance(times, bool) or not 1 <= times <= 50:
        raise WorkflowSpecError(f"{where}: repeat.times must be an integer 1..50")
    inner = arg["steps"]
    if not isinstance(inner, list) or not inner:
        raise WorkflowSpecError(f"{where}: repeat needs non-empty steps")
    return Step(
        "repeat",
        {"times": times},
        [_parse_step(s, f"{where}.repeat[{j}]") for j, s in enumerate(inner)],
    )


def parse_workflows(text: str) -> list[Workflow]:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise WorkflowSpecError(f"workflow file is not valid YAML: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("workflows"), list):
        raise WorkflowSpecError("workflow file needs a 'workflows' list")
    if not data["workflows"]:
        raise WorkflowSpecError("workflow file needs at least one workflow")
    result: list[Workflow] = []
    for n, raw in enumerate(data["workflows"], start=1):
        if not isinstance(raw, dict):
            raise WorkflowSpecError(f"workflow #{n} must be a mapping")
        wf_id, name = raw.get("id"), raw.get("name")
        if not isinstance(wf_id, str) or not _WF_ID.match(wf_id):
            raise WorkflowSpecError(f"workflow #{n}: id must look like 'WF-01'")
        if not isinstance(name, str) or not name.strip():
            raise WorkflowSpecError(f"{wf_id}: name is required")
        steps = raw.get("steps")
        if not isinstance(steps, list) or not steps:
            raise WorkflowSpecError(f"{wf_id}: steps must be a non-empty list")
        result.append(
            Workflow(
                id=wf_id,
                name=name.strip(),
                description=str(raw.get("description", "")).strip(),
                steps=[_parse_step(s, f"{wf_id}.steps[{j}]") for j, s in enumerate(steps)],
            )
        )
    ids = [w.id for w in result]
    if len(set(ids)) != len(ids):
        raise WorkflowSpecError("duplicate workflow ids")
    return result


def load_workflows(path: str | Path) -> list[Workflow]:
    p = Path(path)
    if not p.is_file():
        raise WorkflowSpecError(f"workflow file not found: {p}")
    return parse_workflows(p.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- code generation
def _q(value: str) -> str:
    return json.dumps(value)  # a JSON string literal is a valid, escaped Python literal


def _sub(value: str, i: int | None) -> str:
    return value.replace("{i}", str(i)) if i is not None else value


def _render_step(step: Step, i: int | None = None) -> list[str]:
    a = step.args
    by_id = lambda key: f"page.get_by_test_id({_q(a[key])})"  # noqa: E731
    prefix = a.get("testid_prefix", "")
    first = f"page.locator({_q(f'[data-testid^="{prefix}"]')}).first"
    match step.kind:
        case "goto":
            return [f"page.goto(base_url + {_q(_sub(a['path'], i))})"]
        case "expect_url":
            return [f"expect(page).to_have_url(base_url + {_q(_sub(a['path'], i))})"]
        case "click":
            return [f"{by_id('testid')}.click()"]
        case "fill":
            return [f"{by_id('testid')}.fill({_q(_sub(a['value'], i))})"]
        case "expect_visible":
            return [f"expect({by_id('testid')}).to_be_visible()"]
        case "expect_hidden":
            return [f"expect({by_id('testid')}).to_have_count(0)"]
        case "expect_text":
            return [f"expect({by_id('testid')}).to_have_text({_q(_sub(a['text'], i))})"]
        case "expect_contains":
            return [f"expect({by_id('testid')}).to_contain_text({_q(_sub(a['text'], i))})"]
        case "click_first":
            return [f"{first}.click()"]
        case "expect_first_text":
            return [f"expect({first}).to_have_text({_q(_sub(a['text'], i))})"]
        case _:  # repeat
            lines: list[str] = []
            for k in range(1, a["times"] + 1):
                lines.append(f"# repeat {k}/{a['times']}")
                for inner in step.steps:
                    lines.extend(_render_step(inner, k))
            return lines


def _render_function(wf: Workflow) -> str:
    doc = f"{wf.id}: {wf.name}" + (f" - {wf.description}" if wf.description else "")
    body = [f"    {_q(doc)}"]
    for step in wf.steps:
        body.extend(f"    {line}" for line in _render_step(step))
    return f"def {wf.function_name}(page, base_url):\n" + "\n".join(body) + "\n"


def generate_workflow_tests(workflows: Sequence[Workflow]) -> list[GeneratedTest]:
    """One ``GeneratedTest`` (technique UI) per workflow; ``code`` holds the test function."""
    return [
        GeneratedTest(
            test_id=wf.test_id,
            technique=Technique.UI,
            target_module="web_ui",
            target_function=wf.function_name,
            inputs={},
            expected={"workflow": wf.id, "steps": len(wf.steps)},
            description=f"{wf.id} {wf.name}",
            code=_render_function(wf),
        )
        for wf in workflows
    ]


def write_workflow_file(workflows: Sequence[Workflow], out_path: str | Path) -> str:
    tests = generate_workflow_tests(workflows)
    header = (
        '"""Generated by AutoTestOpt (app/engine/playwright_gen.py) - DO NOT EDIT BY HAND.\n\n'
        f"Workflows: {', '.join(w.id for w in workflows)}. "
        "Regenerate: python -m app.engine.playwright_gen specs/workflows.yaml\n"
        '"""\n\nfrom playwright.sync_api import expect\n'
    )
    source = header + "".join(f"\n\n{t.code}" for t in tests)
    compile(source, str(out_path), "exec")
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return str(path)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.engine.playwright_gen",
        description="Generate Playwright pytest functions from a workflow spec.",
    )
    parser.add_argument("spec", help="workflow spec, e.g. specs/workflows.yaml")
    parser.add_argument("--out", default=DEFAULT_OUT, help="output test file")
    args = parser.parse_args(argv)
    try:
        workflows = load_workflows(args.spec)
        path = write_workflow_file(workflows, args.out)
    except WorkflowSpecError as exc:
        print(f"error: {args.spec}: {exc}", file=sys.stderr)
        return 2
    print(f"{args.spec}: {len(workflows)} workflows -> {path}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
