"""Upgrade all 15 hardware studio workbenches (apps/*/app.html) non-destructively with the
NeuroForge Commercial Team Actions Bar (Save to Team Workspace, Print PDF, Workspace & API Keys)."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from upgrade_legacy_46_commercial_bar import MARKER, _snippet  # noqa: E402


def main() -> None:
    upgraded = []
    for p in sorted((ROOT / "apps").iterdir()):
        if not p.is_dir():
            continue
        app_html = p / "app.html"
        if not app_html.is_file():
            continue
        txt = app_html.read_text(encoding="utf-8")
        if MARKER in txt:
            upgraded.append(p.name)
            continue
        pos = txt.rfind("</body>")
        if pos == -1:
            continue
        app_html.write_text(txt[:pos] + _snippet(p.name) + txt[pos:], encoding="utf-8")
        upgraded.append(p.name)
    print(json.dumps({"status": "OK", "hardware_studios_upgraded": len(upgraded), "slugs": upgraded}, indent=2))


if __name__ == "__main__":
    main()
