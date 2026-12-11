param(
    [Parameter(Mandatory=$true)]
    [string]$RepoUrl
)

$ErrorActionPreference = "Stop"
Write-Host "[1/3] Running NeuroForge OS deploy preflight check..." -ForegroundColor Cyan
python deploy\deploy_check.py
if ($LASTEXITCODE -ne 0) { throw "deploy_check.py failed" }

Write-Host "[2/3] Configuring git remote 'origin' -> $RepoUrl ..." -ForegroundColor Cyan
$existing = git remote
if ($existing -contains "origin") {
    git remote set-url origin $RepoUrl
} else {
    git remote add origin $RepoUrl
}

Write-Host "[3/3] Pushing 'main' to origin (triggers CI + GitHub Pages deploy)..." -ForegroundColor Cyan
git push -u origin main
Write-Host "[DONE] Live CI & GitHub Pages workflow triggered!" -ForegroundColor Green
