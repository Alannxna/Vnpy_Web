#!/usr/bin/env python3
"""
VnPy Web 全服务启动脚本
=======================

功能：
🚀 一键启动所有服务
🌐 前端开发服务器 (Port 3000) - Vue 3 + Element Plus + TypeScript
🔥 VnPy核心服务 (Port 8006) - 引擎管理 + 策略管理 + 交易引擎
👤 用户交易服务 (Port 8001) - 用户认证、账户管理、订单交易
📊 策略数据服务 (Port 8002) - 策略管理和历史数据服务
🌐 网关适配服务 (Port 8004) - 交易网关适配服务
📱 监控通知服务 (Port 8005) - 系统监控、告警通知

架构：
- 前端和VnPy核心服务为必需服务
- 其他服务为可选服务，启动失败不会影响整体运行

使用方法：
python start_all_services.py
"""

import os
import sys
import time
import signal
import subprocess
import threading
from pathlib import Path
from typing import Dict, List, Optional

# 项目根目录
ROOT_DIR = Path(__file__).parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
DASHBOARD_DIR = ROOT_DIR / "service_dashboard"

# 服务配置
SERVICES = {
    "frontend": {
        "name": "前端开发服务器",
        "port": 3000,
        "dir": FRONTEND_DIR,
        "cmd": ["npm", "run", "dev"],
        "env": {},
        "required": True
    },
    "vnpy_core": {
        "name": "VnPy核心服务",
        "port": 8006,
        "dir": BACKEND_DIR,
        "cmd": ["python", "run_services.py", "vnpy_core"],
        "env": {},
        "required": True
    },
    "user_trading": {
        "name": "用户交易服务",
        "port": 8001,
        "dir": BACKEND_DIR,
        "cmd": ["python", "run_services.py", "user_trading"],
        "env": {},
        "required": False
    },
    "strategy_data": {
        "name": "策略数据服务",
        "port": 8002,
        "dir": BACKEND_DIR,
        "cmd": ["python", "run_services.py", "strategy_data"],
        "env": {},
        "required": False
    },
    "gateway": {
        "name": "网关适配服务",
        "port": 8004,
        "dir": BACKEND_DIR,
        "cmd": ["python", "run_services.py", "gateway"],
        "env": {},
        "required": False
    },
    "monitor": {
        "name": "监控通知服务",
        "port": 8005,
        "dir": BACKEND_DIR,
        "cmd": ["python", "run_services.py", "monitor"],
        "env": {},
        "required": False
    },
    "dashboard": {
        "name": "服务监控仪表盘",
        "port": 8007,
        "dir": DASHBOARD_DIR,
        "cmd": ["python", "app.py"],
        "env": {"FLASK_ENV": "development"},
        "required": False
    }
}

# 全局进程管理
processes: Dict[str, subprocess.Popen] = {}
stop_event = threading.Event()


def print_banner():
    """打印启动横幅"""
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║                        🚀 VnPy Web 全服务启动器 🚀                          ║")
    print("║                        Full Service Launcher                                ║")
    print("╠══════════════════════════════════════════════════════════════════════════════╣")
    print("║  🌐 前端开发服务器 (3000) - Vue 3 + Element Plus + TypeScript              ║")
    print("║  🔥 VnPy核心服务 (8006) - 引擎管理 + 策略管理 + 交易引擎                   ║")
    print("║  👤 用户交易服务 (8001) - 用户认证、账户管理、订单交易                     ║")
    print("║  📊 策略数据服务 (8002) - 策略管理和历史数据服务                           ║")
    print("║  🌐 网关适配服务 (8004) - 交易网关适配服务                                 ║")
    print("║  📱 监控通知服务 (8005) - 系统监控、告警通知                               ║")
    print("║  📊 服务监控仪表盘 (8007) - 服务状态管理、实时监控                        ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝")
    print()


def check_dependencies():
    """检查依赖和环境"""
    print("🔍 检查系统依赖...")
    
    # 检查Python环境
    if not BACKEND_DIR.exists():
        print("❌ 后端目录不存在")
        return False
    
    # 检查Node.js环境
    if not FRONTEND_DIR.exists():
        print("❌ 前端目录不存在")
        return False
    
    # 检查package.json
    package_json = FRONTEND_DIR / "package.json"
    if not package_json.exists():
        print("❌ 前端package.json不存在")
        return False
    
    # 检查requirements.txt
    requirements_txt = BACKEND_DIR / "requirements.txt"
    if not requirements_txt.exists():
        print("❌ 后端requirements.txt不存在")
        return False
    
    # 检查仪表盘目录
    if not DASHBOARD_DIR.exists():
        print("❌ 服务监控仪表盘目录不存在")
        return False
    
    print("✅ 系统依赖检查通过")
    return True


