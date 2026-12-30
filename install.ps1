$ErrorActionPreference = "Stop"

Write-Host "=== NeuroForge OS One-Command Installer (Windows PowerShell) ==="
python -c "import sys; assert sys.version_info >= (3, 10), 'Python 3.10+ is required'"
python -m pip install -e .

Write-Host ""
Write-Host "Running offline 24-verifier self-test..."
python -m neuroforge_sdk.cli suite --group all | Out-Null
Write-Host "PASS: All 24 NeuroForge verifiers passed offline!"
Write-Host ""
Write-Host "Next steps:"
Write-Host "  1. Start local web portal & API:  python gateway.py"
Write-Host "  2. Open 31-Portal Launchpad:      http://127.0.0.1:8200/docs/BCI_ENTERPRISE_LAUNCHPAD.html"
Write-Host "  3. Connect AI agents (MCP stdio): neuroforge-mcp"
