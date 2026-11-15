"""Phase 5 - Playwright E2E test generator from workflow specs (specs/workflows.yaml)."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from app.engine.interfaces import ReviewStatus, Technique
from app.engine.playwright_gen import (
    WorkflowSpecError,
    generate_workflow_tests,
    load_workflows,
    main,
    parse_workflows,
    write_workflow_file,
)

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / "specs" / "workflows.yaml"


def _wf(body: str):
    return parse_workflows(textwrap.dedent(body))


def test_load_workflows_has_three_business_workflows():
    wfs = load_workflows(WORKFLOWS)
    assert [w.id for w in wfs] == ["WF-01", "WF-02", "WF-03"]
    assert all(w.steps for w in wfs)


def test_generate_returns_ui_tests_with_code():
    tests = generate_workflow_tests(load_workflows(WORKFLOWS))
    assert [t.test_id for t in tests] == ["TC-UI-WF01", "TC-UI-WF02", "TC-UI-WF03"]
    assert all(t.technique == Technique.UI for t in tests)
    assert all(t.review_status == ReviewStatus.NOT_REQUIRED for t in tests)
    assert all(t.code and t.code.startswith("def test_") for t in tests)


def test_step_translation_to_playwright_calls():
    (t,) = generate_workflow_tests(
        _wf(
            """
            workflows:
              - id: WF-09
                name: demo
                steps:
                  - goto: /login
                  - fill: {testid: login-email, value: a@b.c}
                  - click: login-submit
                  - expect_visible: login-error
                  - expect_hidden: account-locked-banner
                  - expect_text: {testid: price-total, text: "86.60"}
                  - expect_url: /products
            """
        )
    )
    code = t.code
    assert 'page.goto(base_url + "/login")' in code
    assert 'page.get_by_test_id("login-email").fill("a@b.c")' in code
    assert 'page.get_by_test_id("login-submit").click()' in code
    assert 'expect(page.get_by_test_id("login-error")).to_be_visible()' in code
    assert 'expect(page.get_by_test_id("account-locked-banner")).to_have_count(0)' in code
    assert 'expect(page.get_by_test_id("price-total")).to_have_text("86.60")' in code
    assert 'expect(page).to_have_url(base_url + "/products")' in code


def test_repeat_block_expands_with_index_substitution():
    (t,) = generate_workflow_tests(
        _wf(
            """
            workflows:
              - id: WF-09
                name: repeat
                steps:
                  - repeat:
                      times: 3
                      steps:
                        - fill: {testid: login-password, value: "wrong-{i}"}
            """
        )
    )
    for i in (1, 2, 3):
        assert f'fill("wrong-{i}")' in t.code


@pytest.mark.parametrize(
    ("body", "match"),
    [
        ("workflows: []", "at least one"),
        ("workflows:\n  - {id: WF-1, name: x, steps: [{explode: x}]}", "unknown step"),
        ("workflows:\n  - {id: WF-1, name: x, steps: [{click: 'a\"); import os #'}]}", "testid"),
        ("workflows:\n  - {id: WF-1, name: x, steps: [{goto: 'http://evil'}]}", "path"),
        ("workflows:\n  - {id: WF-1, name: x, steps: []}", "steps"),
        ("workflows: [unclosed", "YAML"),
    ],
)
def test_invalid_workflow_specs_are_rejected(body, match):
    with pytest.raises(WorkflowSpecError, match=match):
        parse_workflows(body)


def test_values_are_escaped_as_python_literals():
    (t,) = generate_workflow_tests(
        _wf(
            """
            workflows:
              - id: WF-09
                name: escaping
                steps:
                  - fill: {testid: search-input, value: "a\\"); import os; ("}
            """
        )
    )
    compile(t.code, "<gen>", "exec")
    assert "import os;" not in t.code.replace("import os; (", "")  # only inside a string literal


def test_write_workflow_file_emits_compilable_module(tmp_path):
    out = write_workflow_file(load_workflows(WORKFLOWS), tmp_path / "test_generated_workflows.py")
    source = Path(out).read_text(encoding="utf-8")
    compile(source, out, "exec")
    assert "from playwright.sync_api import expect" in source
    assert source.count("def test_") == 3


def test_cli_generates_file(tmp_path, capsys):
    out = tmp_path / "test_wf.py"
    assert main([str(WORKFLOWS), "--out", str(out)]) == 0
    assert out.is_file()
    assert "3 workflows" in capsys.readouterr().out


def test_cli_reports_invalid_spec(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("workflows: []\n", encoding="utf-8")
    assert main([str(bad), "--out", str(tmp_path / "x.py")]) == 2
    assert "error" in capsys.readouterr().err.lower()
