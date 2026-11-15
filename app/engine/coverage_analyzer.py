"""Coverage analyzer and XML/JSON coverage report parser (Phase 6A - Hoang).

Parses coverage.py outputs to determine line and branch coverage per module,
both before and after test generation and optimization.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ModuleCoverage:
    module: str
    line: float
    branch: float


@dataclass(frozen=True)
class CoverageSummary:
    label: str
    modules: dict[str, ModuleCoverage]
    total_line: float
    total_branch: float


class CoverageAnalyzer:
    """Analyzes and extracts coverage metrics from coverage.xml or coverage.json."""

    @classmethod
    def parse_xml_report(cls, xml_path: Path | str, label: str = "") -> CoverageSummary:
        path = Path(xml_path)
        if not path.is_file():
            raise FileNotFoundError(f"Coverage XML file not found: {path}")

        tree = ET.parse(path)
        root = tree.getroot()

        # Overall line and branch rates
        line_rate = float(root.attrib.get("line-rate", 0.0)) * 100.0
        branch_rate = float(root.attrib.get("branch-rate", 0.0)) * 100.0

        modules: dict[str, ModuleCoverage] = {}

        # Look for packages / classes
        for cls_elem in root.iter("class"):
            filename = cls_elem.attrib.get("filename", "")
            mod_name = Path(filename).stem
            cls_line = float(cls_elem.attrib.get("line-rate", 0.0)) * 100.0
            cls_branch = float(cls_elem.attrib.get("branch-rate", 0.0)) * 100.0
            modules[mod_name] = ModuleCoverage(
                module=mod_name,
                line=round(cls_line, 1),
                branch=round(cls_branch, 1),
            )

        return CoverageSummary(
            label=label or "Test Suite Coverage",
            modules=modules,
            total_line=round(line_rate, 1),
            total_branch=round(branch_rate, 1),
        )

    @classmethod
    def parse_json_report(cls, json_path: Path | str, label: str = "") -> CoverageSummary:
        path = Path(json_path)
        if not path.is_file():
            raise FileNotFoundError(f"Coverage JSON file not found: {path}")

        data = json.loads(path.read_text(encoding="utf-8"))
        totals = data.get("totals", {})
        total_line = float(totals.get("percent_covered", 0.0))
        total_branch = float(totals.get("percent_covered_display", total_line))

        modules: dict[str, ModuleCoverage] = {}
        files = data.get("files", {})
        for filepath, info in files.items():
            mod_name = Path(filepath).stem
            summary = info.get("summary", {})
            line_pct = float(summary.get("percent_covered", 0.0))
            branch_pct = float(summary.get("percent_covered_display", line_pct))
            modules[mod_name] = ModuleCoverage(
                module=mod_name,
                line=round(line_pct, 1),
                branch=round(branch_pct, 1),
            )

        return CoverageSummary(
            label=label or "Test Suite Coverage",
            modules=modules,
            total_line=round(total_line, 1),
            total_branch=round(total_branch, 1),
        )
