"""
监控通知服务 FastAPI 应用
=======================

端口: 8005
功能: 系统监控、告警通知、日志收集、性能分析
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from typing import List, Dict, Any, Optional
import uvicorn
import asyncio
from datetime import datetime, timedelta
import uuid
import psutil
import os

from src.models.schemas import (
    APIResponse, ErrorResponse, SystemMetrics, AlertRule,
    NotificationRequest, ServiceHealthCheck, HealthCheckResponse, ServiceStatus
)
from config.app_config import get_app_config
from src.core.logging import get_logger
from src.interfaces.rest.monitor_dashboard import router as dashboard_router

settings = get_app_config()
logger = get_logger("monitor_api")

# 创建FastAPI应用
app = FastAPI(
    title="VnPy Web - 监控通知服务 Pro",
    description="增强版系统监控、智能告警、性能分析、可视化仪表板",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# 注册仪表板路由
app.include_router(dashboard_router)

# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据存储
system_metrics_history = []
alert_rules = {}
service_health_cache = {}
notification_history = []
service_stats = {
    "start_time": None,
    "alerts_sent": 0,
    "health_checks": 0,
    "notifications_sent": 0
}

# 监控的服务列表 (集成架构版)
MONITORED_SERVICES = {
    "vnpy_core": {"port": 8006, "name": "🔥 VnPy集成核心服务", "type": "core"},
    "user_trading": {"port": 8001, "name": "👤 用户交易服务", "type": "auxiliary"},
    "strategy_data": {"port": 8002, "name": "📊 策略数据服务", "type": "auxiliary"},
    "gateway": {"port": 8004, "name": "🌐 网关适配服务", "type": "auxiliary"},
    # 注意：策略管理服务(8007)已集成到VnPy核心服务(8006)中
}


# === 启动事件 ===

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info("🚀 监控通知服务启动中...")
    service_stats["start_time"] = datetime.now()
    
    # 初始化默认告警规则
    await initialize_alert_rules()
    
    # 启动后台监控任务
    asyncio.create_task(background_monitoring_task())
    
    logger.info("✅ 监控通知服务启动成功")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info("⏹️ 监控通知服务关闭中...")
    logger.info("✅ 监控通知服务已关闭")


async def initialize_alert_rules():
    """初始化默认告警规则"""
    try:
        default_rules = [
            {
                "rule_id": "cpu_high",
                "name": "CPU使用率过高",
                "condition": "cpu_usage > 80",
                "threshold": 80.0,
                "message_template": "系统CPU使用率过高: {value}%",
                "is_enabled": True
            },
            {
                "rule_id": "memory_high",
                "name": "内存使用率过高", 
                "condition": "memory_usage > 85",
                "threshold": 85.0,
                "message_template": "系统内存使用率过高: {value}%",
                "is_enabled": True
            },
            {
                "rule_id": "service_down",
                "name": "服务不可用",
                "condition": "service_healthy == false",
                "threshold": 1.0,
                "message_template": "服务 {service_name} 不可用",
                "is_enabled": True
            }
        ]
        
        for rule_data in default_rules:
            rule = AlertRule(**rule_data)
            alert_rules[rule.rule_id] = rule
        
        logger.info(f"初始化告警规则完成，共 {len(alert_rules)} 条规则")
    except Exception as e:
        logger.error(f"初始化告警规则失败: {e}")


async def background_monitoring_task():
    """后台监控任务"""
    logger.info("启动后台监控任务")
    
    while True:
        try:
            # 收集系统指标
            await collect_system_metrics()
            
            # 检查服务健康状态
            await check_services_health()
            
            # 检查告警规则
            await check_alert_rules()
            
            # 每30秒执行一次
            await asyncio.sleep(30)
            
        except Exception as e:
            logger.error(f"后台监控任务异常: {e}")
            await asyncio.sleep(5)


# === 健康检查 ===

@app.get("/", response_model=APIResponse)
async def root():
    """根路径"""
    uptime = 0
    current_time = datetime.now()
    if service_stats.get("start_time"):
        uptime = (current_time - service_stats["start_time"]).total_seconds()
    
    return APIResponse(
        success=True,
        message="VnPy Web 监控通知服务 Pro 运行正常",
        data={
            "service": "监控通知服务 Pro",
            "version": "2.0.0",
            "features": [
                "🔍 增强版系统监控", 
                "📊 高级性能分析", 
                "🚨 智能告警通知", 
                "📈 实时数据收集",
                "🎯 可视化仪表板",
                "💾 数据持久化存储",
                "📱 多渠道通知",
                "🔧 服务健康检查",
                "📋 自动数据清理",
                "📥 数据导出功能"
            ],
            "uptime_seconds": int(uptime),
            "stats": {
                "total_alerts": len(alert_rules),
                "metrics_collected": len(system_metrics_history),
                "services_monitored": len(MONITORED_SERVICES),
                "notifications_sent": service_stats.get("notifications_sent", 0)
            },
            "endpoints": {
                "dashboard": "/dashboard",
                "enhanced_dashboard": "/dashboard/",
                "api_docs": "/docs",
                "health": "/health",
                "metrics": "/api/v1/metrics/system",
                "alerts": "/api/v1/alerts/active"
            }
        }
    )


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """健康检查"""
    is_healthy = True
    
    checks = {
        "service_running": True,
        "alert_rules_loaded": len(alert_rules) > 0,
        "monitoring_active": len(system_metrics_history) > 0,
        "notification_ready": True,
    }
    
    return HealthCheckResponse(
        healthy=is_healthy,
        service="监控通知服务",
        status=ServiceStatus.RUNNING,
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        checks=checks,
        version=settings.app_version
    )





@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    """监控仪表板页面"""
    try:
        # 获取当前服务的统计信息
        uptime = 0
        if service_stats["start_time"]:
            uptime = (datetime.now() - service_stats["start_time"]).total_seconds()
        
        # 获取最新系统指标
        latest_metrics = None
        if system_metrics_history:
            latest_metrics = system_metrics_history[-1]
        
        # 获取默认指标
        if not latest_metrics:
            latest_metrics = type('obj', (object,), {
                'cpu_usage': 0, 'memory_usage': 0, 'disk_usage': 0, 'active_connections': 0
            })()
        
        # 构建仪表板HTML
        dashboard_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VnPy Web 监控仪表板</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
        }}
        
        .dashboard {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }}
        
        .header {{
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }}
        
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        
        .header p {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        
        .cards-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .card {{
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            transition: transform 0.3s ease;
        }}
        
        .card:hover {{
            transform: translateY(-5px);
        }}
        
        .card-title {{
            font-size: 1.2em;
            font-weight: 600;
            color: #2d3748;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .card-value {{
            font-size: 2.2em;
            font-weight: bold;
            margin-bottom: 10px;
        }}
        
        .card-label {{
            color: #718096;
            font-size: 0.9em;
        }}
        
        .status-good {{ color: #48bb78; }}
        .status-warning {{ color: #ed8936; }}
        .status-error {{ color: #f56565; }}
        
        .services-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
        }}
        
        .service-card {{
            background: white;
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            border-left: 4px solid #667eea;
        }}
        
        .service-status {{
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 600;
            margin-top: 10px;
        }}
        
        .status-running {{ background: #c6f6d5; color: #2f855a; }}
        .status-stopped {{ background: #fed7d7; color: #c53030; }}
        .status-unknown {{ background: #e2e8f0; color: #4a5568; }}
        
        .refresh-btn {{
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            padding: 12px 25px;
            border-radius: 25px;
            font-weight: 600;
            cursor: pointer;
            margin: 20px auto;
            display: block;
            transition: all 0.3s ease;
        }}
        
        .refresh-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
        }}
        
        .timestamp {{
            text-align: center;
            color: white;
            opacity: 0.8;
            font-size: 0.9em;
            margin-top: 20px;
        }}
        
        @media (max-width: 768px) {{
            .cards-grid {{
                grid-template-columns: 1fr;
            }}
            .services-grid {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
    <script>
        async function refreshData() {{
            try {{
                // 获取系统指标
                const metricsResponse = await fetch('/api/v1/metrics/system');
                const metricsData = await metricsResponse.json();
                
                // 获取服务健康状态
                const healthResponse = await fetch('/api/v1/services/health');
                const healthData = await healthResponse.json();
                
                // 更新页面数据
                updateDashboard(metricsData.data, healthData.data);
                
                // 更新时间戳
                document.getElementById('last-update').textContent = 
                    '最后更新: ' + new Date().toLocaleString('zh-CN');
                    
            }} catch (error) {{
                console.error('刷新数据失败:', error);
            }}
        }}
        
        function updateDashboard(metrics, services) {{
            // 更新系统指标
            if (metrics) {{
                document.getElementById('cpu-value').textContent = metrics.cpu_usage.toFixed(1) + '%';
                document.getElementById('memory-value').textContent = metrics.memory_usage.toFixed(1) + '%';
                document.getElementById('disk-value').textContent = metrics.disk_usage.toFixed(1) + '%';
                document.getElementById('connections-value').textContent = metrics.active_connections;
                
                // 更新状态颜色
                updateStatusColor('cpu-value', metrics.cpu_usage, 80);
                updateStatusColor('memory-value', metrics.memory_usage, 85);
                updateStatusColor('disk-value', metrics.disk_usage, 90);
            }}
            
            // 更新服务状态
            if (services && Array.isArray(services)) {{
                services.forEach((service, index) => {{
                    const statusElement = document.getElementById(`service-status-${{index}}`);
                    if (statusElement) {{
                        statusElement.textContent = service.healthy ? '运行正常' : '异常';
                        statusElement.className = `service-status ${{service.healthy ? 'status-running' : 'status-stopped'}}`;
                    }}
                }});
            }}
        }}
        
        function updateStatusColor(elementId, value, threshold) {{
            const element = document.getElementById(elementId);
            if (value > threshold) {{
                element.className = 'card-value status-error';
            }} else if (value > threshold * 0.8) {{
                element.className = 'card-value status-warning';
            }} else {{
                element.className = 'card-value status-good';
            }}
        }}
        
        // 自动刷新
        setInterval(refreshData, 30000); // 每30秒刷新一次
        
        // 页面加载后立即刷新一次数据
        window.addEventListener('load', refreshData);
    </script>
</head>
<body>
    <div class="dashboard">
        <div class="header">
            <h1>🚀 VnPy Web 监控仪表板</h1>
            <p>实时系统监控 • 服务状态 • 性能分析</p>
        </div>
        
        <div class="cards-grid">
            <div class="card">
                <div class="card-title">🖥️ CPU使用率</div>
                <div id="cpu-value" class="card-value status-good">{latest_metrics.cpu_usage:.1f}%</div>
                <div class="card-label">处理器占用</div>
            </div>
            
            <div class="card">
                <div class="card-title">🧠 内存使用率</div>
                <div id="memory-value" class="card-value status-good">{latest_metrics.memory_usage:.1f}%</div>
                <div class="card-label">内存占用</div>
            </div>
            
            <div class="card">
                <div class="card-title">💾 磁盘使用率</div>
                <div id="disk-value" class="card-value status-good">{latest_metrics.disk_usage:.1f}%</div>
                <div class="card-label">存储占用</div>
            </div>
            
            <div class="card">
                <div class="card-title">🔗 活跃连接</div>
                <div id="connections-value" class="card-value">{latest_metrics.active_connections}</div>
                <div class="card-label">网络连接数</div>
            </div>
            
            <div class="card">
                <div class="card-title">⏱️ 服务运行时间</div>
                <div class="card-value">{int(uptime // 3600)}h {int((uptime % 3600) // 60)}m</div>
                <div class="card-label">持续运行</div>
            </div>
            
            <div class="card">
                <div class="card-title">📊 监控统计</div>
                <div class="card-value">{service_stats.get('alerts_sent', 0)}</div>
                <div class="card-label">告警发送</div>
            </div>
        </div>
        
        <div class="card">
            <div class="card-title">🔧 微服务状态</div>
            <div class="services-grid">
"""
        
        # 添加服务卡片
        for i, (service_key, service_info) in enumerate(MONITORED_SERVICES.items()):
            dashboard_html += f"""
                <div class="service-card">
                    <h4>{service_info['name']}</h4>
                    <div>端口: {service_info['port']}</div>
                    <div id="service-status-{i}" class="service-status status-unknown">检查中...</div>
                </div>"""
        
        dashboard_html += f"""
            </div>
        </div>
        
        <button class="refresh-btn" onclick="refreshData()">🔄 刷新数据</button>
        
        <div id="last-update" class="timestamp">
            最后更新: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        </div>
    </div>
</body>
</html>
        """
        
        return dashboard_html
        
    except Exception as e:
        logger.error(f"生成仪表板页面失败: {e}")
        return HTMLResponse(
            content=f"<h1>监控仪表板暂时不可用</h1><p>错误: {str(e)}</p>",
            status_code=500
    )


