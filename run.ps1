param([string]$Python = "", [int]$Port = 8501)
$ErrorActionPreference = "Stop"
$exe = @(& (Join-Path $PSScriptRoot 'setup.ps1') -Python $Python)[-1]
Push-Location $PSScriptRoot
try { & $exe app.py --port $Port; exit $LASTEXITCODE } finally {Pop-Location}

