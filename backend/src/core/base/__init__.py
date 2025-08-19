"""
核心基础模块
============

提供所有服务的基础抽象类和接口定义
"""

from .service_base import BaseService, ServiceStatus, ServiceConfig
from .domain_service import BaseDomainService
from .application_service import BaseApplicationService, ApplicationServiceConfig, WorkflowDefinition, WorkflowStep
from .infrastructure_service import BaseInfrastructureService

__all__ = [
    'BaseService',
    'ServiceStatus', 
    'ServiceConfig',
    'BaseDomainService',
    'BaseApplicationService',
    'ApplicationServiceConfig',
    'WorkflowDefinition',
    'WorkflowStep',
    'BaseInfrastructureService'
]
