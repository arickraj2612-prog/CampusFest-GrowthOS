param([string]$Python = "", [switch]$Rebuild)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $candidates = @($Python, "py", "python")
    if ($env:LOCALAPPDATA) {
        $pythonRoot = Join-Path $env:LOCALAPPDATA 'Programs\Python'
        $candidates += @(Get-ChildItem -Path $pythonRoot -Directory -Filter 'Python3*' -ErrorAction SilentlyContinue | Sort-Object Name -Descending | ForEach-Object { Join-Path $_.FullName 'python.exe' })
    }
    $chosen = $null
    foreach ($candidate in $candidates) {
        if (!$candidate) {continue}
        $command = Get-Command $candidate -ErrorAction SilentlyContinue
        if (!$command) {continue}
        try {
            $exe = & $command.Source -c "import sys,sqlite3; assert sys.version_info >= (3,10); print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $exe) {$chosen = $exe; break}
        } catch {continue}
    }
    if (!$chosen) {throw "Install Python 3.10+ with SQLite, or pass -Python with its full path."}
    if ($Rebuild -or !(Test-Path 'data/processed/history.sqlite')) {
        & $chosen -m src.metrics ingest
        if ($LASTEXITCODE -ne 0) {throw "Historical database initialization failed."}
    }
    & $chosen -c "from src.metrics import DB,snapshot; import sqlite3; c=sqlite3.connect(DB); assert snapshot(c,'2025-04-20')['overview']['attendees']==2050; c.close()"
    if ($LASTEXITCODE -ne 0) {throw "The packaged final attendance check failed. Run setup.ps1 -Rebuild."}
    Write-Output $chosen
} finally {Pop-Location}
