"""One-command launcher for NeuroForge OS — prints all interactive URLs and starts gateway.py."""
from __future__ import annotations

import os
import sys
from pathlib import Path

FACTORY_ROOT = Path(__file__).resolve().parent
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from gateway import build_gateway_server


def main() -> None:
    port = int(os.environ.get("PORT", "8200"))
    server, fleet = build_gateway_server("0.0.0.0", port)
    base = f"http://127.0.0.1:{port}"
    print("=" * 72)
    print(f" NeuroForge OS · BCI Startup Factory ({len(fleet)} Startups + 41 MCP Tools)")
    print("=" * 72)
    print(f"  Portal Home              : {base}/")
    print(f"  7-Stage Venture Studio   : {base}/bci-ops/studio")
    print(f"  Pareto Co-Design Studio  : {base}/bci-ops/optimizer")
    print(f"  DP-FedAvg Clinical Mesh  : {base}/bci-ops/federation")
    print(f"  8-Attack Red-Team UI     : {base}/bci-ops/redteam/ui")
    print(f"  Portfolio Matrix UI      : {base}/bci-ops/matrix/ui")
    print(f"  365-Day Patient Twin     : {base}/bci-ops/twin")
    print(f"  Prosthetics & Leaders    : {base}/bci-ops/prosthetics")
    print(f"  Surgical & Fundraising   : {base}/bci-ops/strategy")
    print(f"  4-Layer Architecture     : {base}/bci-ops/architecture")
    print(f"  12-Slide Master Deck     : {base}/deck")
    print(f"  1-Page Executive Brief   : {base}/one-pager")
    print("-" * 72)
    print("  Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down NeuroForge OS cleanly...")
    finally:
        for entry in fleet.values():
            entry["app"].ledger.close()


if __name__ == "__main__":
    main()
