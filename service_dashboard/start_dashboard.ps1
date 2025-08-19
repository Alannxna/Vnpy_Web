# VnPy服务监控仪表盘 PowerShell启动脚本
# 使用方法: .\start_dashboard.ps1 或者 powershell -ExecutionPolicy Bypass -File start_dashboard.ps1

Write-Host "🚀 启动VnPy服务监控仪表盘" -ForegroundColor Green
Write-Host "=" * 50

# 切换到脚本目录
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $scriptPath

Write-Host "🔧 检查Python环境..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python版本: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python未安装或未添加到PATH" -ForegroundColor Red
    Read-Host "按任意键退出"
    exit 1
}

Write-Host "📦 检查依赖包..." -ForegroundColor Yellow
try {
    python -c "import flask, requests, psutil" 2>$null
    Write-Host "✅ 依赖包已安装" -ForegroundColor Green
} catch {
    Write-Host "🔧 安装依赖包..." -ForegroundColor Yellow
    python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ 依赖安装失败" -ForegroundColor Red
        Read-Host "按任意键退出"
        exit 1
    }
}

Write-Host ""
Write-Host "🌐 启动Web服务器..." -ForegroundColor Green
Write-Host "📍 访问地址: http://localhost:8007" -ForegroundColor Cyan
Write-Host "⏹️  按 Ctrl+C 停止服务" -ForegroundColor Yellow
Write-Host "=" * 50

try {
    python start_dashboard.py
} catch {
    Write-Host "❌ 启动失败: $($_.Exception.Message)" -ForegroundColor Red
} finally {
    Write-Host ""
    Write-Host "👋 服务已停止" -ForegroundColor Yellow
    Read-Host "按任意键退出"
}
