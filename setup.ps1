# Work-Laptop Environment Setup (Windows Application Control Safe)
# Run from the repository root: .\setup.ps1

$ErrorActionPreference = "Stop"

Write-Host "==> 1. Creating local Python virtual environment (.venv)..." -ForegroundColor Cyan
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
} else {
    Write-Host "    .venv already exists, reusing it." -ForegroundColor DarkGray
}

Write-Host "==> 2. Installing Playwright via python -m pip (WDAC / App Control safe)..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host "==> 3. Verifying Microsoft Edge + Playwright..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start(); b = p.chromium.launch(channel='msedge', headless=True); b.close(); p.stop(); print('    OK: Headless Microsoft Edge launched cleanly!')"

Write-Host ""
Write-Host "Setup complete! Useful commands:" -ForegroundColor Green
Write-Host "  Render UI turn:      .\.venv\Scripts\python.exe render_turn.py 1 ui.html"
Write-Host "  Test offline Plan B: .\.venv\Scripts\python.exe render_turn.py 1 ui.html --offline"
Write-Host "  Run click tests:     .\.venv\Scripts\python.exe test_prototype.py"
Write-Host "  Render 3D stress:    .\.venv\Scripts\python.exe scene-stress-test\render_scene.py 1 scene.html"