def start_service(service_name: str, service_config: Dict) -> bool:
    """启动单个服务"""
    try:
        print(f"🚀 启动 {service_config['name']} (端口: {service_config['port']})...")
        
        # 设置工作目录和环境变量
        env = os.environ.copy()
        env.update(service_config.get("env", {}))
        
        # 根据服务类型选择启动方式
        if service_name == "frontend":
            # 前端服务使用shell=True，避免Windows路径问题
            if os.name == 'nt':  # Windows
                cmd = f"cd /d {service_config['dir']} && {' '.join(service_config['cmd'])}"
                process = subprocess.Popen(
                    cmd,
                    shell=True,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
            else:  # Linux/macOS
                cmd = f"cd {service_config['dir']} && {' '.join(service_config['cmd'])}"
                process = subprocess.Popen(
                    cmd,
                    shell=True,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
        else:
            # 后端服务使用标准方式
            process = subprocess.Popen(
                service_config["cmd"],
                cwd=service_config["dir"],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
        
        processes[service_name] = process
        
        # 等待服务启动
        time.sleep(3)
        
        if process.poll() is None:
            print(f"✅ {service_config['name']} 启动成功 (PID: {process.pid})")
            return True
        else:
            # 获取错误输出
            stdout, stderr = process.communicate()
            if stderr:
                print(f"⚠️  {service_config['name']} 启动警告: {stderr}")
            print(f"❌ {service_config['name']} 启动失败")
            return False
            
    except Exception as e:
        print(f"❌ 启动 {service_config['name']} 异常: {e}")
        return False


def start_all_services():
    """启动所有服务"""
    print("🚀 开始启动所有服务...")
    print()
    
    # 启动必需服务
    required_services = {k: v for k, v in SERVICES.items() if v["required"]}
    optional_services = {k: v for k, v in SERVICES.items() if not v["required"]}
    
    # 先启动必需服务
    print("📋 启动必需服务...")
    for service_name, service_config in required_services.items():
        if not start_service(service_name, service_config):
            print(f"❌ 必需服务 {service_config['name']} 启动失败，停止启动")
            return False
    
    print()
    
    # 再启动可选服务
    print("📋 启动可选服务...")
    for service_name, service_config in optional_services.items():
        start_service(service_name, service_config)
    
    print()
    print("🎉 所有服务启动完成！")
    return True


def monitor_services():
    """监控服务状态"""
    print("📊 服务状态监控已启动...")
    print("按 Ctrl+C 停止所有服务")
    print()
    
    try:
        while not stop_event.is_set():
            # 检查进程状态
            for service_name, process in processes.items():
                if process.poll() is not None:
                    print(f"⚠️  {SERVICES[service_name]['name']} 已停止 (PID: {process.pid})")
                    # 重新启动必需服务
                    if SERVICES[service_name]["required"]:
                        print(f"🔄 重新启动必需服务 {SERVICES[service_name]['name']}...")
                        start_service(service_name, SERVICES[service_name])
            
            time.sleep(5)
            
    except KeyboardInterrupt:
        print("\n🛑 收到停止信号，正在关闭所有服务...")


def stop_all_services():
    """停止所有服务"""
    print("\n🛑 正在停止所有服务...")
    
    for service_name, process in processes.items():
        try:
            if process.poll() is None:
                print(f"🛑 停止 {SERVICES[service_name]['name']} (PID: {process.pid})...")
                process.terminate()
                
                # 等待进程结束
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    print(f"⚠️  {SERVICES[service_name]['name']} 强制终止")
                    process.kill()
                
                print(f"✅ {SERVICES[service_name]['name']} 已停止")
        except Exception as e:
            print(f"❌ 停止 {SERVICES[service_name]['name']} 异常: {e}")
    
    print("✅ 所有服务已停止")


def signal_handler(signum, frame):
    """信号处理器"""
    print(f"\n🛑 收到信号 {signum}，正在停止服务...")
    stop_event.set()
    stop_all_services()
    sys.exit(0)


def main():
    """主函数"""
    # 注册信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print_banner()
    
    # 检查依赖
    if not check_dependencies():
        print("❌ 依赖检查失败，请检查系统环境")
        sys.exit(1)
    
    print()
    
    # 启动所有服务
    if not start_all_services():
        print("❌ 服务启动失败")
        sys.exit(1)
    
    print()
    
    # 显示服务状态
    print("📊 当前服务状态:")
    for service_name, process in processes.items():
        status = "运行中" if process.poll() is None else "已停止"
        print(f"  {SERVICES[service_name]['name']}: {status} (PID: {process.pid})")
    
    print()
    print("🌐 服务访问地址:")
    print(f"  前端: http://localhost:3000")
    print(f"  VnPy核心服务: http://localhost:8006")
    print(f"  用户交易服务: http://localhost:8001")
    print(f"  策略数据服务: http://localhost:8002")
    print(f"  网关适配服务: http://localhost:8004")
    print(f"  监控服务: http://localhost:8005")
    print(f"  服务监控仪表盘: http://localhost:8007")

    print()
    
    # 启动监控
    monitor_services()


if __name__ == "__main__":
    main()
