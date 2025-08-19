#!/usr/bin/env python3
"""
服务监控仪表盘启动脚本
"""

import os
import sys
import subprocess

def install_requirements():
    """安装依赖"""
    print("🔧 安装依赖包...")
    try:
        subprocess.check_call([
            sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'
        ])
        print("✅ 依赖安装完成")
    except subprocess.CalledProcessError as e:
        print(f"❌ 依赖安装失败: {e}")
        return False
    return True

def main():
    """主函数"""
    print("🚀 启动VnPy服务监控仪表盘")
    print("=" * 50)
    
    # 切换到脚本目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    # 检查并安装依赖
    if not os.path.exists('requirements.txt'):
        print("❌ requirements.txt 文件不存在")
        return
        
    # 尝试导入依赖
    try:
        import flask
        import requests
        import psutil
        print("✅ 依赖已安装")
    except ImportError:
        if not install_requirements():
            return
    
    # 启动应用
    print("\n🌐 启动Web服务器...")
    print("📍 访问地址: http://localhost:8007")
    print("⏹️  按 Ctrl+C 停止服务")
    print("=" * 50)
    
    try:
        from app import app
        app.run(host='0.0.0.0', port=8007, debug=False)
    except KeyboardInterrupt:
        print("\n👋 服务已停止")
    except Exception as e:
        print(f"❌ 启动失败: {e}")

if __name__ == '__main__':
    main()
