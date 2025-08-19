"""
综合监控服务
===========

整合了所有监控功能：
- 指标收集 (原monitor_metrics_collector.py)
- 告警管理 (原monitor_alert_manager.py) 
- 数据管理 (原monitor_data_manager.py)
- 通知服务 (原monitor_notify_service.py)
"""

import asyncio
import psutil
import time
import aiohttp
import json
import smtplib
import sqlite3
try:
    import aiosqlite
except ImportError:
    aiosqlite = None
import csv
import gzip
import os
from typing import Dict, List, Any, Optional, Union, Set, Callable, NamedTuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict, field
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from enum import Enum
from pathlib import Path
import platform
import threading
import queue
import gc
import socket
import uuid
import logging.handlers

from config.app_config import get_app_config
from src.core.logging import get_logger
from config.monitor_config import (
    MetricConfig, MetricType, MonitorLevel, AlertRuleConfig, NotificationChannelConfig,
    SYSTEM_METRICS_CONFIG, APPLICATION_METRICS_CONFIG, ALERT_RULES_CONFIG, 
    NOTIFICATION_CHANNELS_CONFIG, DATA_RETENTION_CONFIG, MONITORED_SERVICES_DETAILED,
    get_all_metrics, get_alert_rules, get_notification_channel_config
)

settings = get_app_config()
logger = get_logger("monitor_service")


# ====================== 数据结构 ======================

@dataclass
class MetricDataPoint:
    """单个指标数据点"""
    metric_name: str
    value: float
    timestamp: str
    tags: Dict[str, str] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = {}
        if self.metadata is None:
            self.metadata = {}


@dataclass
class Alert:
    """告警实例"""
    alert_id: str
    rule_id: str
    title: str
    description: str
    level: MonitorLevel
    metric_name: str
    current_value: float
    threshold: float
    service_name: str
    triggered_at: str
    status: str = "active"  # active, resolved, suppressed
    resolved_at: Optional[str] = None
    suppressed_until: Optional[str] = None
    notification_count: int = 0
    last_notification: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SystemMetricsSnapshot:
    """系统指标快照"""
    timestamp: str
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_io: Dict[str, int]
    process_count: int
    load_average: Optional[List[float]] = None
    temperature: Optional[float] = None


class ServiceStatus(Enum):
    """服务状态"""
    RUNNING = "running"
    STOPPED = "stopped"
    ERROR = "error"
    UNKNOWN = "unknown"


# ====================== 指标收集管理器 ======================

