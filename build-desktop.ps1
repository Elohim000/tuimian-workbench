$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $ProjectRoot 'backend\.venv\Scripts\python.exe'

if (-not (Test-Path -LiteralPath $PythonExe)) {
    throw 'backend\.venv was not found. Create it and install requirements-build.txt first.'
}

Write-Host 'Building frontend assets...' -ForegroundColor Cyan
Push-Location (Join-Path $ProjectRoot 'frontend')
try {
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
} finally {
    Pop-Location
}

Write-Host 'Packaging the Windows desktop application...' -ForegroundColor Cyan
& $PythonExe -m PyInstaller --noconfirm --clean (Join-Path $ProjectRoot 'desktop.spec')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }

$IsccCandidates = @(
    (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'),
    (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
    (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe')
)
$IsccExe = $IsccCandidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1

if ($IsccExe) {
    Write-Host 'Building the Windows installer...' -ForegroundColor Cyan
    & $IsccExe (Join-Path $ProjectRoot 'installer\tuimian-workbench.iss')
    if ($LASTEXITCODE -ne 0) { throw 'Inno Setup build failed.' }
    Write-Host 'Installer created in installer\output.' -ForegroundColor Green
} else {
    Write-Warning 'Inno Setup 6 was not found. The unpacked application is available in dist; install Inno Setup and rerun this script to create the installer.'
}
