"""Generate zero-drift docs/REPO_MAP.md directly from live code introspection."""
from __future__ import annotations

import sys
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from cli.bci_factory import inspect_bci_apps
from packages.bci_mcp import list_mcp_tools


def generate_repo_map() -> Path:
    apps = inspect_bci_apps()
    mcp = list_mcp_tools()
    bci_pkgs = sorted(p.name for p in (FACTORY_ROOT / "packages").iterdir() if p.is_dir() and p.name.startswith("bci_"))

    lines = [
        "# NeuroForge OS — Live Zero-Drift Repository Map",
        "",
        f"> Auto-generated from live code introspection by `scripts/generate_repo_map.py`.",
        f"> **Live Counts:** `{len(bci_pkgs)}` Layer 3 BCI packages · `{mcp['tool_count']}` MCP tools · `{len(apps)}` Reference BCI Startups · `13` Signed Data Room documents per startup.",
        "",
        "## 1. Layer 3 BCI Domain Factory Packages (`packages/bci_*`)",
        "",
    ]
    for pkg in bci_pkgs:
        files = sorted(f.name for f in (FACTORY_ROOT / "packages" / pkg).glob("*.py") if f.name != "__init__.py")
        lines.append(f"- `packages/{pkg}/` — {', '.join(f'`{f}`' for f in files)}")

    lines += ["", f"## 2. All {mcp['tool_count']} BCI MCP Tools (HTTP `/mcp/call` & Stdio `cli/bci_mcp_stdio.py`)", "", "| # | Tool Name | Category | Description |", "| :---: | :--- | :--- | :--- |"]
    for i, t in enumerate(mcp["tools"], 1):
        lines.append(f"| {i} | `{t['name']}` | `{t['category']}` | {t['description']} |")

    lines += ["", f"## 3. Reference BCI Startup Fleet (`apps/`, {len(apps)} Complete)", "", "| # | Startup | Slug | Modality | Regulatory Class | Files |", "| :---: | :--- | :--- | :--- | :--- | :---: |"]
    for i, a in enumerate(apps, 1):
        lines.append(f"| {i} | **{a['name']}** | `/{a['slug']}/` | `{a['modality']}` | {a['device_class']} | `{a['files_present']}/{a['files_required']}` |")

    out = FACTORY_ROOT / "docs" / "REPO_MAP.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    p = generate_repo_map()
    print(f"Generated {p}")