class MetricsCollector:
    """指标收集器"""
    
    def __init__(self):
        self.is_running = False
        self.collection_tasks = []
        self.metrics_buffer = queue.Queue(maxsize=10000)
        self.registered_services = {}
        self.custom_collectors = {}
        
    async def start_collection(self):
        """启动指标收集"""
        if self.is_running:
            return
            
        self.is_running = True
        logger.info("启动监控指标收集器")
        
        # 启动系统指标收集
        self.collection_tasks.append(
            asyncio.create_task(self._collect_system_metrics())
        )
        
        # 启动应用指标收集
        self.collection_tasks.append(
            asyncio.create_task(self._collect_application_metrics())
        )
        
        # 启动自定义指标收集
        for name, collector in self.custom_collectors.items():
            self.collection_tasks.append(
                asyncio.create_task(self._run_custom_collector(name, collector))
            )
    
    async def stop_collection(self):
        """停止指标收集"""
        if not self.is_running:
            return
            
        self.is_running = False
        logger.info("停止监控指标收集器")
        
        # 取消所有收集任务
        for task in self.collection_tasks:
            task.cancel()
        
        # 等待任务完成
        await asyncio.gather(*self.collection_tasks, return_exceptions=True)
        self.collection_tasks.clear()
    
    async def _collect_system_metrics(self):
        """收集系统指标"""
        while self.is_running:
            try:
                timestamp = datetime.now().isoformat()
                
                # CPU指标
                cpu_percent = psutil.cpu_percent(interval=1)
                self._add_metric("system.cpu.usage_percent", cpu_percent, timestamp)
                
                # 内存指标
                memory = psutil.virtual_memory()
                self._add_metric("system.memory.usage_percent", memory.percent, timestamp)
                self._add_metric("system.memory.available_mb", memory.available / 1024 / 1024, timestamp)
                
                # 磁盘指标
                disk = psutil.disk_usage('/')
                disk_percent = (disk.used / disk.total) * 100
                self._add_metric("system.disk.usage_percent", disk_percent, timestamp)
                
                # 网络指标
                network = psutil.net_io_counters()
                self._add_metric("system.network.bytes_sent", network.bytes_sent, timestamp)
                self._add_metric("system.network.bytes_recv", network.bytes_recv, timestamp)
                
                # 进程数
                process_count = len(psutil.pids())
                self._add_metric("system.process.count", process_count, timestamp)
                
                await asyncio.sleep(60)  # 每分钟收集一次
                
            except Exception as e:
                logger.error(f"系统指标收集失败: {e}")
                await asyncio.sleep(10)
    
    async def _collect_application_metrics(self):
        """收集应用指标"""
        while self.is_running:
            try:
                timestamp = datetime.now().isoformat()
                current_process = psutil.Process()
                
                # 应用内存使用
                memory_info = current_process.memory_info()
                self._add_metric("app.memory.rss_mb", memory_info.rss / 1024 / 1024, timestamp)
                self._add_metric("app.memory.vms_mb", memory_info.vms / 1024 / 1024, timestamp)
                
                # 应用CPU使用
                cpu_percent = current_process.cpu_percent()
                self._add_metric("app.cpu.usage_percent", cpu_percent, timestamp)
                
                # 线程数
                thread_count = current_process.num_threads()
                self._add_metric("app.threads.count", thread_count, timestamp)
                
                # 文件描述符数量（Linux/Mac）
                try:
                    fd_count = current_process.num_fds()
                    self._add_metric("app.fds.count", fd_count, timestamp)
                except AttributeError:
                    pass  # Windows不支持
                
                await asyncio.sleep(30)  # 每30秒收集一次
                
            except Exception as e:
                logger.error(f"应用指标收集失败: {e}")
                await asyncio.sleep(10)
    
    def _add_metric(self, metric_name: str, value: float, timestamp: str, tags: Dict[str, str] = None):
        """添加指标到缓冲区"""
        try:
            metric = MetricDataPoint(
                metric_name=metric_name,
                value=value,
                timestamp=timestamp,
                tags=tags or {}
            )
            self.metrics_buffer.put_nowait(metric)
        except queue.Full:
            logger.warning("指标缓冲区已满，丢弃指标")
    
    def get_metrics(self, limit: int = 100) -> List[MetricDataPoint]:
        """获取指标数据"""
        metrics = []
        for _ in range(min(limit, self.metrics_buffer.qsize())):
            try:
                metrics.append(self.metrics_buffer.get_nowait())
            except queue.Empty:
                break
        return metrics
    
    def register_service(self, service_name: str, health_check_url: str):
        """注册服务监控"""
        self.registered_services[service_name] = health_check_url
        logger.info(f"注册服务监控: {service_name}")


# ====================== 告警管理器 ======================

