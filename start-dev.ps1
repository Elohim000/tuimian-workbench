$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendRoot = Join-Path $ProjectRoot "backend"
$FrontendRoot = Join-Path $ProjectRoot "frontend"
$PythonExe = Join-Path $BackendRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Host "正在创建 Python 虚拟环境..." -ForegroundColor Cyan
    python -m venv (Join-Path $BackendRoot ".venv")
    & $PythonExe -m pip install -r (Join-Path $BackendRoot "requirements.txt")
}

if (-not (Test-Path (Join-Path $FrontendRoot "node_modules"))) {
    Write-Host "正在安装前端依赖..." -ForegroundColor Cyan
    Push-Location $FrontendRoot
    npm.cmd install
    Pop-Location
}

Write-Host "启动后端：http://127.0.0.1:8848" -ForegroundColor Green
Start-Process -FilePath $PythonExe -ArgumentList "-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", "8848" -WorkingDirectory $BackendRoot -WindowStyle Hidden

Write-Host "启动前端：http://127.0.0.1:5173" -ForegroundColor Green
Push-Location $FrontendRoot
npm.cmd run dev
Pop-Location

