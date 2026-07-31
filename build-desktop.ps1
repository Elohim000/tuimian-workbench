$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot 'backend\.venv\Scripts\python.exe'

if (-not (Test-Path -LiteralPath $Python)) {
    throw '未找到 backend\.venv，请先创建 Python 虚拟环境并安装 requirements-build.txt。'
}

Push-Location (Join-Path $ProjectRoot 'frontend')
try {
    npm.cmd run build
} finally {
    Pop-Location
}

& $Python -m PyInstaller --noconfirm --clean (Join-Path $ProjectRoot 'desktop.spec')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller 构建失败。' }

$IsccCandidates = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles(x86)\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
)
$Iscc = $IsccCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if ($Iscc) {
    & $Iscc (Join-Path $ProjectRoot 'installer\tuimian-workbench.iss')
    if ($LASTEXITCODE -ne 0) { throw 'Inno Setup 构建失败。' }
    Write-Host '安装包已生成到 installer\output。'
} else {
    Write-Warning '未找到 Inno Setup 6，仅生成了 dist\推免申请工作台。安装 Inno Setup 后重新运行即可生成安装包。'
}
