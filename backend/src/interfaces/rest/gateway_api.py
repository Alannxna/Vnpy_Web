"""
网关适配服务 FastAPI 应用
=======================

端口: 8004
功能: CTP接口适配、协议转换、订单路由
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional
import uvicorn
from datetime import datetime
import uuid

from src.models.schemas import (
    APIResponse, ErrorResponse, GatewayConfig, GatewayStatus,
    InstrumentInfo, HealthCheckResponse, ServiceStatus
)
from config.app_config import get_app_config
from src.core.logging import get_logger

settings = get_app_config()
logger = get_logger("gateway_api")

# 创建FastAPI应用
app = FastAPI(
    title="VnPy Web - 网关适配服务",
    description="负责CTP接口适配、协议转换和订单路由",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 模拟数据存储
gateway_configs = {}
gateway_status = {}
instruments_cache = {}
service_stats = {
    "start_time": None,
    "gateway_connections": 0,
    "orders_routed": 0,
    "protocol_conversions": 0
}


# === 启动事件 ===

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info("🚀 网关适配服务启动中...")
    service_stats["start_time"] = datetime.now()
    await initialize_gateway_adapters()
    logger.info("✅ 网关适配服务启动成功")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info("⏹️ 网关适配服务关闭中...")
    logger.info("✅ 网关适配服务已关闭")


async def initialize_gateway_adapters():
    """初始化网关适配器"""
    try:
        # 初始化默认网关配置
        default_gateways = [
            {
                "name": "CTP_SIM",
                "type": "CTP",
                "description": "CTP仿真网关",
                "status": "disconnected"
            },
            {
                "name": "IB_GATEWAY",
                "type": "IB",
                "description": "Interactive Brokers网关",
                "status": "disconnected"
            }
        ]
        
        for gw in default_gateways:
            gateway_status[gw["name"]] = GatewayStatus(
                gateway_name=gw["name"],
                gateway_type=gw["type"],
                status=gw["status"],
                last_heartbeat=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                error_count=0
            )
        
        logger.info("网关适配器初始化完成")
    except Exception as e:
        logger.error(f"网关适配器初始化失败: {e}")


# === 健康检查 ===

@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """健康检查"""
    is_healthy = True
    
    checks = {
        "service_running": True,
        "gateway_adapters_ready": len(gateway_status) > 0,
        "protocol_handlers_active": True,
        "order_router_available": True,
    }
    
    return HealthCheckResponse(
        healthy=is_healthy,
        service="网关适配服务",
        status=ServiceStatus.RUNNING,
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        checks=checks,
        version=settings.app_version
    )


@app.get("/", response_model=APIResponse)
async def root():
    """根路径"""
    uptime = 0
    if service_stats["start_time"]:
        uptime = (datetime.now() - service_stats["start_time"]).total_seconds()
    
    return APIResponse(
        success=True,
        message="网关适配服务运行正常",
        data={
            "service": "网关适配服务",
            "version": "1.0.0",
            "features": ["CTP接口", "协议转换", "订单路由", "数据适配", "错误处理"],
            "uptime_seconds": int(uptime),
            "stats": service_stats
        }
    )


# === 网关管理API ===

@app.get("/api/v1/gateways", response_model=APIResponse)
async def get_all_gateways():
    """获取所有网关状态"""
    try:
        gateways = []
        for name, status in gateway_status.items():
            gateways.append(status.__dict__)
        
        return APIResponse(
            success=True,
            message=f"获取网关状态成功，共 {len(gateways)} 个网关",
            data=gateways
        )
    except Exception as e:
        logger.error(f"获取网关状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/gateways/{gateway_name}", response_model=APIResponse)
async def get_gateway_status(gateway_name: str):
    """获取指定网关状态"""
    try:
        if gateway_name in gateway_status:
            return APIResponse(
                success=True,
                message=f"获取网关 {gateway_name} 状态成功",
                data=gateway_status[gateway_name].__dict__
            )
        else:
            raise HTTPException(status_code=404, detail=f"网关 {gateway_name} 不存在")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取网关状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/gateways/connect", response_model=APIResponse)
async def connect_gateway(config: GatewayConfig):
    """连接网关"""
    try:
        service_stats["gateway_connections"] += 1
        
        # 模拟连接过程
        success = await simulate_gateway_connection(config)
        
        if success:
            # 更新网关状态
            gateway_status[config.gateway_name] = GatewayStatus(
                gateway_name=config.gateway_name,
                gateway_type=config.gateway_type,
                status="connected",
                last_heartbeat=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                error_count=0
            )
            
            return APIResponse(
                success=True,
                message=f"网关 {config.gateway_name} 连接成功",
                data={
                    "gateway_name": config.gateway_name,
                    "status": "connected"
                }
            )
        else:
            raise HTTPException(status_code=500, detail="网关连接失败")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"连接网关失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/gateways/{gateway_name}/disconnect", response_model=APIResponse)
async def disconnect_gateway(gateway_name: str):
    """断开网关连接"""
    try:
        if gateway_name in gateway_status:
            # 模拟断开过程
            await simulate_gateway_disconnection(gateway_name)
            
            # 更新网关状态
            gateway_status[gateway_name].status = "disconnected"
            gateway_status[gateway_name].last_heartbeat = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            return APIResponse(
                success=True,
                message=f"网关 {gateway_name} 断开成功",
                data={
                    "gateway_name": gateway_name,
                    "status": "disconnected"
                }
            )
        else:
            raise HTTPException(status_code=404, detail=f"网关 {gateway_name} 不存在")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"断开网关失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def simulate_gateway_connection(config: GatewayConfig):
    """模拟网关连接过程"""
    logger.info(f"连接网关: {config.gateway_name} ({config.gateway_type})")
    # 模拟连接时间
    import asyncio
    await asyncio.sleep(0.5)
    logger.info(f"网关连接成功: {config.gateway_name}")
    return True


async def simulate_gateway_disconnection(gateway_name: str):
    """模拟网关断开过程"""
    logger.info(f"断开网关: {gateway_name}")
    import asyncio
    await asyncio.sleep(0.2)
    logger.info(f"网关断开成功: {gateway_name}")


# === 合约信息API ===

@app.get("/api/v1/instruments", response_model=APIResponse)
async def get_all_instruments():
    """获取所有合约信息"""
    try:
        if not instruments_cache:
            # 生成模拟合约数据
            await load_instruments_data()
        
        instruments = list(instruments_cache.values())
        
        return APIResponse(
            success=True,
            message=f"获取合约信息成功，共 {len(instruments)} 个合约",
            data=[inst.__dict__ for inst in instruments]
        )
    except Exception as e:
        logger.error(f"获取合约信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/instruments/{symbol}", response_model=APIResponse)
async def get_instrument_info(symbol: str):
    """获取指定合约信息"""
    try:
        if symbol in instruments_cache:
            instrument = instruments_cache[symbol]
            return APIResponse(
                success=True,
                message=f"获取合约 {symbol} 信息成功",
                data=instrument.__dict__
            )
        else:
            raise HTTPException(status_code=404, detail=f"合约 {symbol} 不存在")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取合约信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def load_instruments_data():
    """加载合约数据"""
    try:
        # 模拟合约数据
        mock_instruments = [
            {
                "symbol": "rb2501",
                "exchange": "SHFE",
                "name": "螺纹钢2501",
                "product_type": "FUTURES",
                "size": 10.0,
                "pricetick": 1.0,
                "min_volume": 1
            },
            {
                "symbol": "i2501",
                "exchange": "DCE",
                "name": "铁矿石2501",
                "product_type": "FUTURES",
                "size": 100.0,
                "pricetick": 0.5,
                "min_volume": 1
            },
            {
                "symbol": "IF2501",
                "exchange": "CFFEX",
                "name": "沪深300股指期货2501",
                "product_type": "FUTURES",
                "size": 300.0,
                "pricetick": 0.2,
                "min_volume": 1
            }
        ]
        
        for inst_data in mock_instruments:
            instrument = InstrumentInfo(**inst_data)
            instruments_cache[inst_data["symbol"]] = instrument
        
        logger.info(f"加载合约数据完成，共 {len(instruments_cache)} 个合约")
    except Exception as e:
        logger.error(f"加载合约数据失败: {e}")


# === 订单路由API ===

@app.post("/api/v1/orders/route", response_model=APIResponse)
async def route_order(order_data: Dict[str, Any]):
    """路由订单到指定网关"""
    try:
        service_stats["orders_routed"] += 1
        
        # 模拟订单路由过程
        order_id = f"order_{uuid.uuid4().hex[:8]}"
        gateway_name = order_data.get("gateway_name", "CTP_SIM")
        
        # 检查网关状态
        if gateway_name in gateway_status:
            if gateway_status[gateway_name].status != "connected":
                raise HTTPException(status_code=400, detail=f"网关 {gateway_name} 未连接")
        
        # 模拟协议转换和订单发送
        success = await simulate_order_routing(order_id, order_data, gateway_name)
        
        if success:
            return APIResponse(
                success=True,
                message=f"订单路由成功，订单ID: {order_id}",
                data={
                    "order_id": order_id,
                    "gateway_name": gateway_name,
                    "status": "routed"
                }
            )
        else:
            raise HTTPException(status_code=500, detail="订单路由失败")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"订单路由失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def simulate_order_routing(order_id: str, order_data: Dict, gateway_name: str):
    """模拟订单路由过程"""
    logger.info(f"路由订单: {order_id} -> {gateway_name}")
    service_stats["protocol_conversions"] += 1
    
    # 模拟协议转换时间
    import asyncio
    await asyncio.sleep(0.1)
    
    logger.info(f"订单路由完成: {order_id}")
    return True


# === 协议转换API ===

@app.post("/api/v1/protocol/convert", response_model=APIResponse)
async def convert_protocol(source_format: str, target_format: str, data: Dict[str, Any]):
    """协议格式转换"""
    try:
        service_stats["protocol_conversions"] += 1
        
        # 模拟协议转换
        converted_data = await simulate_protocol_conversion(source_format, target_format, data)
        
        return APIResponse(
            success=True,
            message=f"协议转换成功: {source_format} -> {target_format}",
            data={
                "source_format": source_format,
                "target_format": target_format,
                "converted_data": converted_data
            }
        )
    except Exception as e:
        logger.error(f"协议转换失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def simulate_protocol_conversion(source_format: str, target_format: str, data: Dict):
    """模拟协议转换过程"""
    logger.info(f"协议转换: {source_format} -> {target_format}")
    
    # 简单的协议转换模拟
    converted = {
        "original_format": source_format,
        "converted_format": target_format,
        "data": data,
        "conversion_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    return converted


# === 统计信息API ===

@app.get("/api/v1/stats", response_model=APIResponse)
async def get_service_stats():
    """获取服务统计信息"""
    try:
        uptime = 0
        if service_stats["start_time"]:
            uptime = (datetime.now() - service_stats["start_time"]).total_seconds()
        
        connected_gateways = len([gw for gw in gateway_status.values() if gw.status == "connected"])
        
        stats = {
            **service_stats,
            "uptime_seconds": int(uptime),
            "total_gateways": len(gateway_status),
            "connected_gateways": connected_gateways,
            "available_instruments": len(instruments_cache)
        }
        
        return APIResponse(
            success=True,
            message="获取服务统计成功",
            data=stats
        )
    except Exception as e:
        logger.error(f"获取服务统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 启动函数 ===

def start_gateway_service():
    """启动网关适配服务"""
    logger.info("启动网关适配服务 - 端口: 8004")
    from config.app_config import get_app_config
    settings = get_app_config()
    service_config = settings.get_service_config("gateway")
    
    uvicorn.run(
        app,  # 直接使用app对象
        host=settings.service_host,
        port=service_config["port"],
        reload=False,
        log_config=None,  # 使用自定义日志配置
        access_log=False  # 禁用访问日志避免重复
    )


if __name__ == "__main__":
    start_gateway_service()
