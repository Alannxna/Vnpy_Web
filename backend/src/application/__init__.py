"""
应用层
======

提供应用级服务编排和业务流程管理：
- 服务编排 (Service Orchestration)
- 工作流管理 (Workflow Management)
- 跨域业务协调
- 事务管理
"""

from .orchestration import *
from .workflows import *

__all__ = [
    # 服务编排
    'orchestration',
    
    # 工作流
    'workflows'
]
