@echo off
chcp 65001 >nul
title VnPy Web 全服务启动器

echo.
echo ╔══════════════════════════════════════════════════════════════════════════════╗
echo ║                        🚀 VnPy Web 全服务启动器 🚀                          ║
echo ║                        Full Service Launcher                                ║
echo ╠══════════════════════════════════════════════════════════════════════════════╣
echo ║  🌐 前端开发服务器 (3000) - Vue 3 + Element Plus + TypeScript              ║
echo ║  🔥 VnPy核心服务 (8006) - 引擎管理 + 策略管理 + Redis队列                 ║
echo ║  👤 用户交易服务 (8001) - 用户认证、账户管理、风险控制                     ║
echo ║  📊 策略数据服务 (8002) - 数据管理、回测分析、技术指标                     ║
echo ║  🌐 网关适配服务 (8004) - CTP接口适配、协议转换                           ║
echo ║  📱 监控通知服务 (8005) - 系统监控、告警通知                               ║
echo ║  🖥️ Web控制台 (8080) - 系统管理界面                                       ║
echo ╚══════════════════════════════════════════════════════════════════════════════╝
echo.

echo 🔍 检查系统环境...
echo.

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python未安装或未添加到PATH
    echo 请先安装Python并添加到系统PATH
    pause
    exit /b 1
)

REM 检查Node.js环境
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js未安装或未添加到PATH
    echo 请先安装Node.js并添加到系统PATH
    pause
    exit /b 1
)

REM 检查conda环境
conda --version >nul 2>&1
if errorlevel 1 (
    echo ⚠️  Conda未安装，将使用系统Python环境
) else (
    echo 🔧 检测到Conda环境，激活vnpy_web环境...
    call conda activate vnpy_web
)

echo ✅ 系统环境检查通过
echo.

echo 🚀 开始启动所有服务...
echo.

REM 启动前端服务（后台运行）
echo 🌐 启动前端开发服务器 (端口: 3000)...
start "前端开发服务器" cmd /k "cd frontend && npm run dev"

REM 等待前端启动
timeout /t 3 /nobreak >nul

REM 启动后端核心服务（后台运行）
echo 🔥 启动VnPy核心服务 (端口: 8006)...
start "VnPy核心服务" cmd /k "cd backend && python run_services.py vnpy_core"

REM 等待核心服务启动
timeout /t 3 /nobreak >nul

REM 启动用户交易服务（后台运行）
echo 👤 启动用户交易服务 (端口: 8001)...
start "用户交易服务" cmd /k "cd backend && python run_services.py user_trading"

REM 等待用户服务启动
timeout /t 3 /nobreak >nul

REM 启动策略数据服务（后台运行）
echo 📊 启动策略数据服务 (端口: 8002)...
start "策略数据服务" cmd /k "cd backend && python run_services.py strategy_data"

REM 等待策略服务启动
timeout /t 3 /nobreak >nul

REM 启动网关适配服务（后台运行）
echo 🌐 启动网关适配服务 (端口: 8004)...
start "网关适配服务" cmd /k "cd backend && python run_services.py gateway"

REM 等待网关服务启动
timeout /t 3 /nobreak >nul

REM 启动监控通知服务（后台运行）
echo 📱 启动监控通知服务 (端口: 8005)...
start "监控通知服务" cmd /k "cd backend && python run_services.py monitor"

REM 等待监控服务启动
timeout /t 3 /nobreak >nul

REM Web控制台已移除，只启动核心服务

echo.
echo 🎉 所有服务启动完成！
echo.
echo 📊 服务状态:
echo   🌐 前端开发服务器: 运行中 (端口: 3000)
echo   🔥 VnPy核心服务: 运行中 (端口: 8006)
echo   👤 用户交易服务: 运行中 (端口: 8001)
echo   📊 策略数据服务: 运行中 (端口: 8002)
echo   🌐 网关适配服务: 运行中 (端口: 8004)
echo   📱 监控通知服务: 运行中 (端口: 8005)
echo.
echo 🌐 服务访问地址:
echo   前端: http://localhost:3000
echo   后端API: http://localhost:8006
echo   用户服务: http://localhost:8001
echo   策略服务: http://localhost:8002
echo   网关服务: http://localhost:8004
echo   监控服务: http://localhost:8005
echo.
echo 💡 提示:
echo   - 每个服务都在独立的命令行窗口中运行
echo   - 关闭对应的命令行窗口即可停止该服务
echo   - 按任意键关闭此启动器窗口
echo.

pause
