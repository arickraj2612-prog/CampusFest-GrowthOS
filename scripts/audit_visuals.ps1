param(
    [Parameter(Mandatory=$true)][string]$FFmpeg,
    [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
$project = Split-Path $PSScriptRoot -Parent
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStreamWithContentType,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $ocr) { throw "Windows OCR language unavailable" }
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function Await-Value($op, [Type]$resultType) {
    $task = $asTask.MakeGenericMethod($resultType).Invoke($null,@($op))
    $task.Wait()
    return $task.Result
}
function Protect-VisualText([string]$path) {
    $file = Await-Value ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
    $stream = Await-Value ($file.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType])
    try {
        $decoder = Await-Value ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Await-Value ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        try {
            $result = Await-Value ($ocr.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
            $result.Text
        } finally { $bitmap.Dispose() }
    } finally { $stream.Dispose() }
}
$framesDir = [IO.Directory]::CreateDirectory((Join-Path ([IO.Path]::GetTempPath()) ("growthos-ocr-"+[guid]::NewGuid())))
try {
    $video = Join-Path $project "submission/CampusFest_GrowthOS_Demo.mp4"
    & $FFmpeg -hide_banner -loglevel error -i $video -vf 'fps=1' (Join-Path $framesDir.FullName 'frame-%03d.png')
    if ($LASTEXITCODE -ne 0) { throw "Video frame extraction failed" }
    $tracked = @(git -C $project ls-files -- '*.png' '*.jpg' '*.jpeg' '*.webp')
    if ($LASTEXITCODE -ne 0) { throw "Cannot enumerate tracked images" }
    $pictures = @($tracked | ForEach-Object { [IO.Path]::GetFullPath((Join-Path $project $_)) })
    $frames = @(Get-ChildItem -LiteralPath $framesDir.FullName -File -Filter 'frame-*.png')
    if ($frames.Count -eq 0) { throw "No decoded video frames" }
    $paths = $pictures + @($frames.FullName)
    $paths | ForEach-Object { Protect-VisualText $_ } | & $Python (Join-Path $PSScriptRoot "audit_secrets.py") --ocr-text
    if ($LASTEXITCODE -ne 0) { throw "Visual audit requires review; recognized content was suppressed" }
    Write-Output ("Checked "+$pictures.Count+" tracked images and "+$frames.Count+" one-second video samples.")
} finally {
    foreach ($frame in (Get-ChildItem -LiteralPath $framesDir.FullName -File -Filter 'frame-*.png')) {
        Remove-Item -LiteralPath $frame.FullName
    }
    [IO.Directory]::Delete($framesDir.FullName)
}
