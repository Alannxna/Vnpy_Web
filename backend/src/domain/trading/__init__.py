"""
交易域
======

负责交易相关的核心业务逻辑：
- VnPy交易引擎管理
- 网关连接管理
- 订单管理
- 持仓管理
- 市场数据处理
"""

from .vnpy_service import VnPyService, get_vnpy_service
from .gateway_service import GatewayService

__all__ = [
    'VnPyService',
    'get_vnpy_service',
    'GatewayService'
]
