@echo off
chcp 65001 >nul
title VnPy服务监控仪表盘

echo 🚀 启动VnPy服务监控仪表盘
echo ==================================================

cd /d "%~dp0"

echo 🔧 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python未安装或未添加到PATH
    pause
    exit /b 1
)

echo 📦 检查依赖包...
python -c "import flask, requests, psutil" >nul 2>&1
if errorlevel 1 (
    echo 🔧 安装依赖包...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ❌ 依赖安装失败
        pause
        exit /b 1
    )
)

echo ✅ 环境检查完成
echo.
echo 🌐 启动Web服务器...
echo 📍 访问地址: http://localhost:8007
echo ⏹️  按 Ctrl+C 停止服务
echo ==================================================

python start_dashboard.py

pause
