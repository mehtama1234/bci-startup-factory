"""Seed a realistic investor/team Demo Workspace into the Sense.Silicon SQLite store."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from packages import bci_platform_store as pstore


def main() -> None:
    res = pstore.bootstrap_demo_workspace()
    print(json.dumps({"ok": res.get("ok"), "user": res.get("user"), "runs_seeded": res.get("runs_seeded")}, indent=2))


if __name__ == "__main__":
    main()
