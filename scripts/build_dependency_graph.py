"""Build packages/dependency_graph.json mapping every shared package to impacted startups & 6-dim QA suites."""
from __future__ import annotations

import ast
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set

ROOT = Path(__file__).resolve().parents[1]


def _imported_packages(py_path: Path) -> Set[str]:
    pkgs: Set[str] = set()
    try:
        tree = ast.parse(py_path.read_text(encoding="utf-8", errors="ignore"))
    except SyntaxError:
        return pkgs
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("packages."):
            parts = node.module.split(".")
            if len(parts) >= 2:
                pkgs.add(f"packages.{parts[1]}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("packages."):
                    parts = alias.name.split(".")
                    if len(parts) >= 2:
                        pkgs.add(f"packages.{parts[1]}")
    return pkgs


def build_dependency_graph() -> Dict[str, object]:
    pkg_to_startups: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    startup_to_pkgs: Dict[str, List[str]] = {}

    for kind, base_dir, test_dir in (
        ("hardware_studio", ROOT / "apps", ROOT / "tests" / "startups"),
        ("product", ROOT / "products", ROOT / "tests" / "products"),
    ):
        for d in sorted(p for p in base_dir.iterdir() if p.is_dir() and (p / "server.py").is_file()):
            slug = d.name
            imports = sorted(_imported_packages(d / "server.py"))
            if kind == "product":
                if "products._shared_saas" not in imports:
                    imports.append("products._shared_saas")
            else:
                if "packages.kernel" not in imports:
                    imports.append("packages.kernel")
            suite = str((test_dir / f"test_{slug}_full_suite.py").relative_to(ROOT)).replace("\\", "/")
            startup_to_pkgs[slug] = imports
            for pkg in imports:
                pkg_to_startups[pkg].append({"slug": slug, "kind": kind, "test_suite": suite})

    graph = {
        "schema_version": "1.0",
        "startup_count": len(startup_to_pkgs),
        "package_nodes": len(pkg_to_startups),
        "package_to_startups": dict(sorted(pkg_to_startups.items())),
        "startup_to_packages": dict(sorted(startup_to_pkgs.items())),
    }
    out_path = ROOT / "packages" / "dependency_graph.json"
    out_path.write_text(json.dumps(graph, indent=2) + "\n", encoding="utf-8")
    return graph


def find_impacted_startups(changed_path: str) -> Dict[str, object]:
    graph_path = ROOT / "packages" / "dependency_graph.json"
    if not graph_path.is_file():
        graph = build_dependency_graph()
    else:
        graph = json.loads(graph_path.read_text(encoding="utf-8"))

    norm = changed_path.replace("\\", "/").lstrip("./")
    p2s = graph["package_to_startups"]
    impacted: Dict[str, Dict[str, str]] = {}

    if norm.startswith("packages/"):
        parts = norm.split("/")
        if len(parts) >= 2:
            key = f"packages.{parts[1]}"
            for item in p2s.get(key, []):
                impacted[item["slug"]] = item
    elif norm in ("products/_shared_saas.py", "server/middleware.py"):
        for item in p2s.get("products._shared_saas", []):
            impacted[item["slug"]] = item
    elif norm.startswith("apps/"):
        slug = norm.split("/")[1]
        impacted[slug] = {"slug": slug, "kind": "hardware_studio", "test_suite": f"tests/startups/test_{slug}_full_suite.py"}
    elif norm.startswith("products/"):
        slug = norm.split("/")[1]
        impacted[slug] = {"slug": slug, "kind": "product", "test_suite": f"tests/products/test_{slug}_full_suite.py"}

    rows = sorted(impacted.values(), key=lambda x: x["slug"])
    return {
        "changed_path": norm,
        "impacted_count": len(rows),
        "impacted_startups": rows,
        "test_suites": [r["test_suite"] for r in rows],
    }


if __name__ == "__main__":
    g = build_dependency_graph()
    print(json.dumps({"status": "OK", "startup_count": g["startup_count"], "package_nodes": g["package_nodes"]}, indent=2))
