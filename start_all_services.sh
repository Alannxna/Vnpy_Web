#!/bin/bash

# VnPy Web 全服务启动脚本
# ========================
#
# 功能：
# 🚀 一键启动所有服务
# 🌐 前端开发服务器 (Port 3000)
# 🔥 后端核心服务 (Port 8006)
# 👤 用户交易服务 (Port 8001)
# 📊 策略数据服务 (Port 8002)
# 🌐 网关适配服务 (Port 8004)
# 📱 监控通知服务 (Port 8005)
# 🖥️ Web控制台 (Port 8080)
#
# 使用方法：
# chmod +x start_all_services.sh
# ./start_all_services.sh

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 项目根目录
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

# 全局进程管理
declare -A PIDS
STOP_EVENT=false

# 信号处理
cleanup() {
    echo -e "\n${YELLOW}🛑 收到停止信号，正在关闭所有服务...${NC}"
    STOP_EVENT=true
    stop_all_services
    exit 0
}

trap cleanup SIGINT SIGTERM

print_banner() {
    echo "╔══════════════════════════════════════════════════════════════════════════════╗"
    echo "║                        🚀 VnPy Web 全服务启动器 🚀                          ║"
    echo "║                        Full Service Launcher                                ║"
    echo "╠══════════════════════════════════════════════════════════════════════════════╣"
    echo "║  🌐 前端开发服务器 (3000) - Vue 3 + Element Plus + TypeScript              ║"
    echo "║  🔥 VnPy核心服务 (8006) - 引擎管理 + 策略管理 + Redis队列                 ║"
    echo "║  👤 用户交易服务 (8001) - 用户认证、账户管理、风险控制                     ║"
    echo "║  📊 策略数据服务 (8002) - 数据管理、回测分析、技术指标                     ║"
    echo "║  🌐 网关适配服务 (8004) - CTP接口适配、协议转换                           ║"
    echo "║  📱 监控通知服务 (8005) - 系统监控、告警通知                               ║"
    echo "║  🖥️ Web控制台 (8080) - 系统管理界面                                       ║"
    echo "╚══════════════════════════════════════════════════════════════════════════════╝"
    echo
}

check_dependencies() {
    echo -e "${BLUE}🔍 检查系统依赖...${NC}"
    
    # 检查Python环境
    if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
        echo -e "${RED}❌ Python未安装${NC}"
        return 1
    fi
    
    # 检查Node.js环境
    if ! command -v node &> /dev/null; then
        echo -e "${RED}❌ Node.js未安装${NC}"
        return 1
    fi
    
    # 检查目录
    if [ ! -d "$BACKEND_DIR" ]; then
        echo -e "${RED}❌ 后端目录不存在${NC}"
        return 1
    fi
    
    if [ ! -d "$FRONTEND_DIR" ]; then
        echo -e "${RED}❌ 前端目录不存在${NC}"
        return 1
    fi
    
    # 检查package.json
    if [ ! -f "$FRONTEND_DIR/package.json" ]; then
        echo -e "${RED}❌ 前端package.json不存在${NC}"
        return 1
    fi
    
    # 检查requirements.txt
    if [ ! -f "$BACKEND_DIR/requirements.txt" ]; then
        echo -e "${RED}❌ 后端requirements.txt不存在${NC}"
        return 1
    fi
    
    echo -e "${GREEN}✅ 系统依赖检查通过${NC}"
    return 0
}

start_service() {
    local service_name="$1"
    local service_dir="$2"
    local service_cmd="$3"
    local service_port="$4"
    
    echo -e "${BLUE}🚀 启动 $service_name (端口: $service_port)...${NC}"
    
    # 切换到服务目录并启动
    cd "$service_dir"
    
    # 后台启动服务
    if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
        # Windows环境
        start "cmd" /k "$service_cmd" > /dev/null 2>&1 &
        PIDS["$service_name"]=$!
    else
        # Linux/macOS环境
        eval "$service_cmd" > /dev/null 2>&1 &
        PIDS["$service_name"]=$!
    fi
    
    # 等待服务启动
    sleep 3
    
    # 检查进程是否还在运行
    if kill -0 "${PIDS[$service_name]}" 2>/dev/null; then
        echo -e "${GREEN}✅ $service_name 启动成功 (PID: ${PIDS[$service_name]})${NC}"
        return 0
    else
        echo -e "${RED}❌ $service_name 启动失败${NC}"
        return 1
    fi
}

