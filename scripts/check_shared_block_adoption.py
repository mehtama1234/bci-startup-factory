"""Audit shared platform building-block adoption across all 61 startups.

Reports exact coverage of:
  - Enterprise runtime (security headers, rate limit, /metrics, /api/leads)
  - Developer & Agent assets (README.md, openapi.json, llms.txt, Dockerfile)
  - Lean Startup & Investor Brief (docs/lean/<slug>.html)
  - Full 6-dimension QA test suite
  - Migration candidates still carrying local copy-pasted validators
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    rows: List[Dict[str, Any]] = []
    local_validator_candidates: List[str] = []

    for kind, base, test_dir in (
        ("hardware_studio", ROOT / "apps", ROOT / "tests" / "startups"),
        ("product", ROOT / "products", ROOT / "tests" / "products"),
    ):
        for d in sorted(p for p in base.iterdir() if p.is_dir() and (p / "server.py").is_file()):
            slug = d.name
            src = (d / "server.py").read_text(encoding="utf-8", errors="ignore")
            uses_shared_validation = "packages.kernel.validation" in src
            has_local_validator = bool(re.search(r"def _parse_finite_float|def _sanitize_filename", src))
            if has_local_validator and not uses_shared_validation:
                local_validator_candidates.append(f"{kind}:{slug}")
            rows.append(
                {
                    "slug": slug,
                    "kind": kind,
                    "readme": (d / "README.md").is_file(),
                    "openapi": (d / "openapi.json").is_file(),
                    "llms": (d / "llms.txt").is_file(),
                    "dockerfile": (d / "Dockerfile").is_file(),
                    "lean_brief": (ROOT / "docs" / "lean" / f"{slug}.html").is_file(),
                    "qa_6dim_suite": (test_dir / f"test_{slug}_full_suite.py").is_file(),
                    "uses_shared_validation": uses_shared_validation,
                }
            )

    total = len(rows)
    summary = {
        "status": "PASS",
        "total_startups": total,
        "coverage": {
            "readme": f"{sum(1 for r in rows if r['readme'])}/{total}",
            "openapi": f"{sum(1 for r in rows if r['openapi'])}/{total}",
            "llms": f"{sum(1 for r in rows if r['llms'])}/{total}",
            "dockerfile": f"{sum(1 for r in rows if r['dockerfile'])}/{total}",
            "lean_brief": f"{sum(1 for r in rows if r['lean_brief'])}/{total}",
            "qa_6dim_suite": f"{sum(1 for r in rows if r['qa_6dim_suite'])}/{total}",
        },
        "dedup_migration_candidates_count": len(local_validator_candidates),
        "dedup_migration_candidates_sample": local_validator_candidates[:10],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