class AlertManager:
    """告警管理器"""
    
    def __init__(self):
        self.is_running = False
        self.active_alerts = {}  # alert_id -> Alert
        self.alert_rules = {}
        self.evaluation_task = None
        self.notification_task = None
        
    async def start_management(self):
        """启动告警管理"""
        if self.is_running:
            return
            
        self.is_running = True
        self.alert_rules = get_alert_rules()
        logger.info("启动告警管理器")
        
        # 启动告警评估任务
        self.evaluation_task = asyncio.create_task(self._evaluate_alerts())
        
        # 启动通知发送任务
        self.notification_task = asyncio.create_task(self._send_notifications())
    
    async def stop_management(self):
        """停止告警管理"""
        if not self.is_running:
            return
            
        self.is_running = False
        logger.info("停止告警管理器")
        
        if self.evaluation_task:
            self.evaluation_task.cancel()
        if self.notification_task:
            self.notification_task.cancel()
    
    async def _evaluate_alerts(self):
        """评估告警规则"""
        while self.is_running:
            try:
                # 获取最新指标数据
                metrics = metrics_collector.get_metrics(1000)
                
                # 按指标名称分组
                metrics_by_name = {}
                for metric in metrics:
                    if metric.metric_name not in metrics_by_name:
                        metrics_by_name[metric.metric_name] = []
                    metrics_by_name[metric.metric_name].append(metric)
                
                # 评估每个告警规则
                for rule_id, rule in self.alert_rules.items():
                    await self._evaluate_rule(rule, metrics_by_name)
                
                await asyncio.sleep(30)  # 每30秒评估一次
                
            except Exception as e:
                logger.error(f"告警评估失败: {e}")
                await asyncio.sleep(10)
    
    async def _evaluate_rule(self, rule: AlertRuleConfig, metrics_by_name: Dict[str, List[MetricDataPoint]]):
        """评估单个告警规则"""
        try:
            metric_data = metrics_by_name.get(rule.metric_name, [])
            if not metric_data:
                return
            
            # 获取最新值
            latest_metric = max(metric_data, key=lambda m: m.timestamp)
            current_value = latest_metric.value
            
            # 检查告警条件
            should_alert = False
            if rule.operator == "gt" and current_value > rule.threshold:
                should_alert = True
            elif rule.operator == "lt" and current_value < rule.threshold:
                should_alert = True
            elif rule.operator == "eq" and abs(current_value - rule.threshold) < 0.001:
                should_alert = True
            
            # 处理告警状态
            existing_alert = None
            for alert in self.active_alerts.values():
                if alert.rule_id == rule.rule_id and alert.status == "active":
                    existing_alert = alert
                    break
            
            if should_alert and not existing_alert:
                # 创建新告警
                alert = Alert(
                    alert_id=str(uuid.uuid4()),
                    rule_id=rule.rule_id,
                    title=rule.title,
                    description=rule.description.format(
                        current_value=current_value,
                        threshold=rule.threshold
                    ),
                    level=rule.level,
                    metric_name=rule.metric_name,
                    current_value=current_value,
                    threshold=rule.threshold,
                    service_name=getattr(rule, 'service_name', 'system'),
                    triggered_at=datetime.now().isoformat()
                )
                self.active_alerts[alert.alert_id] = alert
                logger.warning(f"触发告警: {alert.title}")
                
            elif not should_alert and existing_alert:
                # 解决告警
                existing_alert.status = "resolved"
                existing_alert.resolved_at = datetime.now().isoformat()
                logger.info(f"告警已解决: {existing_alert.title}")
                
        except Exception as e:
            logger.error(f"评估告警规则失败 {rule.rule_id}: {e}")
    
    async def _send_notifications(self):
        """发送通知"""
        while self.is_running:
            try:
                for alert in self.active_alerts.values():
                    if alert.status == "active" and self._should_send_notification(alert):
                        await self._send_alert_notification(alert)
                
                await asyncio.sleep(60)  # 每分钟检查一次
                
            except Exception as e:
                logger.error(f"发送通知失败: {e}")
                await asyncio.sleep(10)
    
    def _should_send_notification(self, alert: Alert) -> bool:
        """判断是否应该发送通知"""
        # 简单的通知频率控制
        if alert.notification_count == 0:
            return True
        
        if alert.last_notification:
            last_time = datetime.fromisoformat(alert.last_notification)
            now = datetime.now()
            # 每小时最多发送一次重复告警
            if (now - last_time).total_seconds() > 3600:
                return True
        
        return False
    
    async def _send_alert_notification(self, alert: Alert):
        """发送告警通知"""
        try:
            # 更新通知记录
            alert.notification_count += 1
            alert.last_notification = datetime.now().isoformat()
            
            # 这里可以扩展支持多种通知渠道
            logger.warning(f"发送告警通知: {alert.title} - {alert.description}")
            
        except Exception as e:
            logger.error(f"发送告警通知失败: {e}")


