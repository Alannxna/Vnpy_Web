"""
监控仪表板 API
=============

提供增强的监控仪表板功能，包括实时图表、告警管理等
"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json

from src.core.logging import get_logger
from src.models.schemas import APIResponse
from src.domain.monitoring.monitor_service import get_metrics_manager
from src.domain.monitoring.monitor_service import get_alert_manager
from config.monitor_config import DASHBOARD_CONFIG, MONITORED_SERVICES_DETAILED

logger = get_logger("monitor_dashboard")

# 创建路由器
router = APIRouter(prefix="/dashboard", tags=["监控仪表板"])


# ====================== 仪表板页面 ======================

@router.get("/", response_class=HTMLResponse)
async def enhanced_dashboard():
    """增强的监控仪表板"""
    try:
        # 获取基础数据
        metrics_manager = get_metrics_manager()
        alert_manager = get_alert_manager()
        
        # 获取最新指标
        latest_metrics = metrics_manager.get_latest_metrics(limit=50)
        active_alerts = alert_manager.get_active_alerts()
        
        # 计算汇总数据
        system_metrics = _calculate_system_summary(latest_metrics)
        service_status = await _get_services_status()
        
        # 生成仪表板HTML
        dashboard_html = _generate_enhanced_dashboard_html(
            system_metrics, service_status, active_alerts
        )
        
        return HTMLResponse(content=dashboard_html)
        
    except Exception as e:
        logger.error(f"生成增强仪表板失败: {e}")
        return HTMLResponse(
            content=f"<h1>仪表板暂时不可用</h1><p>错误: {str(e)}</p>",
            status_code=500
        )


def _generate_enhanced_dashboard_html(system_metrics: Dict[str, Any], 
                                    service_status: List[Dict], 
                                    active_alerts: List) -> str:
    """生成增强的仪表板HTML"""
    
    # 计算告警统计
    alert_counts = {"critical": 0, "error": 0, "warning": 0, "info": 0}
    for alert in active_alerts:
        level = alert.level.value if hasattr(alert.level, 'value') else str(alert.level)
        alert_counts[level] = alert_counts.get(level, 0) + 1
    
    # 计算服务健康统计
    healthy_services = sum(1 for s in service_status if s.get("healthy", False))
    total_services = len(service_status)
    
    return f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VnPy Web 监控仪表板 Pro</title>
    <link href="https://cdn.jsdelivr.net/npm/chart.js@3.9.1/dist/chart.min.js" rel="preload" as="script">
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
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }}
        
        .header {{
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }}
        
        .header h1 {{
            font-size: 2.8em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}
        
        .header .subtitle {{
            font-size: 1.2em;
            opacity: 0.9;
            margin-bottom: 15px;
        }}
        
        .header .status-bar {{
            display: flex;
            justify-content: center;
            gap: 30px;
            flex-wrap: wrap;
        }}
        
        .status-item {{
            background: rgba(255,255,255,0.1);
            padding: 10px 20px;
            border-radius: 20px;
            backdrop-filter: blur(10px);
        }}
        
        .grid-container {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .card {{
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }}
        
        .card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 20px 40px rgba(0,0,0,0.2);
        }}
        
        .card-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 20px;
        }}
        
        .card-title {{
            font-size: 1.2em;
            font-weight: 600;
            color: #2d3748;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .card-value {{
            font-size: 2.5em;
            font-weight: bold;
            margin-bottom: 10px;
        }}
        
        .card-trend {{
            font-size: 0.9em;
            display: flex;
            align-items: center;
            gap: 5px;
        }}
        
        .status-good {{ color: #48bb78; }}
        .status-warning {{ color: #ed8936; }}
        .status-error {{ color: #f56565; }}
        .status-critical {{ color: #c53030; }}
        
        .chart-container {{
            position: relative;
            height: 300px;
            margin-top: 20px;
        }}
        
        .mini-chart {{
            height: 150px;
        }}
        
        .services-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 15px;
        }}
        
        .service-card {{
            background: white;
            border-radius: 12px;
            padding: 20px;
            border-left: 4px solid #667eea;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}
        
        .service-info h4 {{
            margin-bottom: 5px;
            color: #2d3748;
        }}
        
        .service-info .service-port {{
            color: #718096;
            font-size: 0.9em;
        }}
        
        .service-status {{
            display: inline-block;
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 600;
        }}
        
        .status-running {{ background: #c6f6d5; color: #2f855a; }}
        .status-stopped {{ background: #fed7d7; color: #c53030; }}
        .status-unknown {{ background: #e2e8f0; color: #4a5568; }}
        
        .alerts-container {{
            max-height: 400px;
            overflow-y: auto;
        }}
        
        .alert-item {{
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 10px;
            border-left: 4px solid;
            background: #f7fafc;
        }}
        
        .alert-critical {{ border-left-color: #c53030; }}
        .alert-error {{ border-left-color: #f56565; }}
        .alert-warning {{ border-left-color: #ed8936; }}
        .alert-info {{ border-left-color: #4299e1; }}
        
        .alert-title {{
            font-weight: 600;
            margin-bottom: 5px;
        }}
        
        .alert-description {{
            font-size: 0.9em;
            color: #718096;
            margin-bottom: 5px;
        }}
        
        .alert-time {{
            font-size: 0.8em;
            color: #a0aec0;
        }}
        
        .controls {{
            display: flex;
            justify-content: center;
            gap: 15px;
            margin: 30px 0;
            flex-wrap: wrap;
        }}
        
        .btn {{
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            padding: 12px 25px;
            border-radius: 25px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }}
        
        .btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
        }}
        
        .btn-secondary {{
            background: linear-gradient(135deg, #4a5568, #2d3748);
        }}
        
        .timestamp {{
            text-align: center;
            color: white;
            opacity: 0.8;
            font-size: 0.9em;
            margin-top: 20px;
        }}
        
        .loading {{
            text-align: center;
            padding: 20px;
            color: #718096;
        }}
        
        @media (max-width: 768px) {{
            .grid-container {{
                grid-template-columns: 1fr;
            }}
            .services-grid {{
                grid-template-columns: 1fr;
            }}
            .controls {{
                flex-direction: column;
                align-items: center;
            }}
        }}
    </style>
</head>
<body>
    <div class="dashboard">
        <div class="header">
            <h1>🚀 VnPy Web 监控仪表板 Pro</h1>
            <div class="subtitle">实时系统监控 • 智能告警 • 性能分析 • 服务管理</div>
            <div class="status-bar">
                <div class="status-item">
                    <span>🖥️ 系统负载: </span>
                    <span id="system-load">{system_metrics.get('cpu_usage', 0):.1f}%</span>
                </div>
                <div class="status-item">
                    <span>📊 活跃告警: </span>
                    <span id="active-alerts-count">{len(active_alerts)}</span>
                </div>
                <div class="status-item">
                    <span>🔧 健康服务: </span>
                    <span id="healthy-services">{healthy_services}/{total_services}</span>
                </div>
                <div class="status-item">
                    <span>⏰ 运行时间: </span>
                    <span id="uptime">{system_metrics.get('uptime_hours', 0):.1f}h</span>
                </div>
            </div>
        </div>
        
        <!-- 核心指标卡片 -->
        <div class="grid-container">
            <div class="card">
                <div class="card-header">
                    <div class="card-title">🖥️ CPU使用率</div>
                    <div class="card-trend">
                        <span id="cpu-trend">📈 正常</span>
                    </div>
                </div>
                <div id="cpu-value" class="card-value status-good">{system_metrics.get('cpu_usage', 0):.1f}%</div>
                <div class="chart-container mini-chart">
                    <canvas id="cpu-chart"></canvas>
                </div>
            </div>
            
            <div class="card">
                <div class="card-header">
                    <div class="card-title">🧠 内存使用率</div>
                    <div class="card-trend">
                        <span id="memory-trend">📊 稳定</span>
                    </div>
                </div>
                <div id="memory-value" class="card-value status-good">{system_metrics.get('memory_usage', 0):.1f}%</div>
                <div class="chart-container mini-chart">
                    <canvas id="memory-chart"></canvas>
                </div>
            </div>
            
            <div class="card">
                <div class="card-header">
                    <div class="card-title">💾 磁盘使用率</div>
                    <div class="card-trend">
                        <span id="disk-trend">💿 良好</span>
                    </div>
                </div>
                <div id="disk-value" class="card-value status-good">{system_metrics.get('disk_usage', 0):.1f}%</div>
                <div class="chart-container mini-chart">
                    <canvas id="disk-chart"></canvas>
                </div>
            </div>
            
            <div class="card">
                <div class="card-header">
                    <div class="card-title">🌐 网络活动</div>
                    <div class="card-trend">
                        <span id="network-trend">📶 正常</span>
                    </div>
                </div>
                <div id="network-value" class="card-value">{system_metrics.get('network_connections', 0)}</div>
                <div style="font-size: 0.9em; color: #718096;">活跃连接</div>
            </div>
        </div>
        
        <!-- 服务状态和告警 -->
        <div class="grid-container">
            <div class="card" style="grid-column: span 2;">
                <div class="card-title">🔧 微服务状态监控</div>
                <div class="services-grid" id="services-grid">
                    <!-- 服务状态将由JavaScript动态加载 -->
                    <div class="loading">正在加载服务状态...</div>
                </div>
            </div>
            
            <div class="card">
                <div class="card-title">🚨 活跃告警</div>
                <div class="alerts-container" id="alerts-container">
                    <!-- 告警列表将由JavaScript动态加载 -->
                    <div class="loading">正在加载告警信息...</div>
                </div>
            </div>
        </div>
        
        <!-- 详细图表 -->
        <div class="grid-container">
            <div class="card" style="grid-column: span 2;">
                <div class="card-title">📈 系统性能趋势</div>
                <div class="chart-container">
                    <canvas id="performance-trend-chart"></canvas>
                </div>
            </div>
            
            <div class="card">
                <div class="card-title">📊 告警统计</div>
                <div class="chart-container mini-chart">
                    <canvas id="alerts-pie-chart"></canvas>
                </div>
            </div>
        </div>
        
        <!-- 控制按钮 -->
        <div class="controls">
            <button class="btn" onclick="refreshData()">🔄 刷新数据</button>
            <button class="btn btn-secondary" onclick="toggleAutoRefresh()">⏸️ 暂停自动刷新</button>
            <button class="btn btn-secondary" onclick="exportData()">📥 导出数据</button>
            <button class="btn btn-secondary" onclick="openSettings()">⚙️ 设置</button>
        </div>
        
        <div id="last-update" class="timestamp">
            最后更新: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        </div>
    </div>
    
    <!-- Chart.js -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script>
        // 全局变量
        let autoRefreshEnabled = true;
        let autoRefreshInterval;
        let charts = {{}};
        
        // 初始化图表
        function initializeCharts() {{
            // CPU趋势图
            const cpuCtx = document.getElementById('cpu-chart').getContext('2d');
            charts.cpu = new Chart(cpuCtx, {{
                type: 'line',
                data: {{
                    labels: [],
                    datasets: [{{
                        label: 'CPU使用率',
                        data: [],
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        fill: true,
                        tension: 0.4
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{ display: false }}
                    }},
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            max: 100
                        }}
                    }}
                }}
            }});
            
            // 内存趋势图
            const memoryCtx = document.getElementById('memory-chart').getContext('2d');
            charts.memory = new Chart(memoryCtx, {{
                type: 'line',
                data: {{
                    labels: [],
                    datasets: [{{
                        label: '内存使用率',
                        data: [],
                        borderColor: '#48bb78',
                        backgroundColor: 'rgba(72, 187, 120, 0.1)',
                        fill: true,
                        tension: 0.4
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{ display: false }}
                    }},
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            max: 100
                        }}
                    }}
                }}
            }});
            
            // 磁盘使用图
            const diskCtx = document.getElementById('disk-chart').getContext('2d');
            charts.disk = new Chart(diskCtx, {{
                type: 'doughnut',
                data: {{
                    labels: ['已使用', '可用'],
                    datasets: [{{
                        data: [{system_metrics.get('disk_usage', 0):.1f}, {100 - system_metrics.get('disk_usage', 0):.1f}],
                        backgroundColor: ['#f56565', '#e2e8f0'],
                        borderWidth: 0
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{ display: false }}
                    }}
                }}
            }});
            
            // 告警饼图
            const alertsCtx = document.getElementById('alerts-pie-chart').getContext('2d');
            charts.alerts = new Chart(alertsCtx, {{
                type: 'doughnut',
                data: {{
                    labels: ['严重', '错误', '警告', '信息'],
                    datasets: [{{
                        data: [{alert_counts['critical']}, {alert_counts['error']}, {alert_counts['warning']}, {alert_counts['info']}],
                        backgroundColor: ['#c53030', '#f56565', '#ed8936', '#4299e1'],
                        borderWidth: 2,
                        borderColor: '#fff'
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{
                            position: 'bottom'
                        }}
                    }}
                }}
            }});
            
            // 性能趋势图
            const performanceCtx = document.getElementById('performance-trend-chart').getContext('2d');
            charts.performance = new Chart(performanceCtx, {{
                type: 'line',
                data: {{
                    labels: [],
                    datasets: [
                        {{
                            label: 'CPU使用率',
                            data: [],
                            borderColor: '#667eea',
                            backgroundColor: 'rgba(102, 126, 234, 0.1)',
                            yAxisID: 'y'
                        }},
                        {{
                            label: '内存使用率',
                            data: [],
                            borderColor: '#48bb78',
                            backgroundColor: 'rgba(72, 187, 120, 0.1)',
                            yAxisID: 'y'
                        }},
                        {{
                            label: '网络连接',
                            data: [],
                            borderColor: '#ed8936',
                            backgroundColor: 'rgba(237, 137, 54, 0.1)',
                            yAxisID: 'y1'
                        }}
                    ]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: {{
                        mode: 'index',
                        intersect: false,
                    }},
                    scales: {{
                        y: {{
                            type: 'linear',
                            display: true,
                            position: 'left',
                            max: 100
                        }},
                        y1: {{
                            type: 'linear',
                            display: true,
                            position: 'right',
                            grid: {{
                                drawOnChartArea: false,
                            }},
                        }}
                    }}
                }}
            }});
        }}
        
        // 刷新数据
        async function refreshData() {{
            try {{
                // 获取系统指标
                const metricsResponse = await fetch('/api/v1/metrics/system');
                const metricsData = await metricsResponse.json();
                
                // 获取服务健康状态
                const healthResponse = await fetch('/api/v1/services/health');
                const healthData = await healthResponse.json();
                
                // 获取告警信息
                const alertsResponse = await fetch('/api/v1/alerts/active');
                const alertsData = await alertsResponse.json();
                
                // 更新页面数据
                updateDashboard(metricsData.data, healthData.data, alertsData.data || []);
                
                // 更新时间戳
                document.getElementById('last-update').textContent = 
                    '最后更新: ' + new Date().toLocaleString('zh-CN');
                    
            }} catch (error) {{
                console.error('刷新数据失败:', error);
            }}
        }}
        
        // 更新仪表板
        function updateDashboard(metrics, services, alerts) {{
            if (metrics) {{
                // 更新数值显示
                updateMetricValue('cpu-value', metrics.cpu_usage, 80);
                updateMetricValue('memory-value', metrics.memory_usage, 85);
                updateMetricValue('disk-value', metrics.disk_usage, 90);
                document.getElementById('network-value').textContent = metrics.active_connections || 0;
                
                // 更新状态栏
                document.getElementById('system-load').textContent = metrics.cpu_usage.toFixed(1) + '%';
                
                // 更新图表
                updateCharts(metrics);
            }}
            
            // 更新服务状态
            if (services) {{
                updateServicesDisplay(services);
            }}
            
            // 更新告警
            if (alerts) {{
                updateAlertsDisplay(alerts);
                document.getElementById('active-alerts-count').textContent = alerts.length;
            }}
        }}
        
        function updateMetricValue(elementId, value, threshold) {{
            const element = document.getElementById(elementId);
            element.textContent = value.toFixed(1) + '%';
            
            // 更新颜色
            element.className = 'card-value ';
            if (value > threshold) {{
                element.className += 'status-error';
            }} else if (value > threshold * 0.8) {{
                element.className += 'status-warning';
            }} else {{
                element.className += 'status-good';
            }}
        }}
        
        function updateCharts(metrics) {{
            const now = new Date().toLocaleTimeString();
            
            // 更新CPU图表
            if (charts.cpu) {{
                charts.cpu.data.labels.push(now);
                charts.cpu.data.datasets[0].data.push(metrics.cpu_usage);
                
                // 保持最近20个数据点
                if (charts.cpu.data.labels.length > 20) {{
                    charts.cpu.data.labels.shift();
                    charts.cpu.data.datasets[0].data.shift();
                }}
                
                charts.cpu.update('none');
            }}
            
            // 更新内存图表
            if (charts.memory) {{
                charts.memory.data.labels.push(now);
                charts.memory.data.datasets[0].data.push(metrics.memory_usage);
                
                if (charts.memory.data.labels.length > 20) {{
                    charts.memory.data.labels.shift();
                    charts.memory.data.datasets[0].data.shift();
                }}
                
                charts.memory.update('none');
            }}
            
            // 更新磁盘图表
            if (charts.disk) {{
                charts.disk.data.datasets[0].data = [metrics.disk_usage, 100 - metrics.disk_usage];
                charts.disk.update('none');
            }}
            
            // 更新性能趋势图
            if (charts.performance) {{
                charts.performance.data.labels.push(now);
                charts.performance.data.datasets[0].data.push(metrics.cpu_usage);
                charts.performance.data.datasets[1].data.push(metrics.memory_usage);
                charts.performance.data.datasets[2].data.push(metrics.active_connections || 0);
                
                // 保持最近30个数据点
                if (charts.performance.data.labels.length > 30) {{
                    charts.performance.data.labels.shift();
                    charts.performance.data.datasets.forEach(dataset => dataset.data.shift());
                }}
                
                charts.performance.update('none');
            }}
        }}
        
        function updateServicesDisplay(services) {{
            const container = document.getElementById('services-grid');
            
            if (!Array.isArray(services)) {{
                container.innerHTML = '<div class="loading">无服务数据</div>';
                return;
            }}
            
            container.innerHTML = services.map(service => `
                <div class="service-card">
                    <div class="service-info">
                        <h4>${{service.service_name || '未知服务'}}</h4>
                        <div class="service-port">端口: ${{service.port || 'N/A'}}</div>
                    </div>
                    <div class="service-status ${{service.healthy ? 'status-running' : 'status-stopped'}}">
                        ${{service.healthy ? '运行正常' : '异常'}}
                    </div>
                </div>
            `).join('');
        }}
        
        function updateAlertsDisplay(alerts) {{
            const container = document.getElementById('alerts-container');
            
            if (!Array.isArray(alerts) || alerts.length === 0) {{
                container.innerHTML = '<div class="loading">暂无活跃告警</div>';
                return;
            }}
            
            container.innerHTML = alerts.map(alert => `
                <div class="alert-item alert-${{alert.level}}">
                    <div class="alert-title">${{alert.title}}</div>
                    <div class="alert-description">${{alert.description || alert.message}}</div>
                    <div class="alert-time">触发时间: ${{alert.triggered_at || alert.created_at}}</div>
                </div>
            `).join('');
        }}
        
        function toggleAutoRefresh() {{
            autoRefreshEnabled = !autoRefreshEnabled;
            const btn = event.target;
            
            if (autoRefreshEnabled) {{
                btn.textContent = '⏸️ 暂停自动刷新';
                startAutoRefresh();
            }} else {{
                btn.textContent = '▶️ 开始自动刷新';
                if (autoRefreshInterval) {{
                    clearInterval(autoRefreshInterval);
                }}
            }}
        }}
        
        function startAutoRefresh() {{
            if (autoRefreshInterval) {{
                clearInterval(autoRefreshInterval);
            }}
            autoRefreshInterval = setInterval(refreshData, 30000); // 每30秒刷新
        }}
        
        function exportData() {{
            // TODO: 实现数据导出功能
            alert('数据导出功能开发中...');
        }}
        
        function openSettings() {{
            // TODO: 实现设置功能
            alert('设置功能开发中...');
        }}
        
        // 页面加载完成后初始化
        document.addEventListener('DOMContentLoaded', function() {{
            initializeCharts();
            refreshData();
            
            // 启动自动刷新
            if (autoRefreshEnabled) {{
                startAutoRefresh();
            }}
        }});
        
        // 页面卸载时清理定时器
        window.addEventListener('beforeunload', function() {{
            if (autoRefreshInterval) {{
                clearInterval(autoRefreshInterval);
            }}
        }});
    </script>
</body>
</html>
    """


