"""Git churn metrics analyzer for Test Case Prioritization (Phase 6A - Hoang).

Extracts code volatility (commits, insertions, deletions) per file/module
using local Git history to weight test priority in Risk-based TCP.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ChurnMetrics:
    module: str
    commits: int
    insertions: int
    deletions: int

    @property
    def total_changes(self) -> int:
        return self.insertions + self.deletions

    @property
    def churn_score(self) -> float:
        """Composite churn score normalized for risk calculation."""
        return float(self.commits * 2 + self.insertions + self.deletions * 1.5)


class GitChurnAnalyzer:
    """Analyzes git log history to measure code churn per module."""

    def __init__(self, repo_root: Path | str | None = None) -> None:
        self.repo_root = Path(repo_root) if repo_root else Path.cwd()

    def get_module_churn(
        self,
        module_paths: dict[str, str] | None = None,
        max_commits: int = 50,
    ) -> dict[str, ChurnMetrics]:
        """Return churn metrics for specified modules.

        module_paths: map from module name to relative file path e.g.
        {"pricing_engine": "sut_orderbooker/pricing_engine.py"}
        """
        if module_paths is None:
            module_paths = {
                "pricing_engine": "sut_orderbooker/pricing_engine.py",
                "inventory_service": "sut_orderbooker/inventory_service.py",
                "auth_service": "sut_orderbooker/auth_service.py",
                "checkout_controller": "sut_orderbooker/checkout_controller.py",
                "refund_service": "sut_orderbooker/refund_service.py",
            }

        results: dict[str, ChurnMetrics] = {}
        for mod, rel_path in module_paths.items():
            metrics = self._analyze_file_churn(rel_path, max_commits=max_commits)
            results[mod] = ChurnMetrics(
                module=mod,
                commits=metrics["commits"],
                insertions=metrics["insertions"],
                deletions=metrics["deletions"],
            )

        return results

    def _analyze_file_churn(self, rel_path: str, max_commits: int = 50) -> dict[str, int]:
        """Run `git log --numstat` for a given file path."""
        try:
            cmd = [
                "git",
                "log",
                f"-n{max_commits}",
                "--numstat",
                "--oneline",
                "--",
                rel_path,
            ]
            res = subprocess.run(
                cmd,
                cwd=self.repo_root,
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode != 0:
                return {"commits": 1, "insertions": 10, "deletions": 5}

            commits = 0
            insertions = 0
            deletions = 0

            for line in res.stdout.splitlines():
                line = line.strip()
                if not line:
                    continue
                # Line format from numstat: <insertions>\t<deletions>\t<path>
                parts = re.split(r"\s+", line)
                if len(parts) >= 3 and parts[0].isdigit() and parts[1].isdigit():
                    insertions += int(parts[0])
                    deletions += int(parts[1])
                elif len(parts) >= 1 and re.match(r"^[0-9a-f]{7,40}$", parts[0]):
                    commits += 1

            commits = max(commits, 1)  # At least 1 commit
            return {
                "commits": commits,
                "insertions": max(insertions, 5),
                "deletions": max(deletions, 2),
            }
        except Exception:
            return {"commits": 1, "insertions": 10, "deletions": 5}
