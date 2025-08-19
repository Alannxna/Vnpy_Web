"""
用户域
======

负责用户相关的核心业务逻辑：
- 用户认证与授权
- 账户管理
- 交易权限控制
- 用户数据管理
"""

from .user_trading_service import UserTradingService, get_user_trading_service
from .user_database_service import UserDatabaseService, user_db_service

__all__ = [
    'UserTradingService',
    'get_user_trading_service',
    'UserDatabaseService',
    'user_db_service'
]
