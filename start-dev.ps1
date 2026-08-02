$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendRoot = Join-Path $ProjectRoot 'backend'
$FrontendRoot = Join-Path $ProjectRoot 'frontend'
$PythonExe = Join-Path $BackendRoot '.venv\Scripts\python.exe'

if (-not (Test-Path -LiteralPath $PythonExe)) {
    Write-Host 'Creating the Python virtual environment...' -ForegroundColor Cyan
    python -m venv (Join-Path $BackendRoot '.venv')
    & $PythonExe -m pip install -r (Join-Path $BackendRoot 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }
}

if (-not (Test-Path -LiteralPath (Join-Path $FrontendRoot 'node_modules'))) {
    Write-Host 'Installing frontend dependencies...' -ForegroundColor Cyan
    Push-Location $FrontendRoot
    try {
        npm.cmd install
        if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
    } finally {
        Pop-Location
    }
}

Write-Host 'Starting backend: http://127.0.0.1:8848' -ForegroundColor Green
Start-Process -FilePath $PythonExe -ArgumentList '-m', 'uvicorn', 'app.main:app', '--reload', '--host', '127.0.0.1', '--port', '8848' -WorkingDirectory $BackendRoot -WindowStyle Hidden

Write-Host 'Starting frontend: http://127.0.0.1:5173' -ForegroundColor Green
Push-Location $FrontendRoot
try {
    npm.cmd run dev
} finally {
    Pop-Location
}
