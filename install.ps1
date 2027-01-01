$ErrorActionPreference = "Stop"
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  STRATA NEURO-SYMBOLIC HYBRID OS - 1-CLICK INSTALLER" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

$InstallDir = "$env:USERPROFILE\strata-hybrid-os"
if (-not (Test-Path $InstallDir)) {
    git clone https://github.com.git $InstallDir
} else {
    Set-Location $InstallDir
    git pull
}

Set-Location $InstallDir
Write-Host "[1/3] Instalando dependencias aceleradas (Vulkan / CPU SIMD)..." -ForegroundColor Yellow
python -m pip install --upgrade pip -q
python -m pip install llama-cpp-python --only-binary=:all: --extra-index-url https://github.io -q 2>$null
if ($LASTEXITCODE -ne 0) {
    python -m pip install llama-cpp-python -q
}
python -m pip install huggingface_hub psutil -q

Write-Host "[2/3] Calibrando hardware e baixando modelo GGUF ideal para sua maquina..." -ForegroundColor Yellow
python -m src.auto_bootstrap

Write-Host "[3/3] Iniciando Gateway Hibrido Zero-Trust em http://127.0.0 ..." -ForegroundColor Green
Start-Process "http://localhost:4000/dashboard"
python proxy_hibrido.py
