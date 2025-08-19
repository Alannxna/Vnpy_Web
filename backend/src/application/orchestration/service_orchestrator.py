"""
服务编排器
==========

负责协调各个领域服务，实现复杂的业务流程
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from src.core.base import BaseApplicationService, ApplicationServiceConfig, WorkflowDefinition, WorkflowStep
from src.core.logging import get_logger


@dataclass
class OrchestrationConfig(ApplicationServiceConfig):
    """服务编排配置"""
    service_name: str = "service_orchestrator"
    description: str = "跨领域服务编排器"


class ServiceOrchestrator(BaseApplicationService):
    """
    服务编排器
    
    提供跨领域的服务协调功能：
    - 交易流程编排
    - 用户操作工作流
    - 策略执行协调
    - 监控告警处理
    """
    
    def __init__(self):
        config = OrchestrationConfig()
        super().__init__(config)
        
        self.logger = get_logger("service_orchestrator")
        
        # 领域服务注册表
        self.domain_services = {}
        
        self.logger.info("服务编排器初始化完成")
    
    async def _start_impl(self) -> bool:
        """启动服务编排器"""
        try:
            # 初始化工作流
            await self._initialize_workflows()
            
            # 初始化服务注册
            await self._initialize_services()
            
            self.logger.info("服务编排器启动成功")
            return True
            
        except Exception as e:
            self.logger.exception(f"服务编排器启动失败: {e}")
            return False
    
    async def _stop_impl(self) -> bool:
        """停止服务编排器"""
        try:
            # 清理资源
            self.domain_services.clear()
            
            self.logger.info("服务编排器停止成功")
            return True
            
        except Exception as e:
            self.logger.exception(f"服务编排器停止失败: {e}")
            return False
    
    async def _initialize_workflows(self):
        """初始化工作流定义"""
        
        # 用户交易工作流
        trading_workflow = WorkflowDefinition(
            workflow_id="user_trading_flow",
            workflow_name="用户交易流程",
            description="处理用户下单到成交的完整流程",
            steps=[
                WorkflowStep(
                    step_id="validate_user",
                    step_name="验证用户",
                    service_name="user_service",
                    method_name="validate_user_permissions"
                ),
                WorkflowStep(
                    step_id="validate_order",
                    step_name="验证订单",
                    service_name="trading_service", 
                    method_name="validate_order",
                    depends_on=["validate_user"]
                ),
                WorkflowStep(
                    step_id="execute_order",
                    step_name="执行订单",
                    service_name="trading_service",
                    method_name="execute_order",
                    compensation_method="cancel_order",
                    depends_on=["validate_order"]
                ),
                WorkflowStep(
                    step_id="update_position",
                    step_name="更新持仓",
                    service_name="trading_service",
                    method_name="update_position",
                    compensation_method="revert_position",
                    depends_on=["execute_order"]
                ),
                WorkflowStep(
                    step_id="record_transaction",
                    step_name="记录交易",
                    service_name="user_service",
                    method_name="record_transaction",
                    depends_on=["update_position"]
                )
            ]
        )
        
        await self.register_workflow(trading_workflow)
        
        # 策略启动工作流
        strategy_workflow = WorkflowDefinition(
            workflow_id="strategy_startup_flow",
            workflow_name="策略启动流程",
            description="策略从配置到运行的完整流程",
            steps=[
                WorkflowStep(
                    step_id="load_strategy",
                    step_name="加载策略",
                    service_name="strategy_service",
                    method_name="load_strategy_class"
                ),
                WorkflowStep(
                    step_id="validate_config",
                    step_name="验证配置",
                    service_name="strategy_service",
                    method_name="validate_strategy_config",
                    depends_on=["load_strategy"]
                ),
                WorkflowStep(
                    step_id="subscribe_data",
                    step_name="订阅数据",
                    service_name="strategy_data_service",
                    method_name="subscribe_market_data",
                    depends_on=["validate_config"]
                ),
                WorkflowStep(
                    step_id="initialize_strategy",
                    step_name="初始化策略",
                    service_name="strategy_service",
                    method_name="initialize_strategy_instance",
                    compensation_method="cleanup_strategy",
                    depends_on=["subscribe_data"]
                ),
                WorkflowStep(
                    step_id="start_strategy",
                    step_name="启动策略",
                    service_name="strategy_service",
                    method_name="start_strategy",
                    compensation_method="stop_strategy",
                    depends_on=["initialize_strategy"]
                )
            ]
        )
        
        await self.register_workflow(strategy_workflow)
        
        self.logger.info("工作流定义初始化完成")
    
    async def _initialize_services(self):
        """初始化服务注册"""
        
        # 这里会在实际使用时注册真实的服务实例
        # 现在只是定义服务依赖关系
        
        service_dependencies = {
            "user_service": [],
            "trading_service": ["user_service"],
            "strategy_service": ["trading_service"],
            "strategy_data_service": ["strategy_service"],
            "monitor_service": ["trading_service", "strategy_service"]
        }
        
        for service_name, deps in service_dependencies.items():
            self.service_dependencies[service_name] = deps
        
        self.logger.info("服务依赖关系初始化完成")
    
    async def execute_trading_flow(self, user_id: str, order_data: Dict[str, Any]) -> str:
        """
        执行交易流程
        
        Args:
            user_id: 用户ID
            order_data: 订单数据
            
        Returns:
            str: 工作流实例ID
        """
        input_data = {
            "user_id": user_id,
            "order_data": order_data
        }
        
        instance_id = await self.start_workflow("user_trading_flow", input_data)
        self.logger.info(f"启动交易流程: {instance_id}")
        
        return instance_id
    
    async def execute_strategy_startup_flow(self, strategy_config: Dict[str, Any]) -> str:
        """
        执行策略启动流程
        
        Args:
            strategy_config: 策略配置
            
        Returns:
            str: 工作流实例ID
        """
        input_data = {
            "strategy_config": strategy_config
        }
        
        instance_id = await self.start_workflow("strategy_startup_flow", input_data)
        self.logger.info(f"启动策略启动流程: {instance_id}")
        
        return instance_id
    
    async def register_domain_service(self, domain: str, service_instance: Any):
        """
        注册领域服务
        
        Args:
            domain: 领域名称
            service_instance: 服务实例
        """
        self.domain_services[domain] = service_instance
        await self.register_service(f"{domain}_service", service_instance)
        
        self.logger.info(f"注册领域服务: {domain}")
    
    async def get_orchestration_metrics(self) -> Dict[str, Any]:
        """
        获取编排器监控指标
        
        Returns:
            Dict[str, Any]: 编排器指标
        """
        app_metrics = await self.get_application_metrics()
        
        return {
            **app_metrics,
            "domain_services": len(self.domain_services),
            "service_dependencies": len(self.service_dependencies)
        }


# 全局服务编排器实例
_service_orchestrator: Optional[ServiceOrchestrator] = None

def get_service_orchestrator() -> ServiceOrchestrator:
    """获取服务编排器单例实例"""
    global _service_orchestrator
    if _service_orchestrator is None:
        _service_orchestrator = ServiceOrchestrator()
    return _service_orchestrator
