param([string]$OutputFile)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$workspaceRoot = [IO.Path]::GetFullPath((Join-Path $projectRoot '..'))
if (-not $OutputFile) {
    $OutputFile = Join-Path $workspaceRoot ('releases\DistriFlow-Vercel-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.zip')
}
$target = [IO.Path]::GetFullPath($OutputFile)
if ([IO.Path]::GetExtension($target) -ne '.zip') { throw 'Output must be a .zip file.' }
if (Test-Path -LiteralPath $target) { throw 'Output already exists; choose a new filename. Nothing was overwritten.' }
[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$files = [ordered]@{}
function Add-Source([string]$relative, [string]$archiveName = '') {
    $path = [IO.Path]::GetFullPath((Join-Path $projectRoot $relative))
    if (-not $path.StartsWith($projectRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw 'Source escaped the project directory.' }
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Required source is missing: $relative" }
    if ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Symlinks/reparse points cannot be packaged.' }
    if (-not $archiveName) { $archiveName = $relative.Replace('\','/') }
    if ($archiveName -match '(^|/)(accounts\.local\.json|\.env($|\.(?!example$|vercel\.example$))|node_modules|backups|\.git|\.tools|\.runtime|__pycache__)(/|$)' -or $archiveName -match '\.(dump|db|sqlite\d*|log|pem|key|apk|aab|pyc)$') { throw "Forbidden entry: $archiveName" }
    $files[$archiveName] = $path
}
function Add-Tree([string]$relative, [string[]]$extensions) {
    $root = Join-Path $projectRoot $relative
    Get-ChildItem -LiteralPath $root -File -Recurse | Where-Object {
        $_.Extension -in $extensions -and $_.FullName -notmatch '[\\/](node_modules|__pycache__|\.pytest_cache|backups|dist|\.venv|\.git)[\\/]'
    } | ForEach-Object { Add-Source $_.FullName.Substring($projectRoot.Length + 1) }
}

foreach ($file in @('vercel.json','.vercelignore','backend/vercel_app.py','backend/.python-version','backend/requirements.txt','backend/alembic.ini','backend/.env.example','backend/.env.vercel.example','frontend/package.json','frontend/pnpm-lock.yaml','frontend/index.html','frontend/vite.config.ts','frontend/tsconfig.json','frontend/tsconfig.app.json')) { Add-Source $file }
Add-Source 'README-VERCEL.md' 'README.md'
Add-Tree 'backend/app' @('.py')
Add-Tree 'backend/migrations' @('.py','.mako')
Add-Tree 'frontend/src' @('.vue','.ts','.css','.svg','.png','.jpg','.jpeg','.webp','.woff','.woff2','.json','.d.ts')
Add-Tree 'frontend/public' @('.svg','.png','.jpg','.jpeg','.webp','.ico','.woff','.woff2')

$manifest = [Collections.Generic.List[string]]::new()
$stream = [IO.File]::Open($target, [IO.FileMode]::CreateNew)
try {
    $archive = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Create, $true)
    try {
        foreach ($name in ($files.Keys | Sort-Object)) {
            $bytes = [IO.File]::ReadAllBytes($files[$name])
            $sha = [Security.Cryptography.SHA256]::Create()
            try { $hash = ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant() } finally { $sha.Dispose() }
            $manifest.Add("$hash  $name")
            $entry = $archive.CreateEntry('DistriFlow-Vercel/' + $name, [IO.Compression.CompressionLevel]::Optimal)
            $entryStream = $entry.Open()
            try { $entryStream.Write($bytes,0,$bytes.Length) } finally { $entryStream.Dispose() }
        }
        $entry = $archive.CreateEntry('DistriFlow-Vercel/MANIFEST.sha256')
        $writer = [IO.StreamWriter]::new($entry.Open(), [Text.UTF8Encoding]::new($false))
        try { $writer.Write(($manifest -join "`n") + "`n") } finally { $writer.Dispose() }
    } finally { $archive.Dispose() }
} finally { $stream.Dispose() }
$zip = [IO.Compression.ZipFile]::OpenRead($target)
try {
    if ($zip.Entries.Count -ne ($files.Count + 1)) { throw 'Archive entry count verification failed.' }
    Write-Output ("Created: " + $target)
    Write-Output ("Files: " + $zip.Entries.Count + '; bytes: ' + (Get-Item -LiteralPath $target).Length)
} finally { $zip.Dispose() }
