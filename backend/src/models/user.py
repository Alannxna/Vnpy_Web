"""
用户数据模型
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from passlib.context import CryptContext
import uuid

from src.database.database import Base

# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class User(Base):
    """用户表模型"""
    __tablename__ = "users"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    
    # 用户基本信息
    user_id = Column(String(50), unique=True, index=True, nullable=False)  # 业务ID
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=True)
    
    # 密码相关
    hashed_password = Column(String(255), nullable=False)
    
    # 用户状态
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # 权限和角色
    role = Column(String(20), default="trader")  # admin, trader, viewer
    permissions = Column(Text, nullable=True)  # JSON字符串存储权限列表
    
    # 风险控制
    risk_limit = Column(Float, default=50000.0)  # 风险限额
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # 其他信息
    avatar = Column(String(500), nullable=True)  # 头像URL
    bio = Column(Text, nullable=True)  # 个人简介
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"
    
    @staticmethod
    def generate_user_id() -> str:
        """生成唯一的用户ID"""
        return f"user_{uuid.uuid4().hex[:12]}"
    
    @staticmethod
    def hash_password(password: str) -> str:
        """加密密码"""
        return pwd_context.hash(password)
    
    def verify_password(self, password: str) -> bool:
        """验证密码"""
        return pwd_context.verify(password, self.hashed_password)
    
    def set_password(self, password: str):
        """设置密码"""
        self.hashed_password = self.hash_password(password)
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "phone": self.phone,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "role": self.role,
            "risk_limit": self.risk_limit,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "avatar": self.avatar,
            "bio": self.bio
        }
    
    def to_safe_dict(self) -> dict:
        """转换为安全字典（不包含敏感信息）"""
        data = self.to_dict()
        # 移除敏感信息
        data.pop("hashed_password", None)
        return data


class UserSession(Base):
    """用户会话表模型"""
    __tablename__ = "user_sessions"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    
    # 会话信息
    session_id = Column(String(100), unique=True, index=True, nullable=False)
    user_id = Column(String(50), index=True, nullable=False)
    
    # 会话状态
    is_active = Column(Boolean, default=True)
    
    # 会话数据
    user_agent = Column(String(500), nullable=True)
    ip_address = Column(String(50), nullable=True)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<UserSession(session_id='{self.session_id}', user_id='{self.user_id}')>"
    
    @staticmethod
    def generate_session_id() -> str:
        """生成唯一的会话ID"""
        return f"session_{uuid.uuid4().hex[:16]}"
    
    def is_expired(self) -> bool:
        """检查会话是否过期"""
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "is_active": self.is_active,
            "user_agent": self.user_agent,
            "ip_address": self.ip_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None
        }


class TradingAccount(Base):
    """交易账户表模型"""
    __tablename__ = "trading_accounts"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    
    # 账户信息
    account_id = Column(String(50), unique=True, index=True, nullable=False)
    user_id = Column(String(50), index=True, nullable=False)
    
    # 账户类型和状态
    account_type = Column(String(20), default="demo")  # demo, real
    is_active = Column(Boolean, default=True)
    
    # 资金信息
    balance = Column(Float, default=10000.0)
    available = Column(Float, default=10000.0)
    frozen = Column(Float, default=0.0)
    margin = Column(Float, default=0.0)
    pnl = Column(Float, default=0.0)
    
    # 网关信息
    gateway_name = Column(String(50), default="SIMULATION")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<TradingAccount(account_id='{self.account_id}', user_id='{self.user_id}')>"
    
    @staticmethod
    def generate_account_id() -> str:
        """生成唯一的账户ID"""
        return f"account_{uuid.uuid4().hex[:12]}"
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "account_id": self.account_id,
            "user_id": self.user_id,
            "account_type": self.account_type,
            "is_active": self.is_active,
            "balance": self.balance,
            "available": self.available,
            "frozen": self.frozen,
            "margin": self.margin,
            "pnl": self.pnl,
            "gateway_name": self.gateway_name,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


class RiskConfig(Base):
    """风险配置表模型"""
    __tablename__ = "risk_configs"
    
    # 主键
    id = Column(Integer, primary_key=True, index=True)
    
    # 用户关联
    user_id = Column(String(50), unique=True, index=True, nullable=False)
    
    # 风险参数
    max_position_value = Column(Float, default=25000.0)  # 最大持仓价值
    max_daily_loss = Column(Float, default=2000.0)       # 日最大亏损
    max_single_order = Column(Float, default=5000.0)     # 单笔订单最大金额
    
    # 允许交易的合约
    allowed_symbols = Column(Text, nullable=True)  # JSON字符串存储合约列表
    
    # 状态
    is_enabled = Column(Boolean, default=True)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<RiskConfig(user_id='{self.user_id}', max_position_value={self.max_position_value})>"
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "max_position_value": self.max_position_value,
            "max_daily_loss": self.max_daily_loss,
            "max_single_order": self.max_single_order,
            "allowed_symbols": self.allowed_symbols,
            "is_enabled": self.is_enabled,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
