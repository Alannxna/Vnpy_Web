#!/usr/bin/env python3
"""
VnPy Web 服务启动器
===================

统一启动各个微服务的入口脚本。

使用方法：
python run_services.py [service_name]

支持的服务：
- vnpy_core: VnPy核心交易引擎服务
- user_trading: 用户交易服务
- strategy_data: 策略数据服务
- gateway: 网关适配服务
- monitor: 监控通知服务

示例：
python run_services.py vnpy_core
python run_services.py user_trading
"""

import sys
import asyncio
import signal
from pathlib import Path
from typing import Optional, Dict, Any

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config.app_config import get_app_config
from src.core.logging import get_logger

# 导入各个服务
from src.domain.trading.vnpy_service import VnPyService
from src.domain.user.user_trading_service import UserTradingService
from src.domain.strategy.strategy_data_service import StrategyDataService
from src.domain.trading.gateway_service import GatewayService
from src.domain.monitoring.monitor_service import MonitorService

# 配置和日志
config = get_app_config()
logger = get_logger("run_services")

# 服务映射
SERVICES = {
    "vnpy_core": {
        "class": VnPyService,
        "name": "VnPy核心交易引擎服务",
        "port": 8006,
        "async": False  # VnPy服务是同步的
    },
    "user_trading": {
        "module": "src.interfaces.rest.user_trading_api",
        "function": "start_user_trading_service",
        "name": "用户交易服务",
        "port": 8001,
        "async": False
    },
    "strategy_data": {
        "class": StrategyDataService,
        "name": "策略数据服务",
        "port": 8002,
        "async": True
    },
    "gateway": {
        "class": GatewayService,
        "name": "网关适配服务",
        "port": 8004,
        "async": True
    },
    "monitor": {
        "class": MonitorService,
        "name": "监控通知服务",
        "port": 8005,
        "async": True
    }
}

# 全局服务实例
service_instance: Optional[Any] = None
stop_event = asyncio.Event()


def signal_handler(signum, frame):
    """信号处理器"""
    logger.info(f"收到信号 {signum}，正在停止服务...")
    if stop_event:
        asyncio.create_task(stop_service())


async def stop_service():
    """停止服务"""
    global service_instance
    if service_instance:
        try:
            if hasattr(service_instance, 'stop'):
                if asyncio.iscoroutinefunction(service_instance.stop):
                    await service_instance.stop()
                else:
                    service_instance.stop()
            logger.info("服务停止成功")
        except Exception as e:
            logger.error(f"停止服务失败: {e}")
    
    stop_event.set()


async def run_async_service(service_name: str, service_config: Dict[str, Any]):
    """运行异步服务"""
    global service_instance
    
    try:
        # 创建服务实例
        service_class = service_config["class"]
        logger.info(f"创建服务实例: {service_class}")
        service_instance = service_class()
        
        logger.info(f"正在启动 {service_config['name']}...")
        
        # 启动服务
        print(f"准备调用 {service_instance}.start()")
        success = await service_instance.start()
        print(f"服务启动结果: {success}")
        logger.info(f"服务启动结果: {success}")
        if not success:
            logger.error(f"{service_config['name']} 启动失败")
            return False
        
        logger.info(f"✅ {service_config['name']} 启动成功，端口: {service_config['port']}")
        
        # 等待停止信号
        logger.info(f"等待停止信号...")
        await stop_event.wait()
        
        return True
        
    except Exception as e:
        import traceback
        logger.error(f"运行 {service_config['name']} 异常: {e}")
        logger.error(f"详细错误信息: {traceback.format_exc()}")
        return False


