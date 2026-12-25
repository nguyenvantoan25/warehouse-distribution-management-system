param([string]$Serial = '')
$ErrorActionPreference = 'Stop'
$scannerSdkPath = if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { Join-Path $env:LOCALAPPDATA 'Android\Sdk' }
$scannerAdb = Join-Path $scannerSdkPath 'platform-tools\adb.exe'
$scannerApk = Join-Path $PSScriptRoot '..\artifacts\TTH-Inbound-Scanner-debug.apk'
if (!(Test-Path -LiteralPath $scannerAdb)) { throw 'Android platform-tools not found. Configure ANDROID_HOME.' }
if (!(Test-Path -LiteralPath $scannerApk)) { throw 'Scanner APK not found. Run build.ps1 first.' }
$scannerDevices = & $scannerAdb devices
$scannerReady = @($scannerDevices | ForEach-Object { if ($_ -match '^(\S+)\s+device\s*$') { $Matches[1] } })
if (!$Serial) {
    if ($scannerReady.Count -ne 1) { throw 'Connect exactly one authorized device, or pass -Serial.' }
    $Serial = $scannerReady[0]
}
if ($Serial -notin $scannerReady) { throw 'Selected device is offline, unauthorized or not connected.' }
& $scannerAdb -s $Serial install -r $scannerApk
if ($LASTEXITCODE -ne 0) { throw 'Scanner APK installation failed.' }
& $scannerAdb -s $Serial reverse tcp:8000 tcp:8000
if ($LASTEXITCODE -ne 0) { throw 'USB reverse failed.' }
& $scannerAdb -s $Serial shell am start -n 'com.distriflow.inboundscanner.debug/com.distriflow.inboundscanner.ui.MainActivity'
if ($LASTEXITCODE -ne 0) { throw 'Scanner launch failed.' }
Write-Output 'Scanner installed. Server URL: http://127.0.0.1:8000. Backend must be running.'
