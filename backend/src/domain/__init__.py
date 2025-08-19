"""
领域层
======

包含所有业务领域的核心服务：
- 交易域 (Trading Domain)
- 用户域 (User Domain)  
- 策略域 (Strategy Domain)
- 监控域 (Monitoring Domain)
"""

from .trading import *
from .user import *
from .strategy import *
from .monitoring import *

__all__ = [
    # 交易域
    'vnpy_service',
    'gateway_service',
    
    # 用户域
    'user_trading_service',
    'user_database_service',
    
    # 策略域
    'strategy_service',
    'strategy_data_service',
    
    # 监控域
    'monitor_service',
]
