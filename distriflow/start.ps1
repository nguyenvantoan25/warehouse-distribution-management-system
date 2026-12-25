param([switch]$NoBrowser)

$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$runtime = Join-Path $project '.runtime\launcher'
$backend = Join-Path $project 'backend'
$frontend = Join-Path $project 'frontend'
$lock = $null

function Get-Page([string]$Url) {
    try { return Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 3 }
    catch { return $null }
}

function Test-Port([int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try { return $client.ConnectAsync('127.0.0.1', $Port).Wait(500) }
    catch { return $false }
    finally { $client.Dispose() }
}

function Test-Docker {
    # Windows PowerShell can turn native stderr into terminating errors.
    $ErrorActionPreference = 'Continue'
    & $docker info --format '{{.ServerVersion}}' 1>$null 2>$null
    return $LASTEXITCODE -eq 0
}

function Wait-Page([string]$Url, [string]$Label, $Process) {
    $deadline = (Get-Date).AddSeconds(90)
    do {
        $page = Get-Page $Url
        if ($page -and $page.StatusCode -eq 200) { return }
        $Process.Refresh()
        if ($Process.HasExited) { throw "$Label exited. Check logs in $runtime" }
        Start-Sleep -Milliseconds 500
    } while ((Get-Date) -lt $deadline)
    throw "$Label did not become ready. Check logs in $runtime; no process was killed."
}

try {
    New-Item -ItemType Directory -Path $runtime -Force | Out-Null
    try {
        $lock = [System.IO.File]::Open((Join-Path $runtime 'startup.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    } catch { throw 'Another launcher is starting the application. Wait for it to finish.' }

    foreach ($required in @('infra\.env', 'backend\.env', 'frontend\node_modules\vite\bin\vite.js')) {
        if (-not (Test-Path -LiteralPath (Join-Path $project $required))) {
            throw "Missing $required. Restore the existing project configuration/dependencies first."
        }
    }
    $python = (Get-Command python -ErrorAction Stop).Source
    $node = Join-Path $project '.tools\node-v22.14.0-win-x64\node.exe'
    if (-not (Test-Path -LiteralPath $node)) { $node = (Get-Command node -ErrorAction Stop).Source }
    $docker = (Get-Command docker -ErrorAction Stop).Source

    Write-Host '[1/3] Starting PostgreSQL...'
    if (-not (Test-Docker)) {
        $desktop = @(
            (Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'),
            (Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\Docker Desktop.exe')
        ) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if (-not $desktop) { throw 'Docker Desktop is not running and its executable was not found. Open Docker Desktop and retry.' }
        Start-Process -FilePath $desktop -WindowStyle Hidden
        Write-Host 'Waiting for Docker Desktop (up to 120 seconds)...'
        $deadline = (Get-Date).AddSeconds(120)
        do {
            Start-Sleep -Seconds 2
            if (Test-Docker) { break }
        } while ((Get-Date) -lt $deadline)
        if (-not (Test-Docker)) { throw 'Docker is not ready. Complete any Docker Desktop/WSL prompt and run this command again.' }
    }
    & $docker compose --env-file (Join-Path $project 'infra\.env') -f (Join-Path $project 'infra\compose.yaml') up -d --wait --wait-timeout 90 db
    if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL could not start. Check Docker Desktop and port 55432.' }

    Write-Host '[2/3] Starting backend...'
    if (Test-Port 8000) {
        $ready = Get-Page 'http://127.0.0.1:8000/health/ready'
        $contract = Get-Page 'http://127.0.0.1:8000/openapi.json'
        if (-not $ready -or -not $contract -or ($contract.Content | ConvertFrom-Json).info.title -ne 'DistriFlow API') {
            throw 'Port 8000 is occupied by an unhealthy or different service. Nothing was stopped; check it before retrying.'
        }
        Write-Host 'Reusing the running DistriFlow backend.'
    } else {
        # Use the existing migration startup, not seed/account import commands.
        $env:DISTRIFLOW_LAUNCH_PYTHON = $python
        $script = Join-Path $project 'backend\start.ps1'
        $apiProcess = Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $script + '"')) -WorkingDirectory $backend -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtime 'backend.log') -RedirectStandardError (Join-Path $runtime 'backend.error.log')
        Wait-Page 'http://127.0.0.1:8000/health/ready' 'Backend' $apiProcess
    }

    Write-Host '[3/3] Starting frontend...'
    if (Test-Port 5173) {
        $page = Get-Page 'http://127.0.0.1:5173/src/main.ts'
        if (-not $page -or $page.Content -notmatch 'createApp') {
            throw 'Port 5173 is occupied by a different service. Nothing was stopped.'
        }
        Write-Host 'Reusing the running frontend.'
    } else {
        $env:API_PROXY_TARGET = 'http://127.0.0.1:8000'
        $webProcess = Start-Process -FilePath $node -ArgumentList @('node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '5173', '--strictPort') -WorkingDirectory $frontend -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtime 'frontend.log') -RedirectStandardError (Join-Path $runtime 'frontend.error.log')
        Wait-Page 'http://127.0.0.1:5173/login' 'Frontend' $webProcess
    }

    Write-Host ''
    Write-Host 'Ready: http://127.0.0.1:5173/login' -ForegroundColor Green
    Write-Host "Services run in the background. Logs: $runtime"
    if (-not $NoBrowser) { Start-Process 'http://127.0.0.1:5173/login' }
} catch {
    Write-Host "Startup failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
} finally {
    if ($lock) { $lock.Dispose() }
}