# ====================== 数据管理器 ======================

class DataManager:
    """数据管理器"""
    
    def __init__(self):
        self.is_running = False
        self.storage_task = None
        self.cleanup_task = None
        config = get_app_config()
        self.db_path = config.get_data_path() / "monitor_data.db"
        
    async def start_management(self):
        """启动数据管理"""
        if self.is_running:
            return
            
        self.is_running = True
        logger.info("启动数据管理器")
        
        # 初始化数据库
        await self._init_database()
        
        # 启动数据存储任务
        self.storage_task = asyncio.create_task(self._store_metrics())
        
        # 启动数据清理任务
        self.cleanup_task = asyncio.create_task(self._cleanup_old_data())
    
    async def stop_management(self):
        """停止数据管理"""
        if not self.is_running:
            return
            
        self.is_running = False
        logger.info("停止数据管理器")
        
        if self.storage_task:
            self.storage_task.cancel()
        if self.cleanup_task:
            self.cleanup_task.cancel()
    
    async def _init_database(self):
        """初始化数据库"""
        if aiosqlite is None:
            logger.warning("aiosqlite not available, skipping database initialization")
            return
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    timestamp TEXT NOT NULL,
                    tags TEXT,
                    metadata TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_id TEXT UNIQUE NOT NULL,
                    rule_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    level TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    current_value REAL NOT NULL,
                    threshold REAL NOT NULL,
                    service_name TEXT NOT NULL,
                    triggered_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    resolved_at TEXT,
                    notification_count INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            await db.commit()
    
    async def _store_metrics(self):
        """存储指标数据"""
        while self.is_running:
            try:
                metrics = metrics_collector.get_metrics(100)
                if metrics:
                    await self._batch_insert_metrics(metrics)
                
                await asyncio.sleep(30)  # 每30秒存储一次
                
            except Exception as e:
                logger.error(f"存储指标数据失败: {e}")
                await asyncio.sleep(10)
    
    async def _batch_insert_metrics(self, metrics: List[MetricDataPoint]):
        """批量插入指标数据"""
        if aiosqlite is None:
            logger.warning("aiosqlite not available, skipping metrics storage")
            return
        async with aiosqlite.connect(self.db_path) as db:
            await db.executemany(
                """INSERT INTO metrics (metric_name, value, timestamp, tags, metadata) 
                   VALUES (?, ?, ?, ?, ?)""",
                [
                    (
                        metric.metric_name,
                        metric.value,
                        metric.timestamp,
                        json.dumps(metric.tags) if metric.tags else None,
                        json.dumps(metric.metadata) if metric.metadata else None
                    )
                    for metric in metrics
                ]
            )
            await db.commit()
    
    async def _cleanup_old_data(self):
        """清理旧数据"""
        while self.is_running:
            try:
                # 删除30天前的指标数据
                cutoff_date = (datetime.now() - timedelta(days=30)).isoformat()
                
                if aiosqlite is None:
                    logger.warning("aiosqlite not available, skipping data cleanup")
                    return
                async with aiosqlite.connect(self.db_path) as db:
                    await db.execute(
                        "DELETE FROM metrics WHERE timestamp < ?",
                        (cutoff_date,)
                    )
                    
                    # 删除已解决的告警记录（保留7天）
                    alert_cutoff = (datetime.now() - timedelta(days=7)).isoformat()
                    await db.execute(
                        "DELETE FROM alerts WHERE status = 'resolved' AND resolved_at < ?",
                        (alert_cutoff,)
                    )
                    
                    await db.commit()
                
                await asyncio.sleep(24 * 3600)  # 每天清理一次
                
            except Exception as e:
                logger.error(f"清理旧数据失败: {e}")
                await asyncio.sleep(3600)  # 出错后1小时重试


# ====================== 综合监控服务 ======================

