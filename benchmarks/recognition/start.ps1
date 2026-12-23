# Sets up the speech test on first use, then opens it. Nothing is installed system-wide.
param([string]$Data = "$HOME\voix-speech-test", [switch]$Yes)
$ErrorActionPreference = "Stop"
$env:UV_PROJECT_ENVIRONMENT = Join-Path $Data "env"
$env:UV_CACHE_DIR = Join-Path $Data "uv-cache"
$env:HF_HOME = Join-Path $Data "hf-cache"
$env:HF_HUB_DISABLE_TELEMETRY = "1"
$python = Join-Path $Data "env\Scripts\python.exe"
$models = Join-Path $Data "models"

if (-not (Test-Path (Join-Path $models "complete"))) {
    Write-Host "First use downloads about 7.3 GB of engines and models into $Data"
    if (-not $Yes -and (Read-Host "Continue? (y/n)") -ne "y") { exit 1 }
    uv sync --locked --project $PSScriptRoot
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    & $python (Join-Path $PSScriptRoot "engines.py") download $models
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
& $python (Join-Path $PSScriptRoot "app.py") --data $Data
exit $LASTEXITCODE
