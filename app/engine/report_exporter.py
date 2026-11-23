"""Test Summary Report exporter (Markdown + self-contained HTML) with Matplotlib charts. Phase 6B.

Input: ``experiments/results.json`` written by Phase 6A (schema: docs/CONTRACTS.md 4.12).
Only ``coverage`` is mandatory; missing sections are reported as "Not available in this run."

Section structure follows IEEE 829 / ISO/IEC/IEEE 29119-3 *Test Completion (Summary) Report*;
when the course's Test Report template is published, only ``SECTIONS`` and the two renderers
need to change.

Usage::

    python -m app.engine.report_exporter experiments/results.json --out experiments/reports
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jinja2 import Environment, select_autoescape
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

NA = "Not available in this run."
SECTIONS = (
    "1. Report Identifier",
    "2. Summary",
    "3. Test Items and Environment",
    "4. Test Execution Results",
    "5. Code Coverage (Before vs After Optimization)",
    "6. Test Prioritization (APFD)",
    "7. Defects (Seeded Faults)",
    "8. Exit Criteria Evaluation",
    "9. Conclusion",
    "10. Approvals",
)
LINE_TARGET, BRANCH_TARGET = 80.0, 70.0
STRATEGY_ORDER = ("risk", "greedy", "random", "original")  # fixed entity -> colour slot

# Reference palette (dataviz skill, light mode): categorical slots 1-4 + chart chrome.
SERIES = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100")
BEFORE_COLOR, AFTER_COLOR = "#898781", "#2a78d6"
INK, INK_2, MUTED, GRID, AXIS, SURFACE = (
    "#0b0b0b",
    "#52514e",
    "#898781",
    "#e1e0d9",
    "#c3c2b7",
    "#fcfcfb",
)


class ReportDataError(ValueError):
    """results.json is missing, malformed or inconsistent."""


# --------------------------------------------------------------------------- schema
class _M(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Pct(_M):
    line: float = Field(ge=0, le=100)
    branch: float = Field(ge=0, le=100)


class CoverageSnapshot(_M):
    label: str = ""
    modules: dict[str, Pct] = Field(default_factory=dict)
    total: Pct


class Coverage(_M):
    before: CoverageSnapshot
    after: CoverageSnapshot


class Execution(_M):
    total: int = Field(ge=0)
    passed: int = Field(ge=0)
    failed: int = Field(ge=0)
    skipped: int = Field(default=0, ge=0)
    duration_s: float = Field(default=0.0, ge=0)
    by_technique: dict[str, int] = Field(default_factory=dict)


class Prioritization(_M):
    n_tests: int = Field(gt=0)
    n_faults: int = Field(gt=0)
    first_fault_positions: dict[str, list[int]]
    apfd: dict[str, float]

    @model_validator(mode="after")
    def _consistent(self) -> Prioritization:
        for strategy, positions in self.first_fault_positions.items():
            if len(positions) > self.n_faults:
                raise ValueError(f"{strategy}: more fault positions than n_faults")
            if any(not 1 <= p <= self.n_tests for p in positions):
                raise ValueError(f"{strategy}: fault position outside 1..n_tests")
        return self


class Fault(_M):
    id: str
    module: str = ""
    description: str = ""
    severity: str = "medium"
    detected: bool = False
    detected_by: str | None = None


class Meta(_M):
    title: str = "AutoTestOpt Test Summary Report"
    sut: str = "OrderBooker"
    sut_version: str = ""
    generated_at: str = ""
    commit: str = ""


@dataclass
class CoverageRow:
    module: str
    line_before: float
    line_after: float
    branch_before: float
    branch_after: float

    @property
    def line_delta(self) -> float:
        return round(self.line_after - self.line_before, 1)

    @property
    def branch_delta(self) -> float:
        return round(self.branch_after - self.branch_before, 1)


@dataclass
class Criterion:
    name: str
    target: str
    actual: str
    met: bool | None  # None = could not be evaluated


class ReportData(_M):
    meta: Meta = Field(default_factory=Meta)
    coverage: Coverage
    execution: Execution | None = None
    prioritization: Prioritization | None = None
    faults: list[Fault] = Field(default_factory=list)

    def coverage_rows(self) -> list[CoverageRow]:
        b, a = self.coverage.before, self.coverage.after
        modules = list(dict.fromkeys([*b.modules, *a.modules]))
        zero = Pct(line=0, branch=0)
        rows = [
            CoverageRow(
                m,
                b.modules.get(m, zero).line,
                a.modules.get(m, zero).line,
                b.modules.get(m, zero).branch,
                a.modules.get(m, zero).branch,
            )
            for m in modules
        ]
        rows.append(
            CoverageRow("TOTAL", b.total.line, a.total.line, b.total.branch, a.total.branch)
        )
        return rows


def parse_results(data: dict[str, Any]) -> ReportData:
    try:
        return ReportData.model_validate(data)
    except ValidationError as exc:
        msgs = [
            f"{'.'.join(map(str, e['loc'])) or '<root>'}: {e['msg'].removeprefix('Value error, ')}"
            for e in exc.errors()
        ]
        raise ReportDataError("invalid results data:\n  " + "\n  ".join(msgs)) from exc


def load_results(path: str | Path) -> ReportData:
    p = Path(path)
    if not p.is_file():
        raise ReportDataError(f"results file not found: {p}")
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ReportDataError(f"results file is not valid JSON: {exc}") from exc
    return parse_results(raw)


# --------------------------------------------------------------------------- analysis
def apfd_curve(positions: Sequence[int], n_tests: int, n_faults: int) -> tuple[list, list]:
    """Fraction of faults detected after executing each fraction of the suite (step curve)."""
    xs = [k / n_tests for k in range(n_tests + 1)]
    ys = [sum(1 for p in positions if p <= k) / n_faults for k in range(n_tests + 1)]
    return xs, ys


def _ordered_strategies(names: Sequence[str]) -> list[str]:
    known = [s for s in STRATEGY_ORDER if s in names]
    return known + sorted(s for s in names if s not in STRATEGY_ORDER)


def evaluate_exit_criteria(data: ReportData) -> list[Criterion]:
    total = data.coverage.after.total
    criteria = [
        Criterion(
            f"Line coverage >= {LINE_TARGET:.0f}%",
            f">= {LINE_TARGET:.0f}%",
            f"{total.line:.1f}%",
            total.line >= LINE_TARGET,
        ),
        Criterion(
            f"Branch coverage >= {BRANCH_TARGET:.0f}%",
            f">= {BRANCH_TARGET:.0f}%",
            f"{total.branch:.1f}%",
            total.branch >= BRANCH_TARGET,
        ),
    ]
    p = data.prioritization
    baseline = "random" if p and "random" in p.apfd else "original"
    name = f"APFD(risk) > APFD({baseline})"
    if p and "risk" in p.apfd and baseline in p.apfd:
        risk, base = p.apfd["risk"], p.apfd[baseline]
        criteria.append(Criterion(name, f"> {base:.3f}", f"{risk:.3f}", risk > base))
    else:
        criteria.append(Criterion(name, "risk > baseline", "n/a", None))
    if data.faults:
        found = sum(f.detected for f in data.faults)
        criteria.append(
            Criterion(
                "All seeded faults detected",
                f"{len(data.faults)}/{len(data.faults)}",
                f"{found}/{len(data.faults)}",
                found == len(data.faults),
            )
        )
    if data.execution:
        e = data.execution
        criteria.append(
            Criterion(
                "No failing tests on the golden SUT",
                "0 failed",
                f"{e.failed} failed",
                e.failed == 0,
            )
        )
    return criteria


# --------------------------------------------------------------------------- charts
def _style_axes(ax) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=9, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def render_charts(data: ReportData, out_dir: str | Path) -> dict[str, str]:
    """Write PNG charts into ``out_dir`` and return {"coverage": path, "apfd": path?}."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    charts: dict[str, str] = {}
    rows = data.coverage_rows()
    labels = [r.module for r in rows]
    x = range(len(rows))
    width = 0.38

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True, facecolor=SURFACE)
    for ax, metric in zip(axes, ("line", "branch"), strict=True):
        before = [getattr(r, f"{metric}_before") for r in rows]
        after = [getattr(r, f"{metric}_after") for r in rows]
        bars_b = ax.bar(
            [i - width / 2 for i in x],
            before,
            width - 0.03,
            color=BEFORE_COLOR,
            label=data.coverage.before.label or "Before",
        )
        bars_a = ax.bar(
            [i + width / 2 for i in x],
            after,
            width - 0.03,
            color=AFTER_COLOR,
            label=data.coverage.after.label or "After",
        )
        for bars in (bars_b, bars_a):
            ax.bar_label(bars, fmt="%.0f", fontsize=8, color=INK_2, padding=2)
        _style_axes(ax)
        ax.set_title(f"{metric.capitalize()} coverage (%)", color=INK, fontsize=11, loc="left")
        ax.set_xticks(list(x), labels, rotation=20, ha="right", color=INK_2)
        ax.set_ylim(0, 108)
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.suptitle(
        "Coverage before vs after optimization", color=INK, fontsize=13, x=0.01, y=0.98, ha="left"
    )
    fig.legend(
        handles,
        legend_labels,
        frameon=False,
        fontsize=9,
        ncol=2,
        labelcolor=INK_2,
        loc="upper left",
        bbox_to_anchor=(0.01, 0.93),
    )
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    charts["coverage"] = str(out / "coverage_before_after.png")
    fig.savefig(charts["coverage"], dpi=150, facecolor=SURFACE)
    plt.close(fig)

    p = data.prioritization
    if p:
        fig, ax = plt.subplots(figsize=(7.5, 4.5), facecolor=SURFACE)
        strategies = _ordered_strategies(list(p.first_fault_positions))
        style_map = {
            "risk": (3.0, "-"),
            "greedy": (2.2, "--"),
            "random": (1.8, "-"),
            "original": (1.8, ":"),
        }
        for i, strategy in enumerate(strategies):
            xs, ys = apfd_curve(p.first_fault_positions[strategy], p.n_tests, p.n_faults)
            apfd = p.apfd.get(strategy)
            label = f"{strategy} (APFD {apfd:.3f})" if apfd is not None else strategy
            color = SERIES[i % len(SERIES)] if i < len(SERIES) else MUTED
            lw, ls = style_map.get(strategy, (2.0, "-"))
            ax.step(xs, ys, where="post", linewidth=lw, linestyle=ls, color=color, label=label)
        _style_axes(ax)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.05)
        ax.set_xlabel("Fraction of test suite executed", color=INK_2, fontsize=9)
        ax.set_ylabel("Fraction of faults detected", color=INK_2, fontsize=9)
        ax.set_title(
            "Fault detection by prioritization strategy", color=INK, fontsize=12, loc="left"
        )
        ax.legend(frameon=False, fontsize=9, loc="lower right", labelcolor=INK_2)
        fig.tight_layout()
        charts["apfd"] = str(out / "apfd_curves.png")
        fig.savefig(charts["apfd"], dpi=150, facecolor=SURFACE)
        plt.close(fig)
    return charts


