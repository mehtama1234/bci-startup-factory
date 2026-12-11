"""Build the zero-backend GitHub Pages showcase site in site/."""
from __future__ import annotations

import json
import sys
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_showcase import build_static_showcase_site

if __name__ == "__main__":
    m = build_static_showcase_site()
    print(json.dumps(m, indent=2))
