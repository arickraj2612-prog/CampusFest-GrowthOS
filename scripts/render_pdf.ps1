param(
    [Parameter(Mandatory=$true)][string]$PdfPath,
    [Parameter(Mandatory=$true)][string]$OutputDirectory
)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null=[Windows.Data.Pdf.PdfPageRenderOptions,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapEncoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$asTask=([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asVoid=([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Await-Result($op,$type){
    $task=$asTask.MakeGenericMethod($type).Invoke($null,@($op))
    $task.Wait()
    return $task.Result
}
$src=(Resolve-Path -LiteralPath $PdfPath).Path
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$f=Await-Result ([Windows.Storage.StorageFile]::GetFileFromPathAsync($src)) ([Windows.Storage.StorageFile])
$pdf=Await-Result ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($f)) ([Windows.Data.Pdf.PdfDocument])
for($i=0;$i -lt $pdf.PageCount;$i++){
    $page=$pdf.GetPage($i)
    $stream=New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
    $opts=New-Object Windows.Data.Pdf.PdfPageRenderOptions
    $opts.BitmapEncoderId=[Windows.Graphics.Imaging.BitmapEncoder]::JpegEncoderId
    $opts.DestinationWidth=1600
    $act=$page.RenderToStreamAsync($stream,$opts)
    $task=$asVoid.Invoke($null,@($act))
    $task.Wait()
    $stream.Seek(0)
    $reader=[System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream)
    $file=[IO.File]::Create((Join-Path $OutputDirectory ("slide-"+($i+1)+".jpg")))
    try { $reader.CopyTo($file) } finally { $file.Dispose(); $reader.Dispose(); $page.Dispose() }
}
Write-Output ("Rendered "+$pdf.PageCount+" pages")