# --------------------------------------------------------------------------- shared content
def _signed(v: float) -> str:
    return f"{v:+.1f}"


def _mark(met: bool | None) -> str:
    return {True: "MET", False: "NOT MET", None: "NOT EVALUATED"}[met]


def _conclusion(data: ReportData, criteria: list[Criterion]) -> str:
    total = next(r for r in data.coverage_rows() if r.module == "TOTAL")
    met = sum(c.met is True for c in criteria)
    text = (
        f"Optimization raised total line coverage from {total.line_before:.1f}% to "
        f"{total.line_after:.1f}% ({_signed(total.line_delta)} pts) and branch coverage from "
        f"{total.branch_before:.1f}% to {total.branch_after:.1f}% "
        f"({_signed(total.branch_delta)} pts). {met} of {len(criteria)} exit criteria are met."
    )
    p = data.prioritization
    if p and p.apfd:
        best = max(p.apfd, key=p.apfd.get)
        text += f" The best prioritization strategy is '{best}' (APFD {p.apfd[best]:.3f})."
    return text


def _context(data: ReportData, figures: dict[str, str]) -> dict[str, Any]:
    criteria = evaluate_exit_criteria(data)
    p = data.prioritization
    return {
        "d": data,
        "sections": SECTIONS,
        "rows": data.coverage_rows(),
        "criteria": criteria,
        "strategies": _ordered_strategies(list(p.apfd)) if p else [],
        "conclusion": _conclusion(data, criteria),
        "figures": figures,
        "na": NA,
        "signed": _signed,
        "mark": _mark,
        "detected": sum(f.detected for f in data.faults),
    }


