$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    & .\gradlew.bat --no-daemon --console plain assembleDebug testDebugUnitTest lintDebug assembleDebugAndroidTest
    if ($LASTEXITCODE -ne 0) { throw 'Android build or tests failed.' }
    $artifactFolder = Join-Path $PSScriptRoot '..\artifacts'
    New-Item -ItemType Directory -Path $artifactFolder -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'app\build\outputs\apk\debug\app-debug.apk') -Destination (Join-Path $artifactFolder 'DistriFlow-Shipper-debug.apk')
    $apkFile = Get-Item -LiteralPath (Join-Path $artifactFolder 'DistriFlow-Shipper-debug.apk')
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
        lintDebug = 'passed'
        androidDeviceUiVerified = $false
        cameraOnDeviceVerified = $false
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $artifactFolder 'shipper-build.json') -Encoding UTF8
    $apkHash
} finally { Pop-Location }