# === 系统监控API ===

@app.get("/api/v1/metrics/system", response_model=APIResponse)
async def get_system_metrics():
    """获取系统指标"""
    try:
        # 获取实时系统指标
        metrics = await collect_current_system_metrics()
        
        return APIResponse(
            success=True,
            message="获取系统指标成功",
            data=metrics.__dict__
        )
    except Exception as e:
        logger.error(f"获取系统指标失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/metrics/history", response_model=APIResponse)
async def get_metrics_history(hours: int = 1):
    """获取历史指标数据"""
    try:
        # 过滤指定时间范围内的数据
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        filtered_metrics = []
        for metric in system_metrics_history:
            metric_time = datetime.strptime(metric.timestamp, "%Y-%m-%d %H:%M:%S")
            if metric_time >= cutoff_time:
                filtered_metrics.append(metric.__dict__)
        
        return APIResponse(
            success=True,
            message=f"获取 {hours} 小时历史指标成功，共 {len(filtered_metrics)} 条记录",
            data=filtered_metrics
        )
    except Exception as e:
        logger.error(f"获取历史指标失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def collect_system_metrics():
    """收集系统指标"""
    try:
        metrics = await collect_current_system_metrics()
        
        # 添加到历史记录
        system_metrics_history.append(metrics)
        
        # 只保留最近24小时的数据
        cutoff_time = datetime.now() - timedelta(hours=24)
        system_metrics_history[:] = [
            m for m in system_metrics_history 
            if datetime.strptime(m.timestamp, "%Y-%m-%d %H:%M:%S") >= cutoff_time
        ]
        
    except Exception as e:
        logger.error(f"收集系统指标失败: {e}")


async def collect_current_system_metrics():
    """收集当前系统指标"""
    try:
        # 获取CPU使用率
        cpu_usage = psutil.cpu_percent(interval=1)
        
        # 获取内存使用率
        memory = psutil.virtual_memory()
        memory_usage = memory.percent
        
        # 获取磁盘使用率
        disk = psutil.disk_usage('/')
        disk_usage = (disk.used / disk.total) * 100
        
        # 获取网络IO
        network = psutil.net_io_counters()
        network_io = {
            "bytes_sent": network.bytes_sent,
            "bytes_recv": network.bytes_recv
        }
        
        # 获取活跃连接数
        connections = len(psutil.net_connections())
        
        metrics = SystemMetrics(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            cpu_usage=cpu_usage,
            memory_usage=memory_usage,
            disk_usage=disk_usage,
            network_io=network_io,
            active_connections=connections
        )
        
        return metrics
        
    except Exception as e:
        logger.error(f"收集当前系统指标失败: {e}")
        # 返回默认值
        return SystemMetrics(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            cpu_usage=0.0,
            memory_usage=0.0,
            disk_usage=0.0,
            network_io={"bytes_sent": 0, "bytes_recv": 0},
            active_connections=0
        )


# === 服务监控API ===

@app.get("/api/v1/services/health", response_model=APIResponse)
async def get_all_services_health():
    """获取所有服务健康状态"""
    try:
        service_stats["health_checks"] += 1
        
        health_data = []
        for service_key, service_info in MONITORED_SERVICES.items():
            if service_key in service_health_cache:
                health_data.append(service_health_cache[service_key].__dict__)
            else:
                # 如果没有缓存数据，返回未知状态
                health_data.append({
                    "service_name": service_info["name"],
                    "status": "unknown",
                    "healthy": False,
                    "last_check": "never",
                    "response_time": 0.0,
                    "error_message": "未检查"
                })
        
        return APIResponse(
            success=True,
            message=f"获取服务健康状态成功，共 {len(health_data)} 个服务",
            data=health_data
        )
    except Exception as e:
        logger.error(f"获取服务健康状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/services/{service_name}/health", response_model=APIResponse)
async def get_service_health(service_name: str):
    """获取指定服务健康状态"""
    try:
        if service_name in service_health_cache:
            health_data = service_health_cache[service_name]
            return APIResponse(
                success=True,
                message=f"获取服务 {service_name} 健康状态成功",
                data=health_data.__dict__
            )
        else:
            raise HTTPException(status_code=404, detail=f"服务 {service_name} 监控数据不存在")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取服务健康状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def check_services_health():
    """检查所有服务健康状态"""
    try:
        import aiohttp
        
        for service_key, service_info in MONITORED_SERVICES.items():
            try:
                start_time = datetime.now()
                
                # 尝试访问服务的健康检查接口
                timeout = aiohttp.ClientTimeout(total=5)
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    url = f"http://127.0.0.1:{service_info['port']}/health"
                    async with session.get(url) as response:
                        response_time = (datetime.now() - start_time).total_seconds()
                        
                        if response.status == 200:
                            health_check = ServiceHealthCheck(
                                service_name=service_info["name"],
                                status=ServiceStatus.RUNNING,
                                healthy=True,
                                last_check=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                response_time=response_time,
                                error_message=None
                            )
                        else:
                            health_check = ServiceHealthCheck(
                                service_name=service_info["name"],
                                status=ServiceStatus.ERROR,
                                healthy=False,
                                last_check=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                response_time=response_time,
                                error_message=f"HTTP {response.status}"
                            )
            
            except Exception as e:
                health_check = ServiceHealthCheck(
                    service_name=service_info["name"],
                    status=ServiceStatus.ERROR,
                    healthy=False,
                    last_check=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    response_time=0.0,
                    error_message=str(e)
                )
            
            service_health_cache[service_key] = health_check
            
    except Exception as e:
        logger.error(f"检查服务健康状态失败: {e}")


# === 告警管理API ===

@app.get("/api/v1/alerts/rules", response_model=APIResponse)
async def get_alert_rules():
    """获取所有告警规则"""
    try:
        rules = [rule.__dict__ for rule in alert_rules.values()]
        return APIResponse(
            success=True,
            message=f"获取告警规则成功，共 {len(rules)} 条规则",
            data=rules
        )
    except Exception as e:
        logger.error(f"获取告警规则失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/alerts/rules", response_model=APIResponse)
async def create_alert_rule(rule: AlertRule):
    """创建告警规则"""
    try:
        alert_rules[rule.rule_id] = rule
        
        return APIResponse(
            success=True,
            message=f"创建告警规则成功: {rule.name}",
            data=rule.__dict__
        )
    except Exception as e:
        logger.error(f"创建告警规则失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def check_alert_rules():
    """检查告警规则"""
    try:
        if not system_metrics_history:
            return
        
        # 获取最新的指标数据
        latest_metrics = system_metrics_history[-1]
        
        for rule in alert_rules.values():
            if not rule.is_enabled:
                continue
            
            # 简单的规则检查
            triggered = False
            
            if rule.rule_id == "cpu_high" and latest_metrics.cpu_usage > rule.threshold:
                triggered = True
                message = rule.message_template.format(value=latest_metrics.cpu_usage)
            elif rule.rule_id == "memory_high" and latest_metrics.memory_usage > rule.threshold:
                triggered = True
                message = rule.message_template.format(value=latest_metrics.memory_usage)
            
            if triggered:
                await send_alert_notification(rule.name, message)
                
    except Exception as e:
        logger.error(f"检查告警规则失败: {e}")


# === 通知API ===

@app.post("/api/v1/notifications/send", response_model=APIResponse)
async def send_notification(request: NotificationRequest, background_tasks: BackgroundTasks):
    """发送通知"""
    try:
        notification_id = f"notify_{uuid.uuid4().hex[:8]}"
        
        # 添加后台任务发送通知
        background_tasks.add_task(
            process_notification,
            notification_id, request.title, request.message, request.level, request.channels
        )
        
        return APIResponse(
            success=True,
            message=f"通知发送任务已创建: {notification_id}",
            data={
                "notification_id": notification_id,
                "title": request.title,
                "channels": request.channels
            }
        )
    except Exception as e:
        logger.error(f"发送通知失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def process_notification(notification_id: str, title: str, message: str, level: str, channels: List[str]):
    """处理通知发送"""
    try:
        service_stats["notifications_sent"] += 1
        
        # 模拟不同渠道的通知发送
        for channel in channels:
            if channel == "email":
                await send_email_notification(title, message)
            elif channel == "sms":
                await send_sms_notification(title, message)
            elif channel == "webhook":
                await send_webhook_notification(title, message)
        
        # 记录通知历史
        notification_history.append({
            "notification_id": notification_id,
            "title": title,
            "message": message,
            "level": level,
            "channels": channels,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "sent"
        })
        
        logger.info(f"通知发送完成: {notification_id}")
        
    except Exception as e:
        logger.error(f"处理通知失败: {e}")


async def send_alert_notification(rule_name: str, message: str):
    """发送告警通知"""
    try:
        service_stats["alerts_sent"] += 1
        
        # 创建通知记录
        notification_id = f"alert_{uuid.uuid4().hex[:8]}"
        
        await process_notification(
            notification_id, f"告警: {rule_name}", message, "warning", ["email"]
        )
        
    except Exception as e:
        logger.error(f"发送告警通知失败: {e}")


async def send_email_notification(title: str, message: str):
    """发送邮件通知"""
    # 模拟邮件发送
    logger.info(f"📧 邮件通知: {title} - {message}")
    await asyncio.sleep(0.1)


async def send_sms_notification(title: str, message: str):
    """发送短信通知"""
    # 模拟短信发送
    logger.info(f"📱 短信通知: {title} - {message}")
    await asyncio.sleep(0.1)


async def send_webhook_notification(title: str, message: str):
    """发送Webhook通知"""
    # 模拟Webhook发送
    logger.info(f"🔗 Webhook通知: {title} - {message}")
    await asyncio.sleep(0.1)


@app.get("/api/v1/notifications/history", response_model=APIResponse)
async def get_notification_history(limit: int = 50):
    """获取通知历史"""
    try:
        # 返回最近的通知记录
        recent_notifications = notification_history[-limit:]
        
        return APIResponse(
            success=True,
            message=f"获取通知历史成功，共 {len(recent_notifications)} 条记录",
            data=recent_notifications
        )
    except Exception as e:
        logger.error(f"获取通知历史失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 统计信息API ===

@app.get("/api/v1/stats", response_model=APIResponse)
async def get_service_stats():
    """获取服务统计信息"""
    try:
        uptime = 0
        if service_stats["start_time"]:
            uptime = (datetime.now() - service_stats["start_time"]).total_seconds()
        
        healthy_services = len([
            h for h in service_health_cache.values() if h.healthy
        ])
        
        stats = {
            **service_stats,
            "uptime_seconds": int(uptime),
            "alert_rules_count": len(alert_rules),
            "metrics_history_count": len(system_metrics_history),
            "monitored_services": len(MONITORED_SERVICES),
            "healthy_services": healthy_services,
            "notification_history_count": len(notification_history)
        }
        
        return APIResponse(
            success=True,
            message="获取服务统计成功",
            data=stats
        )
    except Exception as e:
        logger.error(f"获取服务统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 启动函数 ===

def start_monitor_service():
    """启动监控通知服务"""
    logger.info("启动监控通知服务 - 端口: 8005")
    from config.app_config import get_app_config
    settings = get_app_config()
    service_config = settings.get_service_config("monitor")
    
    uvicorn.run(
        app,  # 直接使用app对象
        host=settings.service_host,
        port=service_config["port"],
        reload=False,
        log_config=None,  # 使用自定义日志配置
        access_log=False  # 禁用访问日志避免重复
    )


if __name__ == "__main__":
    start_monitor_service()