def run_sync_service(service_name: str, service_config: Dict[str, Any]):
    """运行同步服务 (VnPy Core 或 API服务)"""
    global service_instance
    
    try:
        logger.info(f"正在启动 {service_config['name']}...")
        
        if "class" in service_config:
            # 服务类模式 (VnPy Core)
            service_class = service_config["class"]
            service_instance = service_class()
            
            # 启动服务
            success = service_instance.start()
            if not success:
                logger.error(f"{service_config['name']} 启动失败")
                return False
            
            logger.info(f"✅ {service_config['name']} 启动成功，端口: {service_config['port']}")
            
            # 保持运行
            try:
                import time
                while not stop_event.is_set():
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
            
        elif "module" in service_config and "function" in service_config:
            # API模块函数模式
            import importlib
            module = importlib.import_module(service_config["module"])
            start_func = getattr(module, service_config["function"])
            
            logger.info(f"✅ {service_config['name']} 启动成功，端口: {service_config['port']}")
            
            # 直接调用启动函数（会阻塞）
            start_func()
        
        return True
        
    except Exception as e:
        import traceback
        logger.error(f"运行 {service_config['name']} 异常: {e}")
        logger.error(f"详细错误信息: {traceback.format_exc()}")
        return False


async def main():
    """主函数"""
    print("异步main函数开始")
    
    if len(sys.argv) != 2:
        print("使用方法: python run_services.py [service_name]")
        print(f"支持的服务: {', '.join(SERVICES.keys())}")
        sys.exit(1)
    
    service_name = sys.argv[1]
    print(f"异步main: 服务名 {service_name}")
    
    if service_name not in SERVICES:
        print(f"❌ 未知服务: {service_name}")
        print(f"支持的服务: {', '.join(SERVICES.keys())}")
        sys.exit(1)
    
    service_config = SERVICES[service_name]
    print(f"异步main: 配置 {service_config}")
    
    # 注册信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info(f"🚀 启动服务: {service_config['name']}")
    
    try:
        # 根据服务类型选择运行方式
        if service_config["async"]:
            # 异步服务
            print("异步main: 调用run_async_service")
            success = await run_async_service(service_name, service_config)
        else:
            # 同步服务 (VnPy Core)
            success = run_sync_service(service_name, service_config)
        
        if success:
            logger.info(f"🎉 {service_config['name']} 运行完成")
        else:
            logger.error(f"❌ {service_config['name']} 运行失败")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("收到中断信号，正在停止服务...")
        await stop_service()
    except Exception as e:
        import traceback
        logger.error(f"服务运行异常: {e}")
        logger.error(f"详细错误信息: {traceback.format_exc()}")
        sys.exit(1)


if __name__ == "__main__":
    print(f"脚本启动，参数: {sys.argv}")
    try:
        # 检查命令行参数
        print("步骤1: 开始参数检查")
        logger.info(f"开始执行，参数: {sys.argv}")
        
        if len(sys.argv) != 2:
            print("使用方法: python run_services.py [service_name]")
            print(f"支持的服务: {', '.join(SERVICES.keys())}")
            sys.exit(1)
        
        service_name = sys.argv[1]
        print(f"步骤2: 服务名 {service_name}")
        logger.info(f"请求的服务名: {service_name}")
        
        if service_name not in SERVICES:
            print(f"❌ 未知服务: {service_name}")
            print(f"支持的服务: {', '.join(SERVICES.keys())}")
            sys.exit(1)
        
        service_config = SERVICES[service_name]
        print(f"步骤3: 获取配置 {service_config}")
        logger.info(f"检测到服务配置: {service_config}")
        
        if not service_config["async"]:
            # VnPy Core是同步服务，特殊处理
            print("步骤4a: 启动同步服务")
            logger.info("启动同步服务")
            run_sync_service(service_name, service_config)
        else:
            # 异步服务
            print("步骤4b: 启动异步服务")
            logger.info("启动异步服务")
            asyncio.run(main())
    except Exception as e:
        import traceback
        print(f"脚本执行异常: {e}")
        print(f"详细错误信息: {traceback.format_exc()}")
        logger.error(f"脚本执行异常: {e}")
        logger.error(f"详细错误信息: {traceback.format_exc()}")
        sys.exit(1)