class MonitorService:
    """综合监控服务"""
    
    def __init__(self):
        self.metrics_collector = MetricsCollector()
        self.alert_manager = AlertManager()
        self.data_manager = DataManager()
        self.is_running = False
        
    async def start(self):
        """启动监控服务"""
        if self.is_running:
            return True
            
        self.is_running = True
        logger.info("启动综合监控服务")
        
        try:
            # 启动各个组件
            await self.metrics_collector.start_collection()
            await self.alert_manager.start_management()
            await self.data_manager.start_management()
            
            logger.info("监控服务启动成功")
            return True
            
        except Exception as e:
            logger.error(f"启动监控服务失败: {e}")
            await self.stop()
            return False
    
    async def stop(self):
        """停止监控服务"""
        if not self.is_running:
            return
            
        self.is_running = False
        logger.info("停止综合监控服务")
        
        try:
            # 停止各个组件
            await self.metrics_collector.stop_collection()
            await self.alert_manager.stop_management()
            await self.data_manager.stop_management()
            
            logger.info("监控服务停止成功")
            
        except Exception as e:
            logger.error(f"停止监控服务失败: {e}")
    
    def get_service_status(self) -> Dict[str, Any]:
        """获取服务状态"""
        return {
            "is_running": self.is_running,
            "metrics_collector": {
                "is_running": self.metrics_collector.is_running,
                "buffer_size": self.metrics_collector.metrics_buffer.qsize(),
                "registered_services": len(self.metrics_collector.registered_services)
            },
            "alert_manager": {
                "is_running": self.alert_manager.is_running,
                "active_alerts": len(self.alert_manager.active_alerts),
                "alert_rules": len(self.alert_manager.alert_rules)
            },
            "data_manager": {
                "is_running": self.data_manager.is_running,
                "db_path": str(self.data_manager.db_path)
            }
        }
    
    def get_recent_metrics(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取最近的指标数据"""
        metrics = self.metrics_collector.get_metrics(limit)
        return [asdict(metric) for metric in metrics]
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """获取活跃告警"""
        active_alerts = [
            alert for alert in self.alert_manager.active_alerts.values()
            if alert.status == "active"
        ]
        return [asdict(alert) for alert in active_alerts]


# ====================== 全局实例 ======================

# 全局监控服务实例
monitor_service = MonitorService()
metrics_collector = monitor_service.metrics_collector
alert_manager = monitor_service.alert_manager
data_manager = monitor_service.data_manager


# ====================== 公共接口函数 ======================

async def start_monitor_service():
    """启动监控服务"""
    await monitor_service.start()


async def stop_monitor_service():
    """停止监控服务"""
    await monitor_service.stop()


def get_monitor_service() -> MonitorService:
    """获取监控服务实例"""
    return monitor_service


def register_service_monitoring(service_name: str, health_check_url: str):
    """注册服务监控"""
    metrics_collector.register_service(service_name, health_check_url)


def add_custom_metric(metric_name: str, value: float, tags: Dict[str, str] = None):
    """添加自定义指标"""
    timestamp = datetime.now().isoformat()
    metrics_collector._add_metric(metric_name, value, timestamp, tags)


# ====================== 兼容性接口 ======================

# 为了保持与原有代码的兼容性，提供这些函数
def get_metrics_manager():
    """获取指标管理器（兼容性接口）"""
    return metrics_collector


def get_alert_manager():
    """获取告警管理器（兼容性接口）"""
    return alert_manager


def get_data_manager():
    """获取数据管理器（兼容性接口）"""
    return data_manager


async def start_metrics_collection():
    """启动指标收集（兼容性接口）"""
    await metrics_collector.start_collection()


async def stop_metrics_collection():
    """停止指标收集（兼容性接口）"""
    await metrics_collector.stop_collection()


async def start_alert_management():
    """启动告警管理（兼容性接口）"""
    await alert_manager.start_management()


async def stop_alert_management():
    """停止告警管理（兼容性接口）"""
    await alert_manager.stop_management()


async def start_data_management():
    """启动数据管理（兼容性接口）"""
    await data_manager.start_management()


async def stop_data_management():
    """停止数据管理（兼容性接口）"""
    await data_manager.stop_management()
