"""Build an indexed catalog of all reusable domain packages & functions under packages/.

Outputs:
  - packages/registry.json (machine-readable index for developers & agents)
  - packages/bci_mcp/building_blocks.py (searchable MCP helper for AI agents)
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
PACKAGES_DIR = ROOT / "packages"


def _inspect_package(pkg_dir: Path) -> Dict[str, Any]:
    funcs: List[Dict[str, Any]] = []
    py_files = sorted(pkg_dir.glob("*.py"))
    pkg_doc = ""
    for pyf in py_files:
        if pyf.name.startswith("test_"):
            continue
        try:
            tree = ast.parse(pyf.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            continue
        if pyf.name == "__init__.py" and not pkg_doc:
            pkg_doc = (ast.get_docstring(tree) or "").strip().splitlines()[0] if ast.get_docstring(tree) else ""
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                doc = (ast.get_docstring(node) or "").strip().splitlines()[0] if ast.get_docstring(node) else ""
                args = [a.arg for a in node.args.args if a.arg != "self"]
                funcs.append(
                    {
                        "name": node.name,
                        "module": f"packages.{pkg_dir.name}.{pyf.stem}",
                        "args": args[:8],
                        "summary": doc[:160],
                    }
                )
    return {
        "package": pkg_dir.name,
        "summary": pkg_doc[:180] or f"Reusable {pkg_dir.name.replace('_', ' ')} building block.",
        "function_count": len(funcs),
        "functions": funcs[:12],
    }


def main() -> None:
    blocks: List[Dict[str, Any]] = []
    for d in sorted(p for p in PACKAGES_DIR.iterdir() if p.is_dir() and not p.name.startswith("_")):
        if not list(d.glob("*.py")):
            continue
        blocks.append(_inspect_package(d))

    registry = {
        "schema_version": "1.0",
        "package_count": len(blocks),
        "total_indexed_functions": sum(b["function_count"] for b in blocks),
        "packages": blocks,
    }
    reg_path = PACKAGES_DIR / "registry.json"
    reg_path.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")

    mcp_helper = '''"""Agent-Ready Building-Block Search & Discovery Helper (backed by packages/registry.json)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "registry.json"


def load_building_blocks_registry() -> Dict[str, Any]:
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


def list_building_blocks(query: str = "", limit: int = 25) -> List[Dict[str, Any]]:
    """Search reusable platform packages and functions by keyword."""
    reg = load_building_blocks_registry()
    q = query.strip().lower()
    hits: List[Dict[str, Any]] = []
    for pkg in reg.get("packages", []):
        if not q or q in pkg["package"].lower() or q in pkg["summary"].lower() or any(
            q in f["name"].lower() or q in f["summary"].lower() for f in pkg.get("functions", [])
        ):
            hits.append(pkg)
            if len(hits) >= limit:
                break
    return hits
'''
    (PACKAGES_DIR / "bci_mcp" / "building_blocks.py").write_text(mcp_helper, encoding="utf-8")
    print(
        json.dumps(
            {
                "status": "OK",
                "package_count": registry["package_count"],
                "total_indexed_functions": registry["total_indexed_functions"],
                "registry_path": str(reg_path),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
