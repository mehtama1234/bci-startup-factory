"""Sync flagship executive publications & README to live NeuroForge OS platform counts."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from packages.bci_mcp.server import MCP_TOOL_SPECS


def sync_all() -> dict:
    bci_pkgs = sorted(p.name for p in (ROOT / "packages").iterdir() if p.is_dir() and p.name.startswith("bci_"))
    startups = sorted(p.name for p in (ROOT / "apps").iterdir() if p.is_dir() and (p / "server.py").is_file())
    n_pkgs = len(bci_pkgs)
    n_tools = len(MCP_TOOL_SPECS)
    n_apps = len(startups)

    targets = [
        ROOT / "docs" / "NEUROFORGE_WHITEPAPER.html",
        ROOT / "docs" / "NEUROFORGE_DECK.html",
        ROOT / "docs" / "ONE_PAGER.html",
        ROOT / "docs" / "SIGNAL_DESK.html",
        ROOT / "docs" / "MCP_EXPLORER.html",
    ]
    updated = []
    for path in targets:
        if not path.is_file():
            continue
        txt = path.read_text(encoding="utf-8")
        new_txt = re.sub(r"\b(?:69|70|72|74|78|80|82|86|88|92|94|98|100|104|106|110|112|118|120|122|124|126|128|130|132|134|136|140|143|146|150|153|156|160|163|166|170|173|176|180|183|186|188)\s+BCI MCP [Tt]ools", f"{n_tools} BCI MCP Tools", txt)
        new_txt = re.sub(r"\b(?:69|70|72|74|78|80|82|86|88|92|94|98|100|104|106|110|112|118|120|122|124|126|128|130|132|134|136|140|143|146|150|153|156|160|163|166|170|173|176|180|183|186|188)\s+MCP [Tt]ools", f"{n_tools} MCP Tools", new_txt)
        new_txt = re.sub(r"\b(?:122|124|126|128|130|132|134|136|140|143|146|150|153|156|160|163|166|170|173|176|180|183|186|188)-Tool", f"{n_tools}-Tool", new_txt)
        new_txt = re.sub(r"\b(?:68|69|70|72|74|80|86|92|98|104|110|112|114|116|118|120|122|124|126|128|132|135|138|142|145|148|151|154|157|160|163|166|170|173|176|179)\s+bci_\*\s+packages", f"{n_pkgs} bci_* packages", new_txt)
        new_txt = re.sub(r"\b(?:68|69|70|72|74|80|86|92|98|104|110|112|114|116|118|120|122|124|126|128|132|135|138|142|145|148|151|154|157|160|163|166|170|173|176|179)\s+Layer 3 BCI [Pp]ackages", f"{n_pkgs} Layer 3 BCI Packages", new_txt)
        if new_txt != txt:
            path.write_text(new_txt, encoding="utf-8")
            updated.append(path.name)

    summary = {
        "schema": "neuroforge.pub_sync.v1",
        "bci_packages_count": n_pkgs,
        "mcp_tools_count": n_tools,
        "flagship_startups_count": n_apps,
        "files_updated": updated,
    }
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    sync_all()
