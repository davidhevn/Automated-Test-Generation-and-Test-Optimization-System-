from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

REQUIRED_DIRS = [
    "app/models",
    "app/engine",
    "app/api",
    "app/web",
    "sut_orderbooker/web_ui",
    "specs",
    "tests/platform",
    "tests/baseline_manual",
    "tests/generated_unit",
    "tests/e2e_playwright/pages",
    "experiments",
    "docs",
    ".github/workflows",
]

REQUIRED_FILES = [
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    ".env.example",
    ".gitignore",
    "README.md",
    "CONTRIBUTING.md",
    "docs/PROJECT_PLAN.md",
    "docs/CONTRACTS.md",
    "docs/PROGRESS.md",
    "docs/TDD_LOG.md",
    ".github/workflows/autotestopt-ci.yml",
    ".github/PULL_REQUEST_TEMPLATE.md",
    "app/engine/interfaces.py",
    "app/engine/spec_parser.py",
    "app/engine/combinatorial_gen.py",
    "app/engine/ai_synthesizer.py",
    "app/engine/playwright_gen.py",
    "app/engine/git_churn.py",
    "app/engine/risk_prioritizer.py",
    "app/engine/coverage_analyzer.py",
    "app/engine/report_exporter.py",
    "sut_orderbooker/faults.py",
    "specs/pricing.spec.yaml",
]


@pytest.mark.parametrize("rel", REQUIRED_DIRS)
def test_required_directory_exists(rel):
    assert (ROOT / rel).is_dir()


@pytest.mark.parametrize("rel", REQUIRED_FILES)
def test_required_file_exists(rel):
    assert (ROOT / rel).is_file()


@pytest.mark.parametrize("pkg", ["app", "app/models", "app/engine", "app/api", "sut_orderbooker"])
def test_python_packages_have_init(pkg):
    assert (ROOT / pkg / "__init__.py").is_file()


def test_secrets_are_git_ignored():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    for pattern in (".env", ".venv/", "*.db", "htmlcov/", "coverage.xml"):
        assert pattern in ignore


def test_env_example_has_no_real_key():
    for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        if line.startswith("GEMINI_API_KEY="):
            assert line == "GEMINI_API_KEY="


@pytest.mark.parametrize("name", ["requirements.txt", "requirements-dev.txt"])
def test_dependencies_are_pinned_with_double_equals(name):
    for raw in (ROOT / name).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "-r ")):
            continue
        assert "==" in line, f"{name}: '{line}' is not pinned with =="


def test_pytest_console_script_can_import_project_packages():
    """Regression: CI runs the bare `pytest` command, which does not add the CWD to sys.path."""
    import tomllib

    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "." in config["tool"]["pytest"]["ini_options"]["pythonpath"]
