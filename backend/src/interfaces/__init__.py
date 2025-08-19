"""
接口层
======

提供对外服务接口：
- REST API 接口
- WebSocket 实时接口
- RPC 内部服务调用接口
"""

from .rest import *

__all__ = [
    # REST API
    'gateway_api',
    'monitor_api', 
    'monitor_dashboard',
    'strategy_data_api',
    'user_trading_api',
    'vnpy_core_api'
]
