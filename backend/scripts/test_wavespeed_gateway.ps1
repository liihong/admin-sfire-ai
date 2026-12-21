# WaveSpeed 网关连通性自检（避免 PATH 里 Inkscape 等无 httpx 的 python 抢先用）
# 用法（在 backend 目录）:
#   .\scripts\test_wavespeed_gateway.ps1
#   .\scripts\test_wavespeed_gateway.ps1 -Stream
#   .\scripts\test_wavespeed_gateway.ps1 -ModelId 4 -Stream

param(
    [int]$ModelId = 4,
    [switch]$Stream
)

$ErrorActionPreference = "Stop"
$backend = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $backend
$env:PYTHONPATH = $backend

$candidates = @(
    { & py -3.12 -c "import httpx" 2>$null; if ($LASTEXITCODE -eq 0) { "py -3.12" } },
    { $p = Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"; if (Test-Path $p) { & $p -c "import httpx" 2>$null; if ($LASTEXITCODE -eq 0) { $p } } },
    { $p = "C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe"; if (Test-Path $p) { & $p -c "import httpx" 2>$null; if ($LASTEXITCODE -eq 0) { $p } } }
)

$pythonExe = $null
foreach ($get in $candidates) {
    $pythonExe = & $get
    if ($pythonExe) { break }
}

if (-not $pythonExe) {
    Write-Host "未找到已安装 httpx 的 Python 3.12。请先执行: py -3.12 -m pip install -r requirements.txt" -ForegroundColor Red
    exit 1
}

$argsList = @("scripts\test_wavespeed_gateway.py", "--model-id", "$ModelId")
if ($Stream) { $argsList += "--stream" }

Write-Host "使用: $pythonExe" -ForegroundColor DarkGray
if ($pythonExe -eq "py -3.12") {
    & py -3.12 @argsList
} else {
    & $pythonExe @argsList
}
exit $LASTEXITCODE