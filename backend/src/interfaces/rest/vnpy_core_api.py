"""
VnPy核心服务 FastAPI 应用（集成策略管理）
======================================

端口: 8006
功能: VnPy引擎管理、事件处理、网关连接、市场数据、策略管理
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional
import uvicorn
import asyncio
import json
from datetime import datetime

from src.models.schemas import (
    APIResponse, ErrorResponse, EngineStatusResponse, GatewayConnectRequest,
    GatewayInfo, MarketDataRequest, MarketData, OrderRequest, OrderInfo,
    HealthCheckResponse, ServiceStatus, WebSocketMessage,
    StrategyCreateRequest, StrategyUpdateRequest, StrategyInfo,
    StrategyLog, StrategyPerformance
)
from src.domain.trading.vnpy_service import get_vnpy_service
from config.app_config import get_app_config
from src.core.logging import get_logger

settings = get_app_config()
logger = get_logger("vnpy_core_api")

# 创建FastAPI应用
app = FastAPI(
    title="VnPy Web - VnPy集成核心服务",
    description="负责VnPy引擎管理、事件处理、网关连接、市场数据分发和策略管理",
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

# 获取服务实例
vnpy_service = get_vnpy_service()

# WebSocket连接管理器
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket客户端连接: {websocket.client}")
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket客户端断开: {websocket.client}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            await websocket.send_text(message)
        except:
            self.disconnect(websocket)
    
    async def broadcast(self, message: str):
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                disconnected.append(connection)
        
        # 清理断开的连接
        for connection in disconnected:
            self.disconnect(connection)

manager = ConnectionManager()


# === 启动事件 ===

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info("🚀 VnPy集成核心服务启动中...")
    success = vnpy_service.start()
    if success:
        logger.info("✅ VnPy集成核心服务启动成功（包含策略管理）")
        # 注册事件处理器，用于WebSocket推送
        vnpy_service.register_event_handler("tick", broadcast_market_data)
        vnpy_service.register_event_handler("order", broadcast_order_update)
        vnpy_service.register_event_handler("trade", broadcast_trade_update)
        # 注册策略事件处理器
        vnpy_service.register_event_handler("strategy_log", broadcast_strategy_log)
        vnpy_service.register_event_handler("strategy_status", broadcast_strategy_status)
        vnpy_service.register_event_handler("stop_order", broadcast_stop_order)
    else:
        logger.error("❌ VnPy集成核心服务启动失败")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info("⏹️ VnPy核心服务关闭中...")
    vnpy_service.stop()
    logger.info("✅ VnPy核心服务已关闭")


# === WebSocket事件广播处理器 ===

async def broadcast_market_data(data: Dict[str, Any]):
    """广播市场数据"""
    message = WebSocketMessage(type="tick", data=data)
    await manager.broadcast(message.json())

async def broadcast_order_update(data: Dict[str, Any]):
    """广播订单更新"""
    message = WebSocketMessage(type="order", data=data)
    await manager.broadcast(message.json())

async def broadcast_trade_update(data: Dict[str, Any]):
    """广播成交更新"""
    message = WebSocketMessage(type="trade", data=data)
    await manager.broadcast(message.json())

async def broadcast_strategy_log(data: Dict[str, Any]):
    """广播策略日志"""
    message = WebSocketMessage(type="strategy_log", data=data)
    await manager.broadcast(message.json())

async def broadcast_strategy_status(data: Dict[str, Any]):
    """广播策略状态更新"""
    message = WebSocketMessage(type="strategy_status", data=data)
    await manager.broadcast(message.json())

async def broadcast_stop_order(data: Dict[str, Any]):
    """广播停止单更新"""
    message = WebSocketMessage(type="stop_order", data=data)
    await manager.broadcast(message.json())


# === 健康检查 ===

@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """健康检查"""
    status = vnpy_service.get_status()
    is_healthy = status == "running"
    
    checks = {
        "engine_running": status == "running",
        "main_engine_initialized": vnpy_service.main_engine is not None,
        "event_engine_initialized": vnpy_service.event_engine is not None,
        "cta_engine_initialized": vnpy_service._strategy_initialized,
        "gateways_available": len(vnpy_service.get_gateways()) >= 0,
        "redis_enabled": vnpy_service._redis_enabled,
    }
    
    return HealthCheckResponse(
        healthy=is_healthy,
        service="VnPy集成核心服务",
        status=ServiceStatus(status),
        timestamp="",
        checks=checks,
        version=settings.app_version
    )


@app.get("/", response_model=APIResponse)
async def root():
    """根路径"""
    strategy_stats = vnpy_service.get_strategy_stats()
    return APIResponse(
        success=True,
        message="VnPy集成核心服务运行正常",
        data={
            "service": "VnPy集成核心服务",
            "status": vnpy_service.get_status(),
            "version": "1.0.0",
            "features": ["引擎管理", "事件处理", "网关连接", "市场数据", "订单管理", "策略管理"],
            "strategy_stats": strategy_stats
        }
    )


# === VnPy引擎管理API ===

@app.get("/api/v1/engine/status", response_model=APIResponse)
async def get_engine_status():
    """获取引擎状态"""
    try:
        status = vnpy_service.get_status()
        market_data_count = len(vnpy_service.get_all_market_data())
        orders_count = len(vnpy_service.get_orders())
        
        engine_status = EngineStatusResponse(
            status=ServiceStatus(status),
            main_engine_initialized=vnpy_service.main_engine is not None,
            event_engine_initialized=vnpy_service.event_engine is not None,
            gateways_count=len(vnpy_service.get_gateways()),
            cached_ticks=market_data_count,
            cached_orders=orders_count
        )
        
        return APIResponse(
            success=True,
            message="获取引擎状态成功",
            data=engine_status.dict()
        )
    except Exception as e:
        logger.error(f"获取引擎状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/engine/start", response_model=APIResponse)
async def start_engine():
    """启动VnPy引擎"""
    try:
        success = vnpy_service.start()
        if success:
            return APIResponse(
                success=True,
                message="VnPy引擎启动成功",
                data={"status": vnpy_service.get_status()}
            )
        else:
            raise HTTPException(status_code=500, detail="VnPy引擎启动失败")
    except Exception as e:
        logger.error(f"启动引擎失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/engine/stop", response_model=APIResponse)
async def stop_engine():
    """停止VnPy引擎"""
    try:
        success = vnpy_service.stop()
        if success:
            return APIResponse(
                success=True,
                message="VnPy引擎停止成功",
                data={"status": vnpy_service.get_status()}
            )
        else:
            raise HTTPException(status_code=500, detail="VnPy引擎停止失败")
    except Exception as e:
        logger.error(f"停止引擎失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 网关管理API ===

@app.get("/api/v1/gateways", response_model=APIResponse)
async def get_gateways():
    """获取所有网关状态"""
    try:
        gateways = vnpy_service.get_gateways()
        gateway_list = [{"name": gw, "status": "unknown"} for gw in gateways]
        
        return APIResponse(
            success=True,
            message="获取网关列表成功",
            data=gateway_list
        )
    except Exception as e:
        logger.error(f"获取网关列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/gateways/connect", response_model=APIResponse)
async def connect_gateway(request: GatewayConnectRequest):
    """连接交易网关"""
    try:
        success = vnpy_service.connect_gateway(
            request.gateway_name, 
            request.settings
        )
        
        if success:
            return APIResponse(
                success=True,
                message=f"网关 {request.gateway_name} 连接成功",
                data={"gateway_name": request.gateway_name, "status": "connecting"}
            )
        else:
            raise HTTPException(status_code=500, detail="网关连接失败")
    except Exception as e:
        logger.error(f"连接网关失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/gateways/{gateway_name}/disconnect", response_model=APIResponse)
async def disconnect_gateway(gateway_name: str):
    """断开交易网关"""
    try:
        success = vnpy_service.disconnect_gateway(gateway_name)
        
        if success:
            return APIResponse(
                success=True,
                message=f"网关 {gateway_name} 断开成功",
                data={"gateway_name": gateway_name, "status": "disconnected"}
            )
        else:
            raise HTTPException(status_code=500, detail="网关断开失败")
    except Exception as e:
        logger.error(f"断开网关失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 市场数据API ===

@app.post("/api/v1/market/subscribe", response_model=APIResponse)
async def subscribe_market_data(request: MarketDataRequest):
    """订阅市场数据"""
    try:
        # 简化实现：这里需要根据symbol解析exchange
        from vnpy.trader.constant import Exchange
        
        success_count = 0
        for symbol in request.symbols:
            # 简单的交易所解析（实际项目应该更完善）
            if "SHFE" in symbol:
                exchange = Exchange.SHFE
            elif "DCE" in symbol:
                exchange = Exchange.DCE
            elif "CFFEX" in symbol:
                exchange = Exchange.CFFEX
            else:
                exchange = Exchange.SSE
            
            symbol_code = symbol.split('.')[0]
            success = vnpy_service.subscribe_market_data(symbol_code, exchange)
            if success:
                success_count += 1
        
        return APIResponse(
            success=True,
            message=f"订阅市场数据完成，成功: {success_count}/{len(request.symbols)}",
            data={"symbols": request.symbols, "success_count": success_count}
        )
    except Exception as e:
        logger.error(f"订阅市场数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/market/tick/{symbol}", response_model=APIResponse)
async def get_latest_tick(symbol: str):
    """获取最新tick数据"""
    try:
        # 尝试从缓存获取数据
        market_data = None
        for key, data in vnpy_service.get_all_market_data().items():
            if symbol in key:
                market_data = data
                break
        
        if market_data:
            return APIResponse(
                success=True,
                message="获取市场数据成功",
                data=market_data.__dict__
            )
        else:
            return APIResponse(
                success=False,
                message=f"未找到合约 {symbol} 的市场数据",
                data=None
            )
    except Exception as e:
        logger.error(f"获取市场数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/market/all", response_model=APIResponse)
async def get_all_market_data():
    """获取所有市场数据"""
    try:
        market_data = vnpy_service.get_all_market_data()
        data = {key: value.__dict__ for key, value in market_data.items()}
        
        return APIResponse(
            success=True,
            message=f"获取市场数据成功，共 {len(data)} 个合约",
            data=data
        )
    except Exception as e:
        logger.error(f"获取市场数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 订单和交易API ===

@app.post("/api/v1/orders/send", response_model=APIResponse)
async def send_order(request: OrderRequest):
    """发送委托订单"""
    try:
        from vnpy.trader.constant import Exchange, Direction, Offset, OrderType
        
        # 转换枚举类型
        exchange = Exchange(request.exchange)
        direction = Direction(request.direction)
        offset = Offset(request.offset)
        order_type = OrderType(request.order_type)
        
        order_id = vnpy_service.send_order(
            symbol=request.symbol,
            exchange=exchange,
            direction=direction,
            offset=offset,
            price=request.price,
            volume=request.volume,
            order_type=order_type,
            gateway_name=request.gateway_name
        )
        
        if order_id:
            return APIResponse(
                success=True,
                message="订单发送成功",
                data={"order_id": order_id}
            )
        else:
            raise HTTPException(status_code=500, detail="订单发送失败")
    except Exception as e:
        logger.error(f"发送订单失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/orders/{order_id}/cancel", response_model=APIResponse)
async def cancel_order(order_id: str, gateway_name: str = ""):
    """撤销委托订单"""
    try:
        success = vnpy_service.cancel_order(order_id, gateway_name)
        
        if success:
            return APIResponse(
                success=True,
                message="订单撤销成功",
                data={"order_id": order_id}
            )
        else:
            raise HTTPException(status_code=500, detail="订单撤销失败")
    except Exception as e:
        logger.error(f"撤销订单失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/orders/active", response_model=APIResponse)
async def get_active_orders():
    """获取活跃订单"""
    try:
        orders = vnpy_service.get_orders()
        order_data = [order.__dict__ for order in orders]
        
        return APIResponse(
            success=True,
            message=f"获取活跃订单成功，共 {len(orders)} 个订单",
            data=order_data
        )
    except Exception as e:
        logger.error(f"获取活跃订单失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/positions", response_model=APIResponse)
async def get_positions():
    """获取持仓信息"""
    try:
        positions = vnpy_service.get_positions()
        
        return APIResponse(
            success=True,
            message=f"获取持仓信息成功，共 {len(positions)} 个持仓",
            data=positions
        )
    except Exception as e:
        logger.error(f"获取持仓信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/accounts", response_model=APIResponse)
async def get_accounts():
    """获取账户信息"""
    try:
        accounts = vnpy_service.get_accounts()
        
        return APIResponse(
            success=True,
            message=f"获取账户信息成功，共 {len(accounts)} 个账户",
            data=accounts
        )
    except Exception as e:
        logger.error(f"获取账户信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 策略管理API ===

@app.get("/api/v1/strategies/classes", response_model=APIResponse)
async def get_strategy_classes():
    """获取所有可用策略类"""
    try:
        class_names = vnpy_service.get_strategy_class_names()
        return APIResponse(
            success=True,
            message=f"获取策略类成功，共 {len(class_names)} 个策略类",
            data=class_names
        )
    except Exception as e:
        logger.error(f"获取策略类失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/strategies", response_model=APIResponse)
async def get_all_strategies():
    """获取所有策略列表"""
    try:
        strategies = vnpy_service.get_all_strategies()
        strategy_data = [strategy.__dict__ for strategy in strategies]
        return APIResponse(
            success=True,
            message=f"获取策略列表成功，共 {len(strategies)} 个策略",
            data=strategy_data
        )
    except Exception as e:
        logger.error(f"获取策略列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/strategies/{strategy_name}", response_model=APIResponse)
async def get_strategy_info(strategy_name: str):
    """获取策略详细信息"""
    try:
        strategy_info = vnpy_service.get_strategy_info(strategy_name)
        if strategy_info:
            return APIResponse(
                success=True,
                message="获取策略信息成功",
                data=strategy_info.__dict__
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"策略 {strategy_name} 不存在"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取策略信息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/strategies", response_model=APIResponse)
async def create_strategy(request: StrategyCreateRequest):
    """创建策略"""
    try:
        success = vnpy_service.add_strategy(
            class_name=request.class_name,
            strategy_name=request.strategy_name,
            vt_symbol=request.vt_symbol,
            setting=request.setting
        )
        
        if success:
            return APIResponse(
                success=True,
                message=f"策略 {request.strategy_name} 创建成功",
                data={
                    "strategy_name": request.strategy_name,
                    "class_name": request.class_name,
                    "vt_symbol": request.vt_symbol
                }
            )
        else:
            raise HTTPException(status_code=500, detail="策略创建失败")
    except Exception as e:
        logger.error(f"创建策略失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/v1/strategies/{strategy_name}", response_model=APIResponse)
async def update_strategy(strategy_name: str, request: StrategyUpdateRequest):
    """更新策略参数"""
    try:
        # 验证策略是否存在
        if not vnpy_service.get_strategy_info(strategy_name):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"策略 {strategy_name} 不存在"
            )
        
        success = vnpy_service.edit_strategy(strategy_name, request.setting)
        
        if success:
            return APIResponse(
                success=True,
                message=f"策略 {strategy_name} 参数更新成功",
                data={"strategy_name": strategy_name, "settings": request.setting}
            )
        else:
            raise HTTPException(status_code=500, detail="策略参数更新失败")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新策略参数失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/strategies/{strategy_name}", response_model=APIResponse)
async def remove_strategy(strategy_name: str):
    """删除策略"""
    try:
        # 验证策略是否存在
        if not vnpy_service.get_strategy_info(strategy_name):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"策略 {strategy_name} 不存在"
            )
        
        success = vnpy_service.remove_strategy(strategy_name)
        
        if success:
            return APIResponse(
                success=True,
                message=f"策略 {strategy_name} 删除成功",
                data={"strategy_name": strategy_name}
            )
        else:
            raise HTTPException(status_code=500, detail="策略删除失败")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除策略失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/strategies/{strategy_name}/init", response_model=APIResponse)
async def init_strategy(strategy_name: str):
    """初始化策略"""
    try:
        success = vnpy_service.init_strategy(strategy_name)
        
        if success:
            return APIResponse(
                success=True,
                message=f"策略 {strategy_name} 初始化成功",
                data={"strategy_name": strategy_name, "action": "init"}
            )
        else:
            raise HTTPException(status_code=500, detail="策略初始化失败")
    except Exception as e:
        logger.error(f"初始化策略失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/strategies/{strategy_name}/start", response_model=APIResponse)
async def start_strategy(strategy_name: str):
    """启动策略"""
    try:
        success = vnpy_service.start_strategy(strategy_name)
        
        if success:
            return APIResponse(
                success=True,
                message=f"策略 {strategy_name} 启动成功",
                data={"strategy_name": strategy_name, "action": "start"}
            )
        else:
            raise HTTPException(status_code=500, detail="策略启动失败")
    except Exception as e:
        logger.error(f"启动策略失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/strategies/{strategy_name}/stop", response_model=APIResponse)
async def stop_strategy(strategy_name: str):
    """停止策略"""
    try:
        success = vnpy_service.stop_strategy(strategy_name)
        
        if success:
            return APIResponse(
                success=True,
                message=f"策略 {strategy_name} 停止成功",
                data={"strategy_name": strategy_name, "action": "stop"}
            )
        else:
            raise HTTPException(status_code=500, detail="策略停止失败")
    except Exception as e:
        logger.error(f"停止策略失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/strategies/init_all", response_model=APIResponse)
async def init_all_strategies():
    """初始化所有策略"""
    try:
        success = vnpy_service.init_all_strategies()
        strategies_count = len(vnpy_service.get_all_strategies())
        
        if success:
            return APIResponse(
                success=True,
                message=f"所有策略初始化成功，共 {strategies_count} 个策略",
                data={"action": "init_all", "count": strategies_count}
            )
        else:
            raise HTTPException(status_code=500, detail="批量初始化策略失败")
    except Exception as e:
        logger.error(f"批量初始化策略失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/strategies/start_all", response_model=APIResponse)
async def start_all_strategies():
    """启动所有策略"""
    try:
        success = vnpy_service.start_all_strategies()
        strategies_count = len(vnpy_service.get_all_strategies())
        
        if success:
            return APIResponse(
                success=True,
                message=f"所有策略启动成功，共 {strategies_count} 个策略",
                data={"action": "start_all", "count": strategies_count}
            )
        else:
            raise HTTPException(status_code=500, detail="批量启动策略失败")
    except Exception as e:
        logger.error(f"批量启动策略失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/strategies/stop_all", response_model=APIResponse)
async def stop_all_strategies():
    """停止所有策略"""
    try:
        success = vnpy_service.stop_all_strategies()
        strategies_count = len(vnpy_service.get_all_strategies())
        
        if success:
            return APIResponse(
                success=True,
                message=f"所有策略停止成功，共 {strategies_count} 个策略",
                data={"action": "stop_all", "count": strategies_count}
            )
        else:
            raise HTTPException(status_code=500, detail="批量停止策略失败")
    except Exception as e:
        logger.error(f"批量停止策略失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/strategies/logs", response_model=APIResponse)
async def get_all_strategy_logs(limit: int = 100):
    """获取所有策略日志"""
    try:
        logs = vnpy_service.get_strategy_logs(limit=limit)
        log_data = [log.__dict__ for log in logs]
        return APIResponse(
            success=True,
            message=f"获取策略日志成功，共 {len(logs)} 条",
            data=log_data
        )
    except Exception as e:
        logger.error(f"获取策略日志失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/strategies/{strategy_name}/logs", response_model=APIResponse)
async def get_strategy_logs(strategy_name: str, limit: int = 100):
    """获取指定策略的日志"""
    try:
        logs = vnpy_service.get_strategy_logs(strategy_name=strategy_name, limit=limit)
        log_data = [log.__dict__ for log in logs]
        return APIResponse(
            success=True,
            message=f"获取策略 {strategy_name} 日志成功，共 {len(logs)} 条",
            data=log_data
        )
    except Exception as e:
        logger.error(f"获取策略日志失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/strategies/{strategy_name}/performance", response_model=APIResponse)
async def get_strategy_performance(strategy_name: str):
    """获取策略绩效数据"""
    try:
        performance = vnpy_service.get_strategy_performance(strategy_name)
        
        if performance:
            return APIResponse(
                success=True,
                message=f"获取策略 {strategy_name} 绩效数据成功",
                data=performance
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"策略 {strategy_name} 不存在或无绩效数据"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取策略绩效失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/strategies/stats", response_model=APIResponse)
async def get_strategy_stats():
    """获取策略统计信息"""
    try:
        stats = vnpy_service.get_strategy_stats()
        return APIResponse(
            success=True,
            message="获取策略统计成功",
            data=stats
        )
    except Exception as e:
        logger.error(f"获取策略统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === WebSocket API ===

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket连接端点"""
    await manager.connect(websocket)
    try:
        while True:
            # 接收客户端消息
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                # 处理客户端发送的订阅请求等
                if message.get("type") == "subscribe":
                    await websocket.send_text(json.dumps({
                        "type": "subscription",
                        "message": "订阅成功",
                        "data": message.get("channels", [])
                    }))
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "无效的JSON格式"
                }))
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("WebSocket连接断开")


# === 启动函数 ===

def start_vnpy_core_service():
    """启动VnPy核心服务"""
    logger.info("启动VnPy核心服务 - 端口: 8006")
    from config.app_config import get_app_config
    settings = get_app_config()
    service_config = settings.get_service_config("vnpy_core")
    
    # 直接传递app对象而不是字符串路径，避免multiprocessing中的导入问题
    uvicorn.run(
        app,  # 直接使用app对象
        host=settings.service_host,
        port=service_config["port"],
        reload=False,
        log_config=None,  # 使用自定义日志配置
        access_log=False  # 禁用访问日志避免重复
    )


if __name__ == "__main__":
    start_vnpy_core_service()
