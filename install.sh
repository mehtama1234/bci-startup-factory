#!/usr/bin/env bash
set -euo pipefail

echo "=== NeuroForge OS One-Command Installer (macOS / Linux) ==="
python3 -c 'import sys; assert sys.version_info >= (3, 10), "Python 3.10+ is required"'
python3 -m pip install --upgrade pip >/dev/null 2>&1 || true
python3 -m pip install -e .

echo ""
echo "Running offline 24-verifier self-test..."
neuroforge suite --group all >/dev/null
echo "PASS: All 24 NeuroForge verifiers passed offline!"
echo ""
echo "Next steps:"
echo "  1. Start local web portal & API:  python3 gateway.py"
echo "  2. Open 31-Portal Launchpad:      http://127.0.0.1:8200/docs/BCI_ENTERPRISE_LAUNCHPAD.html"
echo "  3. Connect AI agents (MCP stdio): neuroforge-mcp"
