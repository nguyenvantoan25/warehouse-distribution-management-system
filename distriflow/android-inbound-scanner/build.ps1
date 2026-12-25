$ErrorActionPreference = 'Stop'
if (!$env:JAVA_HOME) {
    $scannerJdk = Join-Path $env:ProgramFiles 'Java\latest\jdk-21'
    if (Test-Path -LiteralPath (Join-Path $scannerJdk 'bin\java.exe')) { $env:JAVA_HOME = $scannerJdk }
}
if (!$env:ANDROID_HOME) { $env:ANDROID_HOME = Join-Path $env:LOCALAPPDATA 'Android\Sdk' }
Push-Location (Join-Path $PSScriptRoot '..\android-shipper')
try {
    & .\gradlew.bat --no-daemon --console plain :inbound-scanner:assembleDebug :inbound-scanner:testDebugUnitTest :inbound-scanner:lintDebug
    if ($LASTEXITCODE -ne 0) { throw 'Inbound scanner build/tests/lint failed.' }
    $scannerApk = Join-Path $PSScriptRoot 'app\build\outputs\apk\debug\inbound-scanner-debug.apk'
    $artifactFolder = Join-Path $PSScriptRoot '..\artifacts'
    New-Item -ItemType Directory -Path $artifactFolder -Force | Out-Null
    Copy-Item -LiteralPath $scannerApk -Destination (Join-Path $artifactFolder 'TTH-Inbound-Scanner-debug.apk')
    $apkFile = Get-Item -LiteralPath (Join-Path $artifactFolder 'TTH-Inbound-Scanner-debug.apk')
    $apkHash = Get-FileHash -LiteralPath $apkFile.FullName -Algorithm SHA256
    $apkMetadata = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'app\build\outputs\apk\debug\output-metadata.json') -Raw | ConvertFrom-Json
    $testCount = 0
    Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'app\build\test-results\testDebugUnitTest') -Filter 'TEST-*.xml' | ForEach-Object {
        [xml]$testReport = Get-Content -LiteralPath $_.FullName -Raw
        $testCount += [int]$testReport.testsuite.tests
    }
    [ordered]@{
        file = $apkFile.Name
        applicationId = $apkMetadata.applicationId
        version = $apkMetadata.elements[0].versionName
        versionCode = $apkMetadata.elements[0].versionCode
        minSdk = 26
        targetSdk = 35
        sizeBytes = $apkFile.Length
        sha256 = $apkHash.Hash
        builtAtUtc = [DateTime]::UtcNow.ToString('o')
        androidJvmTests = $testCount
        lintDebug = 'passed-with-warnings'
        androidDeviceUiVerified = $false
        cameraOnDeviceVerified = $false
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $artifactFolder 'inbound-scanner-build.json') -Encoding UTF8
    $apkHash
} finally { Pop-Location }
