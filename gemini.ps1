param([switch]$Verify, [switch]$FailedOnly, [string]$Model = "", [int]$Port = 8501, [string]$Python = "")
if ($FailedOnly -and -not $Verify) { throw "-FailedOnly requires -Verify." }
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
$previousProvider = $env:GROWTHOS_PROVIDER
$previousModel = $env:GROWTHOS_MODEL
$prompted = $false
try {
    $exe = @(& .\setup.ps1 -Python $Python)[-1]
    if ($FailedOnly) {
        & $exe scripts/verify_gemini_live.py --failed-only --check-source-only
        $check = $LASTEXITCODE
        if ($check -eq 3) {
            & $exe scripts/verify_gemini_live.py --failed-only
            exit $LASTEXITCODE
        }
        if ($check -ne 0) { exit $check }
    }
    if (-not $env:GOOGLE_API_KEY -and -not $env:GEMINI_API_KEY) {
        $secret = Read-Host "Gemini API key (hidden, used for this run only)" -AsSecureString
        if ($secret.Length -eq 0) { throw "A key is required for Gemini. Use run.ps1 for offline mode." }
        $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
        try {
            $env:GEMINI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
            $prompted = $true
        } finally {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
            $secret.Dispose()
        }
    }
    $env:GROWTHOS_PROVIDER = "gemini"
    if ($Model) { $env:GROWTHOS_MODEL = $Model }
    if ($FailedOnly) { & $exe scripts/verify_gemini_live.py --failed-only }
    elseif ($Verify) { & $exe scripts/verify_gemini_live.py }
    else { & $exe app.py --port $Port }
    $result = $LASTEXITCODE
} finally {
    if ($prompted) { Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue }
    $env:GROWTHOS_PROVIDER = $previousProvider
    $env:GROWTHOS_MODEL = $previousModel
    Pop-Location
}
exit $result

