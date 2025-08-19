"""
用户交易服务 (User-Trading Service)
==================================

负责功能：
🔐 用户认证与授权
💰 账户管理
🔄 订单交易管理
⚖️ 风险控制
📋 交易记录
"""

import asyncio
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import time
from datetime import datetime
import uuid

from config.app_config import get_app_config
from src.core.logging import get_logger
from .user_database_service import user_db_service

settings = get_app_config()
logger = get_logger("user_trading_service")


class ServiceStatus(Enum):
    """服务状态"""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running" 
    STOPPING = "stopping"
    ERROR = "error"


class TradingPermission(Enum):
    """交易权限"""
    READ_ONLY = "read_only"
    BASIC_TRADING = "basic_trading"
    ADVANCED_TRADING = "advanced_trading"
    ADMIN = "admin"


@dataclass
class UserInfo:
    """用户信息"""
    user_id: str
    username: str
    email: str
    permission: str
    created_at: str
    last_login: str
    is_active: bool = True
    risk_limit: float = 100000.0  # 风险限额


@dataclass
class TradingAccount:
    """交易账户"""
    account_id: str
    user_id: str
    account_type: str  # "demo", "real"
    balance: float
    available: float
    frozen: float
    margin: float
    pnl: float
    gateway_name: str
    is_active: bool = True


@dataclass
class RiskConfig:
    """风险配置"""
    user_id: str
    max_position_value: float  # 最大持仓价值
    max_daily_loss: float      # 日最大亏损
    max_single_order: float    # 单笔订单最大金额
    allowed_symbols: List[str] # 允许交易合约
    is_enabled: bool = True


