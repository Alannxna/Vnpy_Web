#!/usr/bin/env python3
"""
独立的服务状态监控仪表盘
运行在 http://localhost:8007
不需要登录，直接访问显示所有服务状态
"""

import os
import sys
import json
import time
import socket
import sqlite3
import requests
from datetime import datetime
from threading import Thread
from flask import Flask, render_template, jsonify, send_from_directory

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

app = Flask(__name__)

# 服务配置
SERVICES = {
    'frontend': {
        'name': '前端开发服务器',
        'port': 3000,
        'description': 'Vue 3 + Element Plus + TypeScript',
        'health_check': 'http://localhost:3000',
        'type': 'web'
    },
    'vnpy_core': {
        'name': 'VnPy核心服务',
        'port': 8006,
        'description': '引擎管理 + 策略管理 + 交易引擎',
        'health_check': 'http://localhost:8006/health',
        'type': 'api'
    },
    'user_trading': {
        'name': '用户交易服务',
        'port': 8001,
        'description': '用户认证、账户管理、订单交易',
        'health_check': 'http://localhost:8001/health',
        'type': 'service'
    },
    'strategy_data': {
        'name': '策略数据服务',
        'port': 8002,
        'description': '策略管理和历史数据服务',
        'health_check': 'http://localhost:8002/health',
        'type': 'service'
    },
    'gateway': {
        'name': '网关适配服务',
        'port': 8004,
        'description': '交易网关适配服务',
        'health_check': 'http://localhost:8004/health',
        'type': 'service'
    },
    'monitor': {
        'name': '监控通知服务',
        'port': 8005,
        'description': '系统监控、告警通知',
        'health_check': 'http://localhost:8005/health',
        'type': 'service'
    },
    'dashboard': {
        'name': '服务监控仪表盘',
        'port': 8007,
        'description': '服务状态监控面板',
        'health_check': 'http://localhost:8007/health',
        'type': 'dashboard'
    }
}

def check_port_status(port):
    """检查端口是否在使用"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('localhost', port))
        sock.close()
        return result == 0
    except:
        return False

def check_service_health(health_url):
    """检查服务健康状态"""
    try:
        response = requests.get(health_url, timeout=3)
        return response.status_code == 200
    except:
        return False

def get_service_status():
    """获取所有服务状态"""
    status = {}
    for service_id, config in SERVICES.items():
        port_active = check_port_status(config['port'])
        
        # 检查健康状态
        health_ok = False
        if port_active and 'health_check' in config:
            health_ok = check_service_health(config['health_check'])
        
        status[service_id] = {
            'name': config['name'],
            'port': config['port'],
            'description': config['description'],
            'type': config['type'],
            'port_active': port_active,
            'health_ok': health_ok,
            'status': 'online' if (port_active and health_ok) else ('partial' if port_active else 'offline'),
            'last_check': datetime.now().isoformat()
        }
    
    return status

def get_system_info():
    """获取系统信息"""
    import psutil
    
    # CPU使用率
    cpu_percent = psutil.cpu_percent(interval=1)
    
    # 内存使用情况
    memory = psutil.virtual_memory()
    
    # 磁盘使用情况
    disk = psutil.disk_usage('/')
    
    return {
        'cpu_percent': cpu_percent,
        'memory': {
            'total': memory.total,
            'available': memory.available,
            'percent': memory.percent,
            'used': memory.used
        },
        'disk': {
            'total': disk.total,
            'free': disk.free,
            'used': disk.used,
            'percent': (disk.used / disk.total) * 100
        },
        'uptime': time.time() - psutil.boot_time()
    }

@app.route('/')
def index():
    """主页面"""
    return render_template('dashboard.html')

@app.route('/health')
def health():
    """健康检查端点"""
    return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()})

@app.route('/api/services')
def api_services():
    """服务状态API"""
    return jsonify(get_service_status())

@app.route('/api/system')
def api_system():
    """系统信息API"""
    try:
        return jsonify(get_system_info())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/static/<path:filename>')
def static_files(filename):
    """静态文件服务"""
    return send_from_directory(os.path.join(app.root_path, 'static'), filename)

if __name__ == '__main__':
    print("🚀 启动服务监控仪表盘...")
    print("🌐 访问地址: http://localhost:8007")
    print("📊 监控服务:", list(SERVICES.keys()))
    
    # 创建模板和静态文件目录
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    app.run(host='0.0.0.0', port=8007, debug=True)