# --------------------------------------------------------------------------- Markdown
def _md_table(header: Sequence[str], rows: Sequence[Sequence[Any]]) -> list[str]:
    def cell(v: Any) -> str:
        return str(v).replace("|", "\\|").replace("\n", " ")

    lines = ["| " + " | ".join(header) + " |", "|" + "|".join(" --- " for _ in header) + "|"]
    lines += ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]
    return lines


def render_markdown(data: ReportData, figures: dict[str, str]) -> str:
    c = _context(data, figures)
    m, e, p = data.meta, data.execution, data.prioritization
    s = SECTIONS
    out = [f"# {m.title}", ""]
    out += [f"## {s[0]}", ""]
    out += _md_table(
        ["Item", "Value"],
        [
            ["System under test", f"{m.sut} {m.sut_version}".strip()],
            ["Generated at", m.generated_at or "-"],
            ["Commit", m.commit or "-"],
            ["Produced by", "AutoTestOpt report_exporter"],
        ],
    )
    out += ["", f"## {s[1]}", "", c["conclusion"], ""]
    out += [f"## {s[2]}", ""]
    out += [
        f"- **Before:** {data.coverage.before.label or 'baseline suite'}",
        f"- **After:** {data.coverage.after.label or 'optimized suite'}",
        "- **Tools:** pytest, coverage.py (line + branch), Playwright (Chromium), GitHub Actions",
        "",
    ]
    out += [f"## {s[3]}", ""]
    if e:
        out += _md_table(
            ["Total", "Passed", "Failed", "Skipped", "Duration (s)"],
            [[e.total, e.passed, e.failed, e.skipped, f"{e.duration_s:.1f}"]],
        )
        if e.by_technique:
            out += ["", "Test cases by design technique:", ""]
            out += _md_table(["Technique", "Tests"], list(e.by_technique.items()))
    else:
        out.append(NA)
    out += ["", f"## {s[4]}", ""]
    out += _md_table(
        [
            "Module",
            "Line before",
            "Line after",
            "Δ line",
            "Branch before",
            "Branch after",
            "Δ branch",
        ],
        [
            [
                r.module,
                f"{r.line_before:.1f}",
                f"{r.line_after:.1f}",
                _signed(r.line_delta),
                f"{r.branch_before:.1f}",
                f"{r.branch_after:.1f}",
                _signed(r.branch_delta),
            ]
            for r in c["rows"]
        ],
    )
    if "coverage" in figures:
        out += ["", f"![Coverage before vs after]({figures['coverage']})"]
    out += ["", f"## {s[5]}", ""]
    if p:
        out += _md_table(
            ["Strategy", "APFD", "Faults detected"],
            [
                [k, f"{p.apfd[k]:.3f}", f"{len(p.first_fault_positions.get(k, []))}/{p.n_faults}"]
                for k in c["strategies"]
            ],
        )
        out += ["", f"Suite size: {p.n_tests} tests, {p.n_faults} seeded faults."]
        if "apfd" in figures:
            out += ["", f"![APFD curves]({figures['apfd']})"]
    else:
        out.append(NA)
    out += ["", f"## {s[6]}", ""]
    if data.faults:
        out.append(f"Detected {c['detected']} of {len(data.faults)} seeded faults.")
        out.append("")
        out += _md_table(
            ["ID", "Module", "Severity", "Description", "Detected", "Detected by"],
            [
                [
                    f.id,
                    f.module,
                    f.severity,
                    f.description,
                    "yes" if f.detected else "NO",
                    f.detected_by or "-",
                ]
                for f in data.faults
            ],
        )
    else:
        out.append(NA)
    out += ["", f"## {s[7]}", ""]
    out += _md_table(
        ["Criterion", "Target", "Actual", "Result"],
        [[x.name, x.target, x.actual, _mark(x.met)] for x in c["criteria"]],
    )
    out += ["", f"## {s[8]}", "", c["conclusion"], ""]
    out += [f"## {s[9]}", ""]
    out += _md_table(
        ["Role", "Name", "Signature / Date"],
        [
            ["Test lead", "", ""],
            ["Reviewer", "", ""],
            ["Instructor", "", ""],
        ],
    )
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- HTML
_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ d.meta.title }}</title>
<style>
  :root { --ink:#0b0b0b; --ink2:#52514e; --muted:#898781; --line:#e1e0d9; --surface:#fcfcfb;
          --page:#f9f9f7; --ok:#006300; --bad:#b42318; }
  body { margin:0; background:var(--page); color:var(--ink);
         font:15px/1.55 "Times New Roman", Times, serif; }
  main { max-width:960px; margin:0 auto; padding:32px 16px 64px; }
  h1 { font-size:28px; margin:0 0 4px; } h2 { font-size:20px; margin:36px 0 10px;
       border-bottom:1px solid var(--line); padding-bottom:4px; }
  .sub { color:var(--ink2); margin:0 0 24px; }
  table { width:100%; border-collapse:collapse; background:var(--surface); margin:8px 0 12px;
          font-variant-numeric:tabular-nums; }
  th, td { text-align:left; padding:6px 10px; border-bottom:1px solid var(--line); }
  th { color:var(--ink2); font-weight:600; }
  td.num, th.num { text-align:right; }
  .met { color:var(--ok); font-weight:600; } .notmet { color:var(--bad); font-weight:600; }
  .na { color:var(--muted); font-style:italic; }
  figure { margin:12px 0; }
  figure img { max-width:100%; height:auto; border:1px solid var(--line); }
  figcaption { color:var(--ink2); font-size:13px; }
  .tablewrap { overflow-x:auto; }
</style>
</head>
<body><main>
<h1>{{ d.meta.title }}</h1>
<p class="sub">{{ d.meta.sut }} {{ d.meta.sut_version }} · {{ d.meta.generated_at }}</p>

<h2>{{ sections[0] }}</h2>
<table><tbody>
<tr><th>System under test</th><td>{{ d.meta.sut }} {{ d.meta.sut_version }}</td></tr>
<tr><th>Generated at</th><td>{{ d.meta.generated_at or "-" }}</td></tr>
<tr><th>Commit</th><td>{{ d.meta.commit or "-" }}</td></tr>
<tr><th>Produced by</th><td>AutoTestOpt report_exporter</td></tr>
</tbody></table>

<h2>{{ sections[1] }}</h2>
<p>{{ conclusion }}</p>

<h2>{{ sections[2] }}</h2>
<ul>
<li><strong>Before:</strong> {{ d.coverage.before.label or "baseline suite" }}</li>
<li><strong>After:</strong> {{ d.coverage.after.label or "optimized suite" }}</li>
<li><strong>Tools:</strong> pytest, coverage.py (line + branch), Playwright (Chromium),
GitHub Actions</li>
</ul>

<h2>{{ sections[3] }}</h2>
{% if d.execution %}{% set e = d.execution %}
<table><thead><tr><th class="num">Total</th><th class="num">Passed</th><th class="num">Failed</th>
<th class="num">Skipped</th><th class="num">Duration (s)</th></tr></thead>
<tbody><tr><td class="num">{{ e.total }}</td><td class="num">{{ e.passed }}</td>
<td class="num">{{ e.failed }}</td><td class="num">{{ e.skipped }}</td>
<td class="num">{{ "%.1f"|format(e.duration_s) }}</td></tr></tbody></table>
{% if e.by_technique %}
<table><thead><tr><th>Technique</th><th class="num">Tests</th></tr></thead><tbody>
{% for k, v in e.by_technique.items() %}<tr><td>{{ k }}</td><td class="num">{{ v }}</td></tr>
{% endfor %}</tbody></table>{% endif %}
{% else %}<p class="na">{{ na }}</p>{% endif %}

<h2>{{ sections[4] }}</h2>
<div class="tablewrap"><table><thead><tr><th>Module</th><th class="num">Line before</th>
<th class="num">Line after</th><th class="num">Δ line</th><th class="num">Branch before</th>
<th class="num">Branch after</th><th class="num">Δ branch</th></tr></thead><tbody>
{% for r in rows %}<tr><td>{{ r.module }}</td>
<td class="num">{{ "%.1f"|format(r.line_before) }}</td>
<td class="num">{{ "%.1f"|format(r.line_after) }}</td>
<td class="num">{{ signed(r.line_delta) }}</td>
<td class="num">{{ "%.1f"|format(r.branch_before) }}</td>
<td class="num">{{ "%.1f"|format(r.branch_after) }}</td>
<td class="num">{{ signed(r.branch_delta) }}</td></tr>
{% endfor %}</tbody></table></div>
{% if figures.coverage %}<figure><img alt="Coverage before vs after optimization"
src="data:image/png;base64,{{ figures.coverage }}"><figcaption>Figure 1. Line and branch
coverage per module, before vs after optimization.</figcaption></figure>{% endif %}

<h2>{{ sections[5] }}</h2>
{% if d.prioritization %}{% set p = d.prioritization %}
<table><thead><tr><th>Strategy</th><th class="num">APFD</th><th class="num">Faults detected</th>
</tr></thead><tbody>
{% for k in strategies %}<tr><td>{{ k }}</td><td class="num">{{ "%.3f"|format(p.apfd[k]) }}</td>
<td class="num">{{ (p.first_fault_positions.get(k) or [])|length }}/{{ p.n_faults }}</td></tr>
{% endfor %}</tbody></table>
<p>Suite size: {{ p.n_tests }} tests, {{ p.n_faults }} seeded faults.</p>
{% if figures.apfd %}<figure><img alt="APFD fault detection curves"
src="data:image/png;base64,{{ figures.apfd }}"><figcaption>Figure 2. Cumulative fraction of
faults detected per strategy.</figcaption></figure>{% endif %}
{% else %}<p class="na">{{ na }}</p>{% endif %}

<h2>{{ sections[6] }}</h2>
{% if d.faults %}
<p>Detected {{ detected }} of {{ d.faults|length }} seeded faults.</p>
<div class="tablewrap"><table><thead><tr><th>ID</th><th>Module</th><th>Severity</th>
<th>Description</th><th>Detected</th><th>Detected by</th></tr></thead><tbody>
{% for f in d.faults %}<tr><td>{{ f.id }}</td><td>{{ f.module }}</td><td>{{ f.severity }}</td>
<td>{{ f.description }}</td>
<td class="{{ 'met' if f.detected else 'notmet' }}">{{ "yes" if f.detected else "NO" }}</td>
<td>{{ f.detected_by or "-" }}</td></tr>
{% endfor %}</tbody></table></div>
{% else %}<p class="na">{{ na }}</p>{% endif %}

<h2>{{ sections[7] }}</h2>
<table><thead><tr><th>Criterion</th><th>Target</th><th>Actual</th><th>Result</th></tr></thead>
<tbody>{% for x in criteria %}<tr><td>{{ x.name }}</td><td>{{ x.target }}</td>
<td>{{ x.actual }}</td><td class="{{ 'met' if x.met else ('notmet' if x.met is false else 'na') }}">
{{ mark(x.met) }}</td></tr>{% endfor %}</tbody></table>

<h2>{{ sections[8] }}</h2>
<p>{{ conclusion }}</p>

<h2>{{ sections[9] }}</h2>
<table><thead><tr><th>Role</th><th>Name</th><th>Signature / Date</th></tr></thead><tbody>
<tr><td>Test lead</td><td></td><td></td></tr><tr><td>Reviewer</td><td></td><td></td></tr>
<tr><td>Instructor</td><td></td><td></td></tr></tbody></table>
</main></body></html>
"""


def render_html(data: ReportData, figures_b64: dict[str, str]) -> str:
    env = Environment(autoescape=select_autoescape(default=True, default_for_string=True))
    return env.from_string(_HTML).render(**_context(data, figures_b64))


# --------------------------------------------------------------------------- exports
def export_markdown(data: ReportData, out_dir: str | Path, filename: str = "test_report.md") -> str:
    out = Path(out_dir)
    charts = render_charts(data, out / "figures")
    rel = {k: f"figures/{Path(v).name}" for k, v in charts.items()}
    path = out / filename
    path.write_text(render_markdown(data, rel), encoding="utf-8")
    return str(path)


def export_html(data: ReportData, out_dir: str | Path, filename: str = "test_report.html") -> str:
    """Self-contained HTML (charts embedded as base64 PNG) - safe to e-mail or attach."""
    out = Path(out_dir)
    charts = render_charts(data, out / "figures")
    b64 = {k: base64.b64encode(Path(v).read_bytes()).decode("ascii") for k, v in charts.items()}
    path = out / filename
    path.write_text(render_html(data, b64), encoding="utf-8")
    return str(path)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.engine.report_exporter",
        description="Export the Test Summary Report (Markdown + HTML) from results.json.",
    )
    parser.add_argument("results", help="experiments/results.json")
    parser.add_argument("--out", default="experiments/reports", help="output directory")
    args = parser.parse_args(argv)
    try:
        data = load_results(args.results)
        md = export_markdown(data, args.out)
        html = export_html(data, args.out)
    except ReportDataError as exc:
        print(f"error: {args.results}: {exc}", file=sys.stderr)
        return 2
    print(f"report: {md}\nreport: {html}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