class UserTradingService:
    """用户交易服务核心类"""
    
    def __init__(self):
        """初始化用户交易服务"""
        self.status = ServiceStatus.STOPPED
        self.service_id = f"user-trading-{uuid.uuid4().hex[:8]}"
        
        # 数据缓存
        self.users_cache: Dict[str, UserInfo] = {}
        self.accounts_cache: Dict[str, TradingAccount] = {}
        self.risk_configs_cache: Dict[str, RiskConfig] = {}
        self.active_sessions: Dict[str, Dict] = {}  # 活跃会话
        
        # 统计信息
        self.stats = {
            "total_users": 0,
            "active_users": 0,
            "total_accounts": 0,
            "active_accounts": 0,
            "total_login_attempts": 0,
            "successful_logins": 0,
            "risk_violations": 0,
            "service_uptime": 0,
            "start_time": None
        }
        
        logger.info(f"用户交易服务初始化完成 - ID: {self.service_id}")
    
    async def start(self) -> bool:
        """启动用户交易服务"""
        try:
            if self.status == ServiceStatus.RUNNING:
                logger.warning("用户交易服务已在运行")
                return True
                
            self.status = ServiceStatus.STARTING
            logger.info("正在启动用户交易服务...")
            
            # 初始化服务组件
            await self._initialize_components()
            
            # 加载配置和数据
            await self._load_service_data()
            
            # 启动后台任务
            await self._start_background_tasks()
            
            self.status = ServiceStatus.RUNNING
            self.stats["start_time"] = datetime.now()
            logger.info("✅ 用户交易服务启动成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ 用户交易服务启动失败: {e}")
            self.status = ServiceStatus.ERROR
            return False
    
    async def stop(self) -> bool:
        """停止用户交易服务"""
        try:
            if self.status == ServiceStatus.STOPPED:
                logger.info("用户交易服务已停止")
                return True
                
            self.status = ServiceStatus.STOPPING
            logger.info("正在停止用户交易服务...")
            
            # 清理活跃会话
            self.active_sessions.clear()
            
            # 保存数据
            await self._save_service_data()
            
            self.status = ServiceStatus.STOPPED
            logger.info("✅ 用户交易服务停止成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ 用户交易服务停止失败: {e}")
            self.status = ServiceStatus.ERROR
            return False
    
    async def _initialize_components(self):
        """初始化服务组件"""
        # 创建默认管理员用户
        admin_user = UserInfo(
            user_id="admin_001",
            username="admin",
            email="admin@vnpy.com",
            permission=TradingPermission.ADMIN.value,
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            last_login="",
            is_active=True,
            risk_limit=1000000.0
        )
        self.users_cache["admin_001"] = admin_user
        
        # 创建默认交易账户
        admin_account = TradingAccount(
            account_id="account_001",
            user_id="admin_001",
            account_type="demo",
            balance=100000.0,
            available=100000.0,
            frozen=0.0,
            margin=0.0,
            pnl=0.0,
            gateway_name="SIMULATION",
            is_active=True
        )
        self.accounts_cache["account_001"] = admin_account
        
        # 创建默认风险配置
        admin_risk = RiskConfig(
            user_id="admin_001",
            max_position_value=50000.0,
            max_daily_loss=10000.0,
            max_single_order=5000.0,
            allowed_symbols=["rb2501.SHFE", "i2501.DCE", "IF2501.CFFEX"],
            is_enabled=True
        )
        self.risk_configs_cache["admin_001"] = admin_risk
        
        logger.debug("服务组件初始化完成")
    
    async def _load_service_data(self):
        """加载服务数据"""
        # TODO: 从数据库加载用户、账户、风险配置等数据
        self.stats["total_users"] = len(self.users_cache)
        self.stats["active_users"] = len([u for u in self.users_cache.values() if u.is_active])
        self.stats["total_accounts"] = len(self.accounts_cache)
        self.stats["active_accounts"] = len([a for a in self.accounts_cache.values() if a.is_active])
        
        logger.debug(f"服务数据加载完成 - 用户: {self.stats['total_users']}, 账户: {self.stats['total_accounts']}")
    
    async def _save_service_data(self):
        """保存服务数据"""
        # TODO: 保存数据到数据库
        logger.debug("服务数据保存完成")
    
    async def _start_background_tasks(self):
        """启动后台任务"""
        # TODO: 启动会话清理、风险监控等后台任务
        logger.debug("后台任务启动完成")
    
    # === 用户认证相关API ===
    
    def check_user_exists(self, username: str, email: str) -> bool:
        """检查用户名或邮箱是否已存在"""
        try:
            # 先检查数据库
            exists_in_db = user_db_service.check_user_exists(username, email)
            if exists_in_db:
                return True
            
            # 再检查内存缓存
            for user_info in self.users_cache.values():
                if user_info.username == username or user_info.email == email:
                    return True
            return False
        except Exception as e:
            logger.error(f"检查用户存在异常: {e}")
            return True  # 出错时保守处理
    
    def create_user(self, user_data: Dict) -> Optional[Dict]:
        """创建新用户"""
        try:
            # 使用数据库服务创建用户
            db_user_data = user_db_service.create_user(user_data)
            
            if db_user_data:
                # 将数据库用户转换为内存缓存格式
                # web_users 没有 risk_limit 字段，这里用 max_order_value 近似映射
                max_order_value = db_user_data.get("max_order_value", 100000.0)
                memory_user = UserInfo(
                    user_id=db_user_data["user_id"],
                    username=db_user_data["username"],
                    email=db_user_data["email"],
                    permission=db_user_data["role"],
                    created_at=db_user_data["created_at"].strftime("%Y-%m-%d %H:%M:%S") if db_user_data["created_at"] else "",
                    last_login=db_user_data["last_login"].strftime("%Y-%m-%d %H:%M:%S") if db_user_data["last_login"] else "",
                    is_active=db_user_data["is_active"],
                    risk_limit=max_order_value
                )
                
                # 添加到内存缓存
                self.users_cache[db_user_data["user_id"]] = memory_user
                
                # 获取默认交易账户并添加到缓存
                db_accounts = user_db_service.get_user_accounts(db_user_data["user_id"])
                for db_account in db_accounts:
                    # 兼容 web_trading_accounts 字段
                    balance = getattr(db_account, "total_value", getattr(db_account, "balance", 0.0))
                    available = getattr(db_account, "available_cash", getattr(db_account, "available", 0.0))
                    frozen = getattr(db_account, "frozen_cash", getattr(db_account, "frozen", 0.0))
                    margin = getattr(db_account, "margin", 0.0)
                    pnl = getattr(db_account, "pnl", 0.0)
                    gateway_name = getattr(db_account, "gateway", getattr(db_account, "gateway_name", ""))

                    memory_account = TradingAccount(
                        account_id=db_account.account_id,
                        user_id=db_account.user_id,
                        account_type=db_account.account_type,
                        balance=balance,
                        available=available,
                        frozen=frozen,
                        margin=margin,
                        pnl=pnl,
                        gateway_name=gateway_name,
                        is_active=getattr(db_account, "is_active", True)
                    )
                    self.accounts_cache[db_account.account_id] = memory_account
                
                # 获取风险配置并添加到缓存（暂时注释，因为web_models中没有对应的表）
                # db_risk_config = user_db_service.get_user_risk_config(db_user_data["user_id"])
                # if db_risk_config:
                #     import json
                #     allowed_symbols = json.loads(db_risk_config.allowed_symbols) if db_risk_config.allowed_symbols else []
                #     memory_risk = RiskConfig(
                #         user_id=db_risk_config.user_id,
                #         max_position_value=db_risk_config.max_position_value,
                #         max_daily_loss=db_risk_config.max_daily_loss,
                #         max_single_order=db_risk_config.max_single_order,
                #         allowed_symbols=allowed_symbols,
                #         is_enabled=db_risk_config.is_enabled
                #     )
                #     self.risk_configs_cache[db_user_data["user_id"]] = memory_risk
                
                # 更新统计
                self.stats["total_users"] = len(self.users_cache)
                self.stats["total_accounts"] = len(self.accounts_cache)
                
                logger.info(f"新用户创建成功: {user_data['username']} (ID: {db_user_data['user_id']})")
                
                return {
                    "user_id": db_user_data["user_id"],
                    "username": db_user_data["username"],
                    "email": db_user_data["email"],
                    "created_at": db_user_data["created_at"].strftime("%Y-%m-%d %H:%M:%S") if db_user_data["created_at"] else ""
                }
            
            return None
            
        except Exception as e:
            logger.error(f"创建用户异常: {e}")
            return None
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """用户认证"""
        try:
            self.stats["total_login_attempts"] += 1
            
            # 使用数据库服务进行认证
            db_user = user_db_service.authenticate_user(username, password)
            
            if db_user:
                # 创建会话
                session_id = f"session_{uuid.uuid4().hex[:16]}"
                session_data = {
                    "session_id": session_id,
                    "user_id": db_user.user_id,
                    "username": db_user.username,
                    "permission": db_user.role,
                    "login_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "last_activity": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                
                # 保存到内存缓存
                self.active_sessions[session_id] = session_data
                
                # 同步用户信息到内存缓存
                if db_user.user_id not in self.users_cache:
                    max_order_value = getattr(db_user, "max_order_value", 100000.0)
                    memory_user = UserInfo(
                        user_id=db_user.user_id,
                        username=db_user.username,
                        email=db_user.email,
                        permission=db_user.role,
                        created_at=db_user.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                        last_login=db_user.last_login.strftime("%Y-%m-%d %H:%M:%S") if db_user.last_login else "",
                        is_active=db_user.is_active,
                        risk_limit=max_order_value
                    )
                    self.users_cache[db_user.user_id] = memory_user
                else:
                    # 更新最后登录时间
                    self.users_cache[db_user.user_id].last_login = session_data["login_time"]
                
                self.stats["successful_logins"] += 1
                self.stats["active_users"] = len(self.active_sessions)
                
                logger.info(f"🔐 用户认证成功: {username} (ID: {db_user.user_id})")
                return session_data
            else:
                logger.warning(f"🔐 用户认证失败: {username}")
                return None
                
        except Exception as e:
            logger.error(f"❌ 用户认证异常: {e}")
            return None
    
    def get_user_info(self, user_id: str) -> Optional[UserInfo]:
        """获取用户信息"""
        return self.users_cache.get(user_id)
    
    def get_user_accounts(self, user_id: str) -> List[TradingAccount]:
        """获取用户账户列表"""
        return [acc for acc in self.accounts_cache.values() if acc.user_id == user_id]
    
    def get_risk_config(self, user_id: str) -> Optional[RiskConfig]:
        """获取风险配置"""
        return self.risk_configs_cache.get(user_id)
    
    # === 风险控制相关API ===
    
    async def check_trading_permission(self, user_id: str, symbol: str, volume: int, price: float) -> Dict[str, Any]:
        """检查交易权限"""
        try:
            risk_config = self.risk_configs_cache.get(user_id)
            if not risk_config or not risk_config.is_enabled:
                return {"allowed": False, "reason": "风险控制未配置或已禁用"}
            
            # 检查允许的合约
            if symbol not in risk_config.allowed_symbols:
                self.stats["risk_violations"] += 1
                return {"allowed": False, "reason": f"合约 {symbol} 不在允许交易列表中"}
            
            # 检查单笔订单限额
            order_value = volume * price
            if order_value > risk_config.max_single_order:
                self.stats["risk_violations"] += 1
                return {"allowed": False, "reason": f"订单金额 {order_value} 超过单笔限额 {risk_config.max_single_order}"}
            
            # TODO: 检查最大持仓价值、日最大亏损等
            
            return {"allowed": True, "reason": "风险检查通过"}
            
        except Exception as e:
            logger.error(f"❌ 风险检查异常: {e}")
            return {"allowed": False, "reason": f"风险检查异常: {e}"}
    
    # === 状态和统计API ===
    
    def get_service_status(self) -> str:
        """获取服务状态"""
        return self.status.value
    
    def get_service_info(self) -> Dict[str, Any]:
        """获取服务信息"""
        uptime = 0
        if self.stats["start_time"]:
            uptime = (datetime.now() - self.stats["start_time"]).total_seconds()
        
        return {
            "service_id": self.service_id,
            "service_name": "用户交易服务",
            "status": self.status.value,
            "uptime_seconds": int(uptime),
            "version": settings.app_version,
            **self.stats
        }
    
    def get_active_sessions(self) -> List[Dict]:
        """获取活跃会话"""
        return list(self.active_sessions.values())
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        is_healthy = (
            self.status == ServiceStatus.RUNNING and
            len(self.users_cache) > 0 and
            len(self.accounts_cache) > 0
        )
        
        return {
            "healthy": is_healthy,
            "status": self.status.value,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "checks": {
                "service_running": self.status == ServiceStatus.RUNNING,
                "users_loaded": len(self.users_cache) > 0,
                "accounts_loaded": len(self.accounts_cache) > 0,
                "risk_configs_loaded": len(self.risk_configs_cache) > 0
            }
        }


# === 全局服务实例 ===
user_trading_service = UserTradingService()


# === 便捷函数 ===
async def start_user_trading_service() -> bool:
    """启动用户交易服务"""
    return await user_trading_service.start()


async def stop_user_trading_service() -> bool:
    """停止用户交易服务"""
    return await user_trading_service.stop()


def get_user_trading_service() -> UserTradingService:
    """获取用户交易服务实例"""
    return user_trading_service