def _calculate_system_summary(metrics: List) -> Dict[str, Any]:
    """计算系统指标汇总"""
    if not metrics:
        return {
            "cpu_usage": 0.0,
            "memory_usage": 0.0,
            "disk_usage": 0.0,
            "network_connections": 0,
            "uptime_hours": 0.0
        }
    
    # 获取最新的系统指标
    cpu_metrics = [m for m in metrics if m.metric_name == "cpu_usage_percent"]
    memory_metrics = [m for m in metrics if m.metric_name == "memory_usage_percent"]
    disk_metrics = [m for m in metrics if m.metric_name == "disk_usage_percent"]
    network_metrics = [m for m in metrics if m.metric_name == "network_connections_established"]
    uptime_metrics = [m for m in metrics if m.metric_name == "system_uptime_seconds"]
    
    return {
        "cpu_usage": cpu_metrics[-1].value if cpu_metrics else 0.0,
        "memory_usage": memory_metrics[-1].value if memory_metrics else 0.0,
        "disk_usage": disk_metrics[-1].value if disk_metrics else 0.0,
        "network_connections": int(network_metrics[-1].value) if network_metrics else 0,
        "uptime_hours": (uptime_metrics[-1].value / 3600) if uptime_metrics else 0.0
    }


async def _get_services_status() -> List[Dict[str, Any]]:
    """获取服务状态"""
    services = []
    
    for service_name, config in MONITORED_SERVICES_DETAILED.items():
        # 这里应该从实际的服务健康检查获取状态
        # 为了演示，我们返回模拟数据
        services.append({
            "service_name": config["name"],
            "port": config["port"],
            "type": config["type"],
            "healthy": True,  # 应该从实际检查获取
            "response_time": 0.1,
            "last_check": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    
    return services


# ====================== API端点 ======================

@router.get("/api/metrics/realtime", response_model=APIResponse)
async def get_realtime_metrics():
    """获取实时指标数据"""
    try:
        metrics_manager = get_metrics_manager()
        latest_metrics = metrics_manager.get_latest_metrics(limit=100)
        
        # 按时间排序
        sorted_metrics = sorted(latest_metrics, key=lambda m: m.timestamp, reverse=True)
        
        return APIResponse(
            success=True,
            message="获取实时指标成功",
            data=[{
                "metric_name": m.metric_name,
                "value": m.value,
                "timestamp": m.timestamp,
                "tags": m.tags
            } for m in sorted_metrics[:50]]
        )
    except Exception as e:
        logger.error(f"获取实时指标失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/alerts/active", response_model=APIResponse)
async def get_active_alerts():
    """获取活跃告警"""
    try:
        alert_manager = get_alert_manager()
        active_alerts = alert_manager.get_active_alerts()
        
        return APIResponse(
            success=True,
            message="获取活跃告警成功",
            data=[{
                "alert_id": alert.alert_id,
                "title": alert.title,
                "description": alert.description,
                "level": alert.level.value if hasattr(alert.level, 'value') else str(alert.level),
                "service_name": alert.service_name,
                "triggered_at": alert.triggered_at,
                "current_value": alert.current_value,
                "threshold": alert.threshold
            } for alert in active_alerts]
        )
    except Exception as e:
        logger.error(f"获取活跃告警失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/performance/summary", response_model=APIResponse)
async def get_performance_summary():
    """获取性能汇总"""
    try:
        metrics_manager = get_metrics_manager()
        alert_manager = get_alert_manager()
        
        # 获取最近1小时的指标
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=1)
        metrics = metrics_manager.get_metrics_by_timerange(start_time, end_time)
        
        # 计算统计信息
        summary = _calculate_performance_summary(metrics)
        
        # 获取告警统计
        active_alerts = alert_manager.get_active_alerts()
        alert_stats = _calculate_alert_stats(active_alerts)
        
        return APIResponse(
            success=True,
            message="获取性能汇总成功",
            data={
                "performance": summary,
                "alerts": alert_stats,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        )
    except Exception as e:
        logger.error(f"获取性能汇总失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def _calculate_performance_summary(metrics: List) -> Dict[str, Any]:
    """计算性能汇总统计"""
    if not metrics:
        return {}
    
    # 按指标名称分组
    metrics_by_name = {}
    for metric in metrics:
        if metric.metric_name not in metrics_by_name:
            metrics_by_name[metric.metric_name] = []
        metrics_by_name[metric.metric_name].append(metric.value)
    
    summary = {}
    for metric_name, values in metrics_by_name.items():
        if values:
            summary[metric_name] = {
                "current": values[-1],
                "average": sum(values) / len(values),
                "min": min(values),
                "max": max(values),
                "count": len(values)
            }
    
    return summary


def _calculate_alert_stats(alerts: List) -> Dict[str, Any]:
    """计算告警统计"""
    if not alerts:
        return {"total": 0, "by_level": {}}
    
    by_level = {}
    for alert in alerts:
        level = alert.level.value if hasattr(alert.level, 'value') else str(alert.level)
        by_level[level] = by_level.get(level, 0) + 1
    
    return {
        "total": len(alerts),
        "by_level": by_level
    }
