param([string]$Python = "python", [string]$ScreenshotDirectory = "")
$ErrorActionPreference = "Stop"
$rootPath = Split-Path $PSScriptRoot -Parent
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$runtimePath = Join-Path ([IO.Path]::GetTempPath()) ("growthos-review-" + [Guid]::NewGuid().ToString("N"))
[void][IO.Directory]::CreateDirectory($runtimePath)
$listener = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback, 0)
$listener.Start()
$portValue = $listener.LocalEndpoint.Port
$listener.Stop()
$baseUrl = "http://127.0.0.1:$portValue"
$dbPath = Join-Path $runtimePath 'operations.sqlite'
function Start-LocalApp {
    $process = Start-Process -PassThru -WindowStyle Hidden -FilePath $Python -WorkingDirectory $rootPath -ArgumentList @('app.py','--operations',('"' + $dbPath + '"'),'--port',$portValue) -RedirectStandardError (Join-Path $runtimePath 'http.log')
    for ($i=0; $i -lt 45; $i++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri "$baseUrl/" -TimeoutSec 1
            if ($response.StatusCode -eq 200) {return $process}
        } catch {Start-Sleep -Milliseconds 200}
    }
    throw "Server startup failed. See $runtimePath"
}
function Await-Text([string]$expected) {
    $timer=[Diagnostics.Stopwatch]::StartNew()
    do {
        [Windows.Forms.Application]::DoEvents()
        if ($browser.ReadyState -eq "Complete" -and $browser.Document -and $browser.Document.Body -and $browser.Document.Body.InnerText -like "*$expected*") {return}
        Start-Sleep -Milliseconds 70
    } until ($timer.Elapsed.TotalSeconds -gt 12)
    throw "Expected '$expected'. Page showed: $($browser.Document.Body.InnerText)"
}
function Click-Id([string]$id) {
    $el=$browser.Document.GetElementById($id)
    if (!$el) {throw "Missing element $id"}
    $el.InvokeMember("click")
    Start-Sleep -Milliseconds 150
}
function Set-Input([string]$id,[string]$value) {$browser.Document.GetElementById($id).SetAttribute("value",$value)}
function Ask([string]$q,[string]$expected) {Set-Input 'question' $q; Click-Id 'askSubmit'; Await-Text $expected}
function Shot([string]$name) {
    if (!$ScreenshotDirectory) {return}
    [void][IO.Directory]::CreateDirectory($ScreenshotDirectory)
    $bmp=[Drawing.Bitmap]::new($browser.Width,$browser.Height)
    try {
        $browser.DrawToBitmap($bmp,[Drawing.Rectangle]::new(0,0,$browser.Width,$browser.Height))
        $bmp.Save((Join-Path $ScreenshotDirectory ($name+'.png')),[Drawing.Imaging.ImageFormat]::Png)
    } finally {$bmp.Dispose()}
}
$browser=New-Object Windows.Forms.WebBrowser
$browser.Width=1366
$browser.Height=960
$browser.ScriptErrorsSuppressed=$true
$serverProcess=$null
try {
    $serverProcess=Start-LocalApp
    $browser.Navigate("$baseUrl/review")
    Await-Text '252,900'
    Shot '01-pre-event-performance'
    Click-Id 'navCopilot'; Await-Text 'Question or confirmation'
    $originalQuestion='Which campaign has the highest cost per registration?'
    Ask $originalQuestion '167.89'
    Ask 'Why is it performing poorly?' 'holdout'
    Shot '02-diagnosis'
    Ask 'Create a high-priority task to investigate this.' 'Task preview'
    Shot '03-task-preview'
    Ask 'Confirm' 'Saved task T-'
    Click-Id 'navTasks'; Await-Text 'Investigate conversion for Creator Partners'
    Shot '04-saved-task'
    Click-Id 'navActivity'; Await-Text 'Record a sandbox spend adjustment'
    Set-Input 'amount' '40000'
    Set-Input 'reason' 'Simulated incremental paid invoice for reviewer sensitivity.'
    Click-Id 'activitySubmit'; Await-Text 'Saved sandbox entry'
    Shot '05-sandbox-ledger'
    Click-Id 'sandbox'; Click-Id 'apply'; Await-Text 'Activity ledger'
    Click-Id 'navPerformance'; Await-Text '292,900'
    Shot '06-updated-performance'
    Click-Id 'navCopilot'; Await-Text 'Question or confirmation'
    Ask $originalQuestion '186.43'
    Shot '07-updated-answer'
    Ask 'What was the weather during the festival?' 'Insufficient evidence'
    Shot '08-uncertainty'
    Stop-Process -Id $serverProcess.Id
    $serverProcess.WaitForExit()
    $serverProcess=Start-LocalApp
    $browser.Navigate("$baseUrl/review?view=Tasks")
    Await-Text 'Investigate conversion for Creator Partners'
    Shot '09-restart-persistence'
    Write-Output 'PASS: browser loaded live Performance, Copilot, Tasks and Activity forms. The saved task survived a server restart. Creator Partners 167.89 -> Paid Social 186.43 after a 40,000 sandbox invoice. Unsupported weather question returned insufficient evidence.'
} finally {
    $browser.Dispose()
    if ($serverProcess -and -not $serverProcess.HasExited) {Stop-Process -Id $serverProcess.Id; $serverProcess.WaitForExit()}
}