start_all_services() {
    echo -e "${BLUE}🚀 开始启动所有服务...${NC}"
    echo
    
    # 启动前端服务
    if ! start_service "前端开发服务器" "$FRONTEND_DIR" "npm run dev" "3000"; then
        return 1
    fi
    
    # 启动后端核心服务
    if ! start_service "VnPy核心服务" "$BACKEND_DIR" "python run_services.py vnpy_core" "8006"; then
        return 1
    fi
    
    # 启动用户交易服务
    start_service "用户交易服务" "$BACKEND_DIR" "python run_services.py user_trading" "8001"
    
    # 启动策略数据服务
    start_service "策略数据服务" "$BACKEND_DIR" "python run_services.py strategy_data" "8002"
    
    # 启动网关适配服务
    start_service "网关适配服务" "$BACKEND_DIR" "python run_services.py gateway" "8004"
    
    # 启动监控通知服务
    start_service "监控通知服务" "$BACKEND_DIR" "python run_services.py monitor" "8005"
    
    # Web控制台已移除
    
    echo
    echo -e "${GREEN}🎉 所有服务启动完成！${NC}"
    return 0
}

monitor_services() {
    echo -e "${BLUE}📊 服务状态监控已启动...${NC}"
    echo "按 Ctrl+C 停止所有服务"
    echo
    
    while [ "$STOP_EVENT" = false ]; do
        # 检查进程状态
        for service_name in "${!PIDS[@]}"; do
            if ! kill -0 "${PIDS[$service_name]}" 2>/dev/null; then
                echo -e "${YELLOW}⚠️  $service_name 已停止 (PID: ${PIDS[$service_name]})${NC}"
            fi
        done
        
        sleep 5
    done
}

stop_all_services() {
    echo -e "\n${YELLOW}🛑 正在停止所有服务...${NC}"
    
    for service_name in "${!PIDS[@]}"; do
        if kill -0 "${PIDS[$service_name]}" 2>/dev/null; then
            echo -e "${YELLOW}🛑 停止 $service_name (PID: ${PIDS[$service_name]})...${NC}"
            kill "${PIDS[$service_name]}" 2>/dev/null || true
            
            # 等待进程结束
            for i in {1..10}; do
                if ! kill -0 "${PIDS[$service_name]}" 2>/dev/null; then
                    break
                fi
                sleep 1
            done
            
            # 强制终止
            if kill -0 "${PIDS[$service_name]}" 2>/dev/null; then
                echo -e "${YELLOW}⚠️  $service_name 强制终止${NC}"
                kill -9 "${PIDS[$service_name]}" 2>/dev/null || true
            fi
            
            echo -e "${GREEN}✅ $service_name 已停止${NC}"
        fi
    done
    
    echo -e "${GREEN}✅ 所有服务已停止${NC}"
}

show_service_status() {
    echo -e "${BLUE}📊 当前服务状态:${NC}"
    for service_name in "${!PIDS[@]}"; do
        if kill -0 "${PIDS[$service_name]}" 2>/dev/null; then
            echo -e "  ${GREEN}$service_name: 运行中 (PID: ${PIDS[$service_name]})${NC}"
        else
            echo -e "  ${RED}$service_name: 已停止${NC}"
        fi
    done
    
    echo
    echo -e "${BLUE}🌐 服务访问地址:${NC}"
    echo "  前端: http://localhost:3000"
    echo "  后端API: http://localhost:8006"
    echo "  用户服务: http://localhost:8001"
    echo "  策略服务: http://localhost:8002"
    echo "  网关服务: http://localhost:8004"
    echo "  监控服务: http://localhost:8005"
    echo
}

main() {
    print_banner
    
    # 检查依赖
    if ! check_dependencies; then
        echo -e "${RED}❌ 依赖检查失败，请检查系统环境${NC}"
        exit 1
    fi
    
    echo
    
    # 启动所有服务
    if ! start_all_services; then
        echo -e "${RED}❌ 服务启动失败${NC}"
        exit 1
    fi
    
    echo
    
    # 显示服务状态
    show_service_status
    
    # 启动监控
    monitor_services
}

# 主函数
main "$@"
