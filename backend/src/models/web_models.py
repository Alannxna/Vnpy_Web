"""
Web应用数据模型 - 基于VnPy原生表的全新设计
===========================================

设计理念：
1. 保留VnPy原生四张表不动（dbbardata, dbbaroverview, dbtickdata, dbtickoverview）
2. 构建完整的Web应用数据层，通过symbol等字段与VnPy数据关联
3. 支持多用户、多策略、多账户管理
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, Text, ForeignKey, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from passlib.context import CryptContext
import uuid

from src.database.database import Base

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ================================
# Web用户管理层
# ================================

class WebUser(Base):
    """Web用户表 - 新的用户管理模型"""
    __tablename__ = "web_users"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), unique=True, index=True, nullable=False)
    
    # 基本信息
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=True)
    full_name = Column(String(100), nullable=True)
    
    # 认证信息
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # 权限角色
    role = Column(String(20), default="trader")  # admin, trader, viewer
    permissions = Column(Text, nullable=True)  # JSON格式权限
    
    # 风险控制
    max_positions = Column(Integer, default=10)  # 最大持仓数
    max_order_value = Column(Float, default=100000.0)  # 单笔最大订单金额
    daily_loss_limit = Column(Float, default=10000.0)  # 日亏损限额
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # 关联关系
    accounts = relationship("WebTradingAccount", back_populates="user")
    strategies = relationship("WebStrategy", back_populates="user")
    orders = relationship("WebOrder", back_populates="user")
    
    def __repr__(self):
        return f"<WebUser(id={self.id}, username='{self.username}', email='{self.email}')>"
    
    @staticmethod
    def generate_user_id() -> str:
        """生成唯一的用户ID"""
        return f"user_{int(datetime.now().timestamp() * 1000)}_{uuid.uuid4().hex[:8]}"
    
    @staticmethod
    def hash_password(password: str) -> str:
        """加密密码"""
        return pwd_context.hash(password)
    
    def verify_password(self, password: str) -> bool:
        """验证密码"""
        return pwd_context.verify(password, self.password_hash)
    
    def set_password(self, password: str):
        """设置密码"""
        self.password_hash = self.hash_password(password)
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "phone": self.phone,
            "full_name": self.full_name,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "role": self.role,
            "max_positions": self.max_positions,
            "max_order_value": self.max_order_value,
            "daily_loss_limit": self.daily_loss_limit,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None
        }


class WebUserSession(Base):
    """Web用户会话表"""
    __tablename__ = "web_user_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, index=True, nullable=False)
    user_id = Column(String(50), ForeignKey("web_users.user_id"), nullable=False)
    
    # 会话信息
    is_active = Column(Boolean, default=True)
    user_agent = Column(String(500), nullable=True)
    ip_address = Column(String(45), nullable=True)
    
    # 时间管理
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    
    @staticmethod
    def generate_session_id() -> str:
        """生成唯一的会话ID"""
        return f"session_{uuid.uuid4().hex[:16]}"
    
    def is_expired(self) -> bool:
        """检查会话是否过期"""
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at


# ================================
# 交易账户管理层
# ================================

class WebTradingAccount(Base):
    """Web交易账户表"""
    __tablename__ = "web_trading_accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(String(50), unique=True, index=True, nullable=False)
    user_id = Column(String(50), ForeignKey("web_users.user_id"), nullable=False)
    
    # 账户基本信息
    account_name = Column(String(100), nullable=False)
    account_type = Column(String(20), default="demo")  # demo, live, paper
    gateway = Column(String(50), nullable=True)  # CTP, XTP, IB等
    
    # 资金信息
    initial_capital = Column(Float, default=100000.0)
    available_cash = Column(Float, default=100000.0)
    frozen_cash = Column(Float, default=0.0)
    total_value = Column(Float, default=100000.0)
    position_value = Column(Float, default=0.0)
    
    # 状态管理
    is_active = Column(Boolean, default=True)
    is_connected = Column(Boolean, default=False)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # 关联关系
    user = relationship("WebUser", back_populates="accounts")
    positions = relationship("WebPosition", back_populates="account")
    orders = relationship("WebOrder", back_populates="account")
    
    @staticmethod
    def generate_account_id() -> str:
        """生成唯一的账户ID"""
        return f"account_{int(datetime.now().timestamp() * 1000)}_{uuid.uuid4().hex[:8]}"


class WebAccountBalance(Base):
    """账户资金变动记录表"""
    __tablename__ = "web_account_balances"
    
    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(String(50), ForeignKey("web_trading_accounts.account_id"), nullable=False)
    
    # 资金快照
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    available_cash = Column(Float, nullable=False)
    frozen_cash = Column(Float, nullable=False) 
    total_value = Column(Float, nullable=False)
    position_value = Column(Float, nullable=False)
    
    # 变动信息
    change_type = Column(String(20), nullable=False)  # deposit, withdraw, trade, fee
    change_amount = Column(Float, nullable=False)
    description = Column(String(200), nullable=True)


# ================================
# 策略管理层（与VnPy数据关联）
# ================================

class WebStrategy(Base):
    """Web策略管理表 - 与VnPy数据关联"""
    __tablename__ = "web_strategies"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(String(50), unique=True, index=True, nullable=False)
    user_id = Column(String(50), ForeignKey("web_users.user_id"), nullable=False)
    
    # 策略基本信息
    strategy_name = Column(String(100), nullable=False)
    class_name = Column(String(100), nullable=False)  # VnPy策略类名
    
    # VnPy关联信息 - 关联dbbardata表
    vt_symbol = Column(String(50), nullable=False)  # 关联dbbardata.symbol
    exchange = Column(String(20), nullable=False)   # 关联dbbardata.exchange
    
    # 策略配置
    parameters = Column(Text, nullable=True)  # JSON格式策略参数
    variables = Column(Text, nullable=True)   # JSON格式策略变量
    
    # 运行状态
    status = Column(String(20), default="stopped")  # stopped, running, error
    auto_start = Column(Boolean, default=False)
    
    # 性能统计
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    total_pnl = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    
    # 时间管理
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    stopped_at = Column(DateTime(timezone=True), nullable=True)
    
    # 关联关系
    user = relationship("WebUser", back_populates="strategies")
    logs = relationship("WebStrategyLog", back_populates="strategy")
    
    # 索引优化
    __table_args__ = (
        Index('idx_strategy_symbol', 'vt_symbol', 'exchange'),
        Index('idx_strategy_user_status', 'user_id', 'status'),
    )
    
    @staticmethod
    def generate_strategy_id() -> str:
        """生成唯一的策略ID"""
        return f"strategy_{int(datetime.now().timestamp() * 1000)}_{uuid.uuid4().hex[:8]}"


class WebStrategyLog(Base):
    """策略日志表"""
    __tablename__ = "web_strategy_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(String(50), ForeignKey("web_strategies.strategy_id"), nullable=False)
    
    # 日志信息
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    level = Column(String(10), nullable=False)  # INFO, WARNING, ERROR
    message = Column(Text, nullable=False)
    
    # 策略状态快照
    position = Column(Integer, default=0)
    pnl = Column(Float, default=0.0)
    
    # 关联关系
    strategy = relationship("WebStrategy", back_populates="logs")
    
    # 索引优化
    __table_args__ = (
        Index('idx_log_strategy_time', 'strategy_id', 'timestamp'),
    )


class WebStrategyParameter(Base):
    """策略参数表"""
    __tablename__ = "web_strategy_parameters"
    
    id = Column(Integer, primary_key=True, index=True)
    strategy_id = Column(Integer, ForeignKey("web_strategies.id"), nullable=False)
    
    # 参数信息
    parameter_name = Column(String(100), nullable=False)
    parameter_value = Column(Text, nullable=False)
    parameter_type = Column(String(20), default="string")  # string, int, float, bool
    description = Column(Text, nullable=True)
    
    # 时间管理
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # 索引优化
    __table_args__ = (
        Index('idx_param_strategy', 'strategy_id', 'parameter_name'),
    )


# ================================
# 交易数据层（与VnPy数据关联）
# ================================

class WebOrder(Base):
    """Web订单表 - 与VnPy数据关联"""
    __tablename__ = "web_orders"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(50), unique=True, index=True, nullable=False)
    user_id = Column(String(50), ForeignKey("web_users.user_id"), nullable=False)
    account_id = Column(String(50), ForeignKey("web_trading_accounts.account_id"), nullable=False)
    strategy_id = Column(String(50), ForeignKey("web_strategies.strategy_id"), nullable=True)
    
    # VnPy关联信息 - 关联dbbardata表
    vt_symbol = Column(String(50), nullable=False)  # 关联dbbardata.symbol
    exchange = Column(String(20), nullable=False)   # 关联dbbardata.exchange
    
    # 订单信息
    direction = Column(String(10), nullable=False)  # LONG, SHORT
    offset = Column(String(10), default="OPEN")     # OPEN, CLOSE
    order_type = Column(String(20), default="LIMIT") # LIMIT, MARKET, STOP
    volume = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    
    # 状态管理
    status = Column(String(20), default="SUBMITTING")  # SUBMITTING, NOTTRADED, PARTTRADED, ALLTRADED, CANCELLED, REJECTED
    traded_volume = Column(Integer, default=0)
    
    # 时间管理
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # 关联关系
    user = relationship("WebUser", back_populates="orders")
    account = relationship("WebTradingAccount", back_populates="orders")
    trades = relationship("WebTrade", back_populates="order")
    
    # 索引优化
    __table_args__ = (
        Index('idx_order_symbol', 'vt_symbol', 'exchange'),
        Index('idx_order_user_time', 'user_id', 'created_at'),
        Index('idx_order_status', 'status'),
    )
    
    @staticmethod
    def generate_order_id() -> str:
        """生成唯一的订单ID"""
        return f"order_{int(datetime.now().timestamp() * 1000)}_{uuid.uuid4().hex[:8]}"


class WebTrade(Base):
    """Web成交记录表 - 与VnPy数据关联"""
    __tablename__ = "web_trades"
    
    id = Column(Integer, primary_key=True, index=True)
    trade_id = Column(String(50), unique=True, index=True, nullable=False)
    order_id = Column(String(50), ForeignKey("web_orders.order_id"), nullable=False)
    
    # VnPy关联信息 - 关联dbbardata表
    vt_symbol = Column(String(50), nullable=False)  # 关联dbbardata.symbol
    exchange = Column(String(20), nullable=False)   # 关联dbbardata.exchange
    
    # 成交信息
    direction = Column(String(10), nullable=False)  # LONG, SHORT
    offset = Column(String(10), nullable=False)     # OPEN, CLOSE
    volume = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    
    # 费用信息
    commission = Column(Float, default=0.0)
    slippage = Column(Float, default=0.0)
    
    # 时间管理
    trade_time = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关联关系
    order = relationship("WebOrder", back_populates="trades")
    
    # 索引优化
    __table_args__ = (
        Index('idx_trade_symbol', 'vt_symbol', 'exchange'),
        Index('idx_trade_time', 'trade_time'),
    )
    
    @staticmethod
    def generate_trade_id() -> str:
        """生成唯一的成交ID"""
        return f"trade_{int(datetime.now().timestamp() * 1000)}_{uuid.uuid4().hex[:8]}"


class WebPosition(Base):
    """Web持仓表 - 与VnPy数据关联"""
    __tablename__ = "web_positions"
    
    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(String(50), ForeignKey("web_trading_accounts.account_id"), nullable=False)
    
    # VnPy关联信息 - 关联dbbardata表
    vt_symbol = Column(String(50), nullable=False)  # 关联dbbardata.symbol
    exchange = Column(String(20), nullable=False)   # 关联dbbardata.exchange
    
    # 持仓信息
    direction = Column(String(10), nullable=False)  # LONG, SHORT
    volume = Column(Integer, default=0)
    frozen_volume = Column(Integer, default=0)
    
    # 成本信息
    avg_price = Column(Float, default=0.0)
    last_price = Column(Float, default=0.0)
    
    # 盈亏信息
    unrealized_pnl = Column(Float, default=0.0)
    realized_pnl = Column(Float, default=0.0)
    
    # 时间管理
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # 关联关系
    account = relationship("WebTradingAccount", back_populates="positions")
    
    # 唯一约束
    __table_args__ = (
        Index('idx_position_unique', 'account_id', 'vt_symbol', 'exchange', 'direction', unique=True),
        Index('idx_position_symbol', 'vt_symbol', 'exchange'),
    )


# ================================
# 系统管理层
# ================================

class WebNotification(Base):
    """Web通知消息表"""
    __tablename__ = "web_notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), ForeignKey("web_users.user_id"), nullable=True)
    
    # 消息信息
    type = Column(String(20), nullable=False)  # system, trade, strategy, risk
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    level = Column(String(10), default="INFO")  # INFO, WARNING, ERROR
    
    # 状态管理
    is_read = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)
    
    # 时间管理
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    read_at = Column(DateTime(timezone=True), nullable=True)
    
    # 索引优化
    __table_args__ = (
        Index('idx_notification_user_time', 'user_id', 'created_at'),
        Index('idx_notification_unread', 'user_id', 'is_read'),
    )


class WebSystemLog(Base):
    """Web系统日志表"""
    __tablename__ = "web_system_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # 日志信息
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    level = Column(String(10), nullable=False)  # DEBUG, INFO, WARNING, ERROR
    service = Column(String(50), nullable=False)  # web, strategy, gateway
    module = Column(String(100), nullable=True)
    message = Column(Text, nullable=False)
    
    # 上下文信息
    user_id = Column(String(50), nullable=True)
    request_id = Column(String(100), nullable=True)
    ip_address = Column(String(45), nullable=True)
    
    # 索引优化
    __table_args__ = (
        Index('idx_log_time_level', 'timestamp', 'level'),
        Index('idx_log_service', 'service', 'timestamp'),
    )


# ================================
# VnPy数据关联查询类
# ================================

class VnPyDataQuery:
    """VnPy数据关联查询类 - 提供与原生表的查询接口"""
    
    @staticmethod
    def get_symbol_bar_data(db, symbol: str, exchange: str, start_date=None, end_date=None, limit=1000):
        """获取指定品种的K线数据（从dbbardata表）"""
        from sqlalchemy import text
        
        query = """
        SELECT * FROM dbbardata 
        WHERE symbol = :symbol AND exchange = :exchange
        """
        params = {"symbol": symbol, "exchange": exchange}
        
        if start_date:
            query += " AND datetime >= :start_date"
            params["start_date"] = start_date
            
        if end_date:
            query += " AND datetime <= :end_date"
            params["end_date"] = end_date
            
        query += " ORDER BY datetime DESC LIMIT :limit"
        params["limit"] = limit
        
        result = db.execute(text(query), params)
        return result.fetchall()
    
    @staticmethod
    def get_symbol_overview(db, symbol: str, exchange: str):
        """获取指定品种的数据概览（从dbbaroverview表）"""
        from sqlalchemy import text
        
        query = """
        SELECT * FROM dbbaroverview 
        WHERE symbol = :symbol AND exchange = :exchange
        """
        result = db.execute(text(query), {"symbol": symbol, "exchange": exchange})
        return result.fetchall()
    
    @staticmethod
    def get_available_symbols(db):
        """获取所有可用的交易品种"""
        from sqlalchemy import text
        
        query = """
        SELECT DISTINCT symbol, exchange, COUNT(*) as data_count
        FROM dbbardata 
        GROUP BY symbol, exchange 
        ORDER BY data_count DESC
        """
        result = db.execute(text(query))
        return result.fetchall()


# 为了向后兼容，保留User类的别名
User = WebUser
UserSession = WebUserSession
TradingAccount = WebTradingAccount
