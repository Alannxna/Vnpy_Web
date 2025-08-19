"""
VnPy交易引擎服务模块
负责VnPy引擎的初始化、管理、事件处理和策略管理
集成Redis消息队列支持
"""

import asyncio
from typing import Dict, List, Optional, Any, Callable
from threading import Thread
from dataclasses import dataclass, asdict
from enum import Enum
import time
import json
from pathlib import Path

from vnpy.event import EventEngine, Event
from vnpy.trader.engine import MainEngine
from vnpy.trader.constant import Exchange, Product, OrderType, Direction, Offset, Status, Interval
from vnpy.trader.object import (
    TickData, BarData, OrderData, TradeData, PositionData, 
    AccountData, ContractData, LogData, SubscribeRequest, 
    OrderRequest, CancelRequest, HistoryRequest
)
from vnpy.trader.utility import load_json, save_json

# 策略相关导入
from vnpy_ctastrategy import CtaEngine, CtaTemplate
from vnpy_ctastrategy.engine import EVENT_CTA_LOG, EVENT_CTA_STRATEGY, EVENT_CTA_STOPORDER

# Redis消息队列相关
try:
    import redis
    import redis.asyncio as aioredis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

from config.app_config import get_app_config
from src.core.logging import get_logger

settings = get_app_config()
logger = get_logger("vnpy_service")


class VnPyServiceStatus(Enum):
    """VnPy服务状态"""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"


class StrategyStatus(Enum):
    """策略状态枚举"""
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


@dataclass
class MarketData:
    """行情数据结构"""
    symbol: str
    exchange: str
    datetime: str
    last_price: float
    volume: int
    open_price: float
    high_price: float
    low_price: float
    pre_close: float
    ask_price_1: float = 0
    ask_volume_1: int = 0
    bid_price_1: float = 0
    bid_volume_1: int = 0


@dataclass  
class OrderInfo:
    """订单信息结构"""
    orderid: str
    symbol: str
    exchange: str
    direction: str
    offset: str
    price: float
    volume: int
    status: str
    datetime: str
    gateway_name: str


@dataclass
class StrategyInfo:
    """策略信息数据结构"""
    strategy_name: str
    class_name: str
    symbol: str
    exchange: str
    status: str
    pos: int = 0
    pnl: float = 0.0
    parameters: Dict[str, Any] = None
    variables: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
        if self.variables is None:
            self.variables = {}


@dataclass
class StrategyLog:
    """策略日志数据结构"""
    strategy_name: str
    msg: str
    level: str
    datetime: str


class VnPyService:
    """VnPy交易服务核心类（集成策略管理）"""
    
    def __init__(self):
        """初始化VnPy服务"""
        self.status = VnPyServiceStatus.STOPPED
        self.event_engine: Optional[EventEngine] = None
        self.main_engine: Optional[MainEngine] = None
        
        # CTA策略引擎
        self.cta_engine: Optional[CtaEngine] = None
        self._strategy_initialized = False
        
        # 异步事件队列
        self.async_event_queue = asyncio.Queue()
        
        # 事件处理器映射
        self.event_handlers: Dict[str, List[Callable]] = {}
        
        # Redis消息队列
        self._redis_client: Optional[aioredis.Redis] = None
        self._redis_enabled = False
        
        # 数据缓存
        self.market_data_cache: Dict[str, MarketData] = {}
        self.order_cache: Dict[str, OrderInfo] = {}
        self.position_cache: Dict[str, Dict] = {}
        self.account_cache: Dict[str, Dict] = {}
        self.contract_cache: Dict[str, Dict] = {}
        
        # 策略管理缓存
        self.strategy_info_cache: Dict[str, StrategyInfo] = {}
        self.strategy_logs: List[StrategyLog] = []
        
        # 运行状态
        self._running = False
        self._event_thread: Optional[Thread] = None
        self._event_handlers: Dict[str, Any] = {}  # 跟踪已注册的事件处理器
        
        # 初始化统一数据缓存系统（在所有cache定义完成后）
        self._init_data_cache()
        
        # 初始化Redis连接
        self._init_redis()
        
        logger.info("VnPy集成服务初始化完成（包含策略管理和消息队列）")
    
    def _init_data_cache(self):
        """初始化统一数据缓存系统"""
        self._data_cache = {
            "ticks": self.market_data_cache,  # 修正：使用market_data_cache而不是tick_cache
            "orders": self.order_cache,
            "positions": self.position_cache,
            "accounts": self.account_cache,
            "contracts": self.contract_cache,
            "stats": {
                "total_ticks": 0,
                "total_orders": 0,
                "total_trades": 0,
                "last_update": None
            }
        }
    
    def _init_redis(self):
        """初始化Redis连接"""
        try:
            if not REDIS_AVAILABLE:
                logger.info("Redis未安装，跳过消息队列初始化")
                return
            
            # 从配置获取Redis连接参数
            redis_config = getattr(settings, 'redis_config', {})
            redis_host = redis_config.get('host', 'localhost')
            redis_port = redis_config.get('port', 6379)
            redis_db = redis_config.get('db', 0)
            redis_password = redis_config.get('password', None)
            
            # 创建Redis连接（异步）
            self._redis_client = aioredis.from_url(
                f"redis://{redis_host}:{redis_port}/{redis_db}",
                password=redis_password,
                decode_responses=True
            )
            
            self._redis_enabled = True
            logger.info(f"✅ Redis消息队列初始化成功 - {redis_host}:{redis_port}")
            
        except Exception as e:
            logger.warning(f"⚠️ Redis消息队列初始化失败: {e}")
            self._redis_enabled = False
    
    async def _publish_redis_event(self, channel: str, event_data: Dict[str, Any]):
        """发布Redis事件消息"""
        try:
            if not self._redis_enabled or not self._redis_client:
                return
            
            message = {
                "timestamp": time.time(),
                "data": event_data
            }
            
            await self._redis_client.publish(channel, json.dumps(message))
            logger.debug(f"发布Redis消息 [{channel}]: {event_data.get('type', 'unknown')}")
            
        except Exception as e:
            logger.error(f"发布Redis消息失败 [{channel}]: {e}")
    
    async def _subscribe_redis_events(self, channels: List[str]):
        """订阅Redis事件消息"""
        try:
            if not self._redis_enabled or not self._redis_client:
                return
            
            pubsub = self._redis_client.pubsub()
            for channel in channels:
                await pubsub.subscribe(channel)
            
            logger.info(f"订阅Redis频道: {channels}")
            
            async for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        data = json.loads(message["data"])
                        await self._handle_redis_message(message["channel"], data)
                    except Exception as e:
                        logger.error(f"处理Redis消息失败: {e}")
                        
        except Exception as e:
            logger.error(f"订阅Redis事件失败: {e}")
    
    async def _handle_redis_message(self, channel: str, message_data: Dict[str, Any]):
        """处理Redis消息"""
        try:
            event_data = message_data.get("data", {})
            event_type = event_data.get("type")
            
            # 根据频道和事件类型处理消息
            logger.debug(f"处理Redis消息 [{channel}]: {event_type}")
            
            # 可以在这里添加具体的消息处理逻辑
            # 例如：策略控制命令、系统配置更新等
            
        except Exception as e:
            logger.error(f"处理Redis消息失败 [{channel}]: {e}")
    
    def start(self) -> bool:
        """启动VnPy引擎（包含CTA策略引擎）"""
        try:
            if self.status == VnPyServiceStatus.RUNNING:
                logger.warning("VnPy服务已在运行")
                return True
                
            self.status = VnPyServiceStatus.STARTING
            logger.info("正在启动VnPy集成引擎...")
            
            # 确保完全清理旧资源
            self._cleanup_resources()
            
            # 创建新的事件引擎（每次都创建全新实例）
            self.event_engine = EventEngine()
            
            # 创建主引擎
            self.main_engine = MainEngine(self.event_engine)
            
            # 初始化CTA策略引擎
            self._initialize_cta_engine()
            
            # 注册事件处理器（包含策略事件）
            self._register_event_handlers()
            
            # 启动引擎
            self._running = True
            
            # 启动异步事件处理线程
            self._start_event_thread()
            
            # 注意：MainEngine创建时会自动管理EventEngine的启动
            # 因此我们不需要手动调用event_engine.start()
            # 避免"threads can only be started once"错误
            
            # 加载引擎配置
            self._load_engine_config()
            
            self.status = VnPyServiceStatus.RUNNING
            logger.info("✅ VnPy集成引擎启动成功（包含策略管理）")
            return True
            
        except Exception as e:
            logger.error(f"❌ VnPy集成引擎启动失败: {e}")
            self.status = VnPyServiceStatus.ERROR
            # 启动失败时清理资源
            self._cleanup_resources()
            return False
    
    def stop(self) -> bool:
        """停止VnPy引擎"""
        try:
            if self.status == VnPyServiceStatus.STOPPED:
                logger.info("VnPy服务已停止")
                return True
                
            self.status = VnPyServiceStatus.STOPPING
            logger.info("正在停止VnPy引擎...")
            
            # 使用统一的资源清理方法
            self._cleanup_resources()
            
            self.status = VnPyServiceStatus.STOPPED
            logger.info("✅ VnPy引擎停止成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ VnPy引擎停止失败: {e}")
            self.status = VnPyServiceStatus.ERROR
            return False
    
    def _initialize_cta_engine(self):
        """初始化CTA策略引擎"""
        try:
            if not self.main_engine:
                logger.error("主引擎未初始化，无法创建CTA引擎")
                return False
            
            # 添加CTA策略应用 - 使用正确的方法
            from vnpy_ctastrategy import CtaStrategyApp
            self.cta_engine = self.main_engine.add_app(CtaStrategyApp)
            self._strategy_initialized = True
            
            logger.info("✅ CTA策略引擎初始化成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ CTA策略引擎初始化失败: {e}")
            self._strategy_initialized = False
            return False
    
    def _register_event_handlers(self):
        """注册VnPy事件处理器（包含策略事件）"""
        if not self.event_engine:
            return
            
        # 注册核心事件处理器
        handlers = {
            "eLog": self._on_log_event,
            "eTick": self._on_tick_event, 
            "eTrade": self._on_trade_event,
            "eOrder": self._on_order_event,
            "ePosition": self._on_position_event,
            "eAccount": self._on_account_event,
            "eContract": self._on_contract_event,
        }
        
        # 注册CTA策略事件处理器
        if self._strategy_initialized:
            cta_handlers = {
                EVENT_CTA_LOG: self._on_cta_log_event,
                EVENT_CTA_STRATEGY: self._on_cta_strategy_event,
                EVENT_CTA_STOPORDER: self._on_cta_stoporder_event,
            }
            handlers.update(cta_handlers)
        
        # 清空旧的处理器记录
        self._event_handlers.clear()
        
        for event_type, handler in handlers.items():
            self.event_engine.register(event_type, handler)
            self._event_handlers[event_type] = handler  # 记录已注册的处理器
            logger.debug(f"注册事件处理器: {event_type}")
        
        logger.info(f"✅ VnPy事件处理器注册完成（共{len(handlers)}个处理器）")
    
    def _on_log_event(self, event: Event):
        """处理日志事件"""
        log_data: LogData = event.data
        log_level = log_data.level.lower()
        message = f"[{log_data.gateway_name}] {log_data.msg}"
        
        if log_level == "info":
            logger.info(message)
        elif log_level == "warning":
            logger.warning(message)
        elif log_level == "error":
            logger.error(message)
        else:
            logger.debug(message)
        
        # 推送到异步队列
        asyncio.create_task(self._push_async_event({
            "type": "log",
            "data": {
                "level": log_level,
                "message": message,
                "gateway": log_data.gateway_name,
                "datetime": log_data.time.strftime("%Y-%m-%d %H:%M:%S")
            }
        }))
    
    def _on_tick_event(self, event: Event):
        """处理行情tick事件"""
        tick_data: TickData = event.data
        
        # 缓存行情数据
        market_data = MarketData(
            symbol=tick_data.symbol,
            exchange=tick_data.exchange.value,
            datetime=tick_data.datetime.strftime("%Y-%m-%d %H:%M:%S"),
            last_price=tick_data.last_price,
            volume=tick_data.volume,
            open_price=tick_data.open_price,
            high_price=tick_data.high_price,
            low_price=tick_data.low_price,
            pre_close=tick_data.pre_close,
            ask_price_1=tick_data.ask_price_1,
            ask_volume_1=tick_data.ask_volume_1,
            bid_price_1=tick_data.bid_price_1,
            bid_volume_1=tick_data.bid_volume_1
        )
        
        cache_key = f"{tick_data.symbol}.{tick_data.exchange.value}"
        self.market_data_cache[cache_key] = market_data
        
        # 推送到异步队列
        asyncio.create_task(self._push_async_event({
            "type": "tick",
            "data": market_data.__dict__
        }))
    
    def _on_trade_event(self, event: Event):
        """处理成交事件"""
        trade_data: TradeData = event.data
        
        trade_info = {
            "tradeid": trade_data.tradeid,
            "orderid": trade_data.orderid,
            "symbol": trade_data.symbol,
            "exchange": trade_data.exchange.value,
            "direction": trade_data.direction.value,
            "offset": trade_data.offset.value,
            "price": trade_data.price,
            "volume": trade_data.volume,
            "datetime": trade_data.datetime.strftime("%Y-%m-%d %H:%M:%S"),
            "gateway_name": trade_data.gateway_name
        }
        
        logger.info(f"🎯 交易成交: {trade_info}")
        
        # 推送到异步队列
        asyncio.create_task(self._push_async_event({
            "type": "trade",
            "data": trade_info
        }))
    
    def _on_order_event(self, event: Event):
        """处理订单事件"""
        order_data: OrderData = event.data
        
        order_info = OrderInfo(
            orderid=order_data.orderid,
            symbol=order_data.symbol,
            exchange=order_data.exchange.value,
            direction=order_data.direction.value,
            offset=order_data.offset.value,
            price=order_data.price,
            volume=order_data.volume,
            status=order_data.status.value,
            datetime=order_data.datetime.strftime("%Y-%m-%d %H:%M:%S"),
            gateway_name=order_data.gateway_name
        )
        
        # 缓存订单信息
        self.order_cache[order_data.orderid] = order_info
        
        logger.info(f"📋 订单更新: {order_info.orderid} - {order_info.status}")
        
        # 推送到异步队列
        asyncio.create_task(self._push_async_event({
            "type": "order", 
            "data": order_info.__dict__
        }))
    
    def _on_position_event(self, event: Event):
        """处理持仓事件"""
        position_data: PositionData = event.data
        
        position_info = {
            "symbol": position_data.symbol,
            "exchange": position_data.exchange.value,
            "direction": position_data.direction.value,
            "volume": position_data.volume,
            "frozen": position_data.frozen,
            "price": position_data.price,
            "pnl": position_data.pnl,
            "yd_volume": position_data.yd_volume,
            "gateway_name": position_data.gateway_name
        }
        
        # 缓存持仓信息
        cache_key = f"{position_data.symbol}.{position_data.exchange.value}.{position_data.direction.value}"
        self.position_cache[cache_key] = position_info
        
        # 推送到异步队列
        asyncio.create_task(self._push_async_event({
            "type": "position",
            "data": position_info
        }))
    
    def _on_account_event(self, event: Event):
        """处理账户事件"""
        account_data: AccountData = event.data
        
        account_info = {
            "accountid": account_data.accountid,
            "balance": account_data.balance,
            "frozen": account_data.frozen,
            "available": account_data.available,
            "gateway_name": account_data.gateway_name
        }
        
        # 缓存账户信息
        self.account_cache[account_data.accountid] = account_info
        
        # 推送到异步队列
        asyncio.create_task(self._push_async_event({
            "type": "account",
            "data": account_info
        }))
    
    def _on_contract_event(self, event: Event):
        """处理合约事件"""
        contract_data: ContractData = event.data
        
        contract_info = {
            "symbol": contract_data.symbol,
            "exchange": contract_data.exchange.value,
            "name": contract_data.name,
            "product": contract_data.product.value,
            "size": contract_data.size,
            "pricetick": contract_data.pricetick,
            "min_volume": contract_data.min_volume,
            "stop_supported": contract_data.stop_supported,
            "net_position": contract_data.net_position,
            "history_data": contract_data.history_data,
            "gateway_name": contract_data.gateway_name
        }
        
        # 缓存合约信息
        cache_key = f"{contract_data.symbol}.{contract_data.exchange.value}"
        self.contract_cache[cache_key] = contract_info
    
    def _on_cta_log_event(self, event: Event):
        """处理CTA日志事件"""
        try:
            log_data = event.data
            strategy_log = StrategyLog(
                strategy_name=getattr(log_data, 'strategy_name', 'SYSTEM'),
                msg=log_data.msg,
                level=log_data.level.lower(),
                datetime=log_data.time.strftime("%Y-%m-%d %H:%M:%S")
            )
            
            # 缓存日志（保留最近1000条）
            self.strategy_logs.append(strategy_log)
            if len(self.strategy_logs) > 1000:
                self.strategy_logs.pop(0)
            
            # 记录到系统日志
            log_msg = f"[策略:{strategy_log.strategy_name}] {strategy_log.msg}"
            if strategy_log.level == "info":
                logger.info(log_msg)
            elif strategy_log.level == "warning":
                logger.warning(log_msg)
            elif strategy_log.level == "error":
                logger.error(log_msg)
            else:
                logger.debug(log_msg)
            
            # 推送异步事件
            asyncio.create_task(self._push_async_event({
                "type": "strategy_log", 
                "data": asdict(strategy_log)
            }))
            
        except Exception as e:
            logger.error(f"处理CTA日志事件失败: {e}")
    
    def _on_cta_strategy_event(self, event: Event):
        """处理CTA策略状态事件"""
        try:
            strategy_data = event.data
            strategy_name = strategy_data.strategy_name
            
            # 更新策略信息缓存
            strategy_info = StrategyInfo(
                strategy_name=strategy_name,
                class_name=strategy_data.class_name,
                symbol=strategy_data.vt_symbol.split('.')[0],
                exchange=strategy_data.vt_symbol.split('.')[1],
                status=strategy_data.inited and "running" or "stopped",
                pos=getattr(strategy_data, 'pos', 0),
                pnl=getattr(strategy_data, 'pnl', 0.0),
                parameters=strategy_data.parameters.copy(),
                variables=strategy_data.variables.copy()
            )
            
            self.strategy_info_cache[strategy_name] = strategy_info
            
            logger.debug(f"策略状态更新: {strategy_name} - {strategy_info.status}")
            
            # 推送异步事件
            asyncio.create_task(self._push_async_event({
                "type": "strategy_status", 
                "data": asdict(strategy_info)
            }))
            
        except Exception as e:
            logger.error(f"处理CTA策略事件失败: {e}")
    
    def _on_cta_stoporder_event(self, event: Event):
        """处理CTA停止单事件"""
        try:
            stop_order_data = event.data
            
            stop_order_info = {
                "stop_orderid": stop_order_data.stop_orderid,
                "strategy_name": stop_order_data.strategy_name,
                "vt_symbol": stop_order_data.vt_symbol,
                "direction": stop_order_data.direction.value,
                "offset": stop_order_data.offset.value,
                "price": stop_order_data.price,
                "volume": stop_order_data.volume,
                "status": stop_order_data.status.value
            }
            
            logger.info(f"📋 停止单状态: {stop_order_info}")
            
            # 推送异步事件
            asyncio.create_task(self._push_async_event({
                "type": "stop_order", 
                "data": stop_order_info
            }))
            
        except Exception as e:
            logger.error(f"处理CTA停止单事件失败: {e}")
    
    async def _push_async_event(self, event_data: Dict[str, Any]):
        """推送异步事件（包含Redis消息队列）"""
        try:
            # 推送到本地异步队列
            await self.async_event_queue.put(event_data)
            
            # 推送到Redis消息队列
            if self._redis_enabled:
                event_type = event_data.get("type", "unknown")
                channel = f"vnpy:{event_type}"
                asyncio.create_task(self._publish_redis_event(channel, event_data))
                
        except Exception as e:
            logger.error(f"推送异步事件失败: {e}")
    
    def _start_event_thread(self):
        """启动事件处理线程"""
        try:
            # 确保旧线程已完全停止
            if self._event_thread and self._event_thread.is_alive():
                logger.debug("等待旧事件线程停止...")
                old_running = self._running
                self._running = False  # 通知线程停止
                self._event_thread.join(timeout=2)
                self._running = old_running  # 恢复运行状态
                
                if self._event_thread.is_alive():
                    logger.warning("旧事件线程未能在时间内停止")
            
            # 创建新的事件队列（在新线程启动前）
            import asyncio
            self.async_event_queue = asyncio.Queue()
            
            # 创建并启动新线程
            self._event_thread = Thread(target=self._event_thread_worker, daemon=True)
            self._event_thread.start()
            logger.info("异步事件处理线程已启动")
            
        except Exception as e:
            logger.error(f"启动事件线程失败: {e}")
            raise
    
    def _event_thread_worker(self):
        """事件处理线程工作函数"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def process_events():
            while self._running:
                try:
                    # 等待事件，超时1秒
                    event_data = await asyncio.wait_for(
                        self.async_event_queue.get(), 
                        timeout=1.0
                    )
                    
                    # 处理事件（可以在此添加WebSocket推送等逻辑）
                    await self._handle_async_event(event_data)
                    
                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    logger.error(f"处理异步事件失败: {e}")
        
        try:
            loop.run_until_complete(process_events())
        except Exception as e:
            logger.error(f"事件处理线程异常: {e}")
        finally:
            loop.close()
    
    async def _handle_async_event(self, event_data: Dict[str, Any]):
        """处理异步事件"""
        event_type = event_data.get("type")
        data = event_data.get("data", {})
        
        # 调用注册的异步处理器
        if event_type in self.event_handlers:
            for handler in self.event_handlers[event_type]:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(data)
                    else:
                        handler(data)
                except Exception as e:
                    logger.error(f"异步事件处理器错误 [{event_type}]: {e}")
    
    def _cleanup_resources(self):
        """清理所有资源（包含策略资源）"""
        try:
            # 停止运行标志
            self._running = False
            
            # 停止所有策略
            if self.cta_engine:
                try:
                    self.cta_engine.stop_all_strategies()
                    logger.debug("停止所有CTA策略")
                except Exception:
                    pass
                # 移除CTA引擎引用
                self.cta_engine = None
            
            # 关闭所有网关连接
            if self.main_engine:
                try:
                    for gateway_name in self.main_engine.get_all_gateway_names():
                        self.main_engine.close_gateway(gateway_name)
                        logger.debug(f"关闭网关: {gateway_name}")
                except Exception:
                    pass
                # 完全移除主引擎引用
                self.main_engine = None
            
            # 停止事件引擎
            if self.event_engine:
                try:
                    self.event_engine.stop()
                    logger.debug("事件引擎已停止")
                    # 给事件引擎时间完全停止
                    import time
                    time.sleep(0.1)
                except Exception:
                    pass
                # 完全移除事件引擎引用
                self.event_engine = None
            
            # 等待事件线程结束
            if self._event_thread and self._event_thread.is_alive():
                try:
                    self._event_thread.join(timeout=3)
                    logger.debug("事件处理线程已停止")
                except Exception:
                    pass
                # 重置线程引用
                self._event_thread = None
            
            # 重新创建异步事件队列
            import asyncio
            self.async_event_queue = asyncio.Queue()
            
            # 清空所有缓存
            self.market_data_cache.clear()
            self.order_cache.clear()
            self.position_cache.clear()
            self.account_cache.clear()
            self.contract_cache.clear()
            
            # 清空策略相关缓存
            self.strategy_info_cache.clear()
            self.strategy_logs.clear()
            self._strategy_initialized = False
            
            # 关闭Redis连接
            if self._redis_client:
                try:
                    # 同步关闭Redis连接，避免异步警告
                    if hasattr(self._redis_client, 'connection_pool'):
                        # 直接关闭连接池
                        self._redis_client.connection_pool.disconnect()
                    logger.debug("Redis连接已关闭")
                except Exception:
                    pass
                finally:
                    self._redis_client = None
                    self._redis_enabled = False
            
            logger.debug("资源清理完成（包含策略资源和Redis连接）")
            
        except Exception as e:
            logger.debug(f"清理资源时出现异常: {e}")

    def _load_engine_config(self):
        """加载引擎配置"""
        try:
            # 从配置文件加载VnPy引擎设置
            config_path = Path(settings.vnpy_data_path) / "vt_setting.json"
            if config_path.exists():
                config_data = load_json(str(config_path))
                logger.info(f"加载VnPy配置: {len(config_data)}项设置")
            else:
                logger.info("未找到VnPy配置文件，使用默认配置")
                
        except Exception as e:
            logger.error(f"加载VnPy配置失败: {e}")
    
    # === 公共API接口 ===
    
    def get_status(self) -> str:
        """获取服务状态"""
        return self.status.value
    
    def get_gateways(self) -> List[str]:
        """获取所有网关名称"""
        if not self.main_engine:
            return []
        return self.main_engine.get_all_gateway_names()
    
    def connect_gateway(self, gateway_name: str, setting: Dict[str, Any]) -> bool:
        """连接网关"""
        try:
            if not self.main_engine:
                logger.error("主引擎未初始化")
                return False
                
            self.main_engine.connect_gateway(setting, gateway_name)
            logger.info(f"🔗 连接网关: {gateway_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 连接网关失败 [{gateway_name}]: {e}")
            return False
    
    def disconnect_gateway(self, gateway_name: str) -> bool:
        """断开网关连接"""
        try:
            if not self.main_engine:
                return False
                
            self.main_engine.close_gateway(gateway_name)
            logger.info(f"🔗 断开网关: {gateway_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 断开网关失败 [{gateway_name}]: {e}")
            return False
    
    def subscribe_market_data(self, symbol: str, exchange: Exchange) -> bool:
        """订阅行情数据"""
        try:
            if not self.main_engine:
                return False
                
            req = SubscribeRequest(
                symbol=symbol,
                exchange=exchange
            )
            self.main_engine.subscribe(req, gateway_name="")
            logger.info(f"📊 订阅行情: {symbol}.{exchange.value}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 订阅行情失败 [{symbol}]: {e}")
            return False
    
    def send_order(self, 
                   symbol: str, 
                   exchange: Exchange,
                   direction: Direction,
                   offset: Offset,
                   price: float,
                   volume: int,
                   order_type: OrderType = OrderType.LIMIT,
                   gateway_name: str = "") -> Optional[str]:
        """发送委托"""
        try:
            if not self.main_engine:
                return None
                
            req = OrderRequest(
                symbol=symbol,
                exchange=exchange,
                direction=direction,
                type=order_type,
                volume=volume,
                price=price,
                offset=offset
            )
            
            order_id = self.main_engine.send_order(req, gateway_name)
            logger.info(f"📋 发送订单: {order_id} [{symbol} {direction.value} {volume}@{price}]")
            return order_id
            
        except Exception as e:
            logger.error(f"❌ 发送订单失败: {e}")
            return None
    
    def cancel_order(self, orderid: str, gateway_name: str = "") -> bool:
        """撤销委托"""
        try:
            if not self.main_engine:
                return False
                
            # 从缓存中获取订单信息
            if orderid not in self.order_cache:
                logger.error(f"订单不存在: {orderid}")
                return False
                
            order_info = self.order_cache[orderid]
            req = CancelRequest(
                orderid=orderid,
                symbol=order_info.symbol,
                exchange=Exchange(order_info.exchange)
            )
            
            self.main_engine.cancel_order(req, gateway_name)
            logger.info(f"🚫 撤销订单: {orderid}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 撤销订单失败 [{orderid}]: {e}")
            return False
    
    def get_market_data(self, symbol: str, exchange: str) -> Optional[MarketData]:
        """获取行情数据"""
        cache_key = f"{symbol}.{exchange}"
        return self.market_data_cache.get(cache_key)
    
    def get_all_market_data(self) -> Dict[str, MarketData]:
        """获取所有行情数据"""
        return self.market_data_cache.copy()
    
    def get_orders(self) -> List[OrderInfo]:
        """获取所有订单"""
        return list(self.order_cache.values())
    
    def get_positions(self) -> List[Dict[str, Any]]:
        """获取所有持仓"""
        return list(self.position_cache.values())
    
    def get_accounts(self) -> List[Dict[str, Any]]:
        """获取所有账户"""
        return list(self.account_cache.values())
    
    def get_contracts(self) -> List[Dict[str, Any]]:
        """获取所有合约"""
        return list(self.contract_cache.values())
    
    def register_event_handler(self, event_type: str, handler: Callable):
        """注册异步事件处理器"""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)
        logger.info(f"注册异步事件处理器: {event_type}")
    
    def unregister_event_handler(self, event_type: str, handler: Callable):
        """取消注册异步事件处理器"""
        if event_type in self.event_handlers:
            self.event_handlers[event_type].remove(handler)
            logger.info(f"取消注册异步事件处理器: {event_type}")
    
    # === 策略管理API ===
    
    def get_strategy_class_names(self) -> List[str]:
        """获取所有可用策略类名"""
        if not self.cta_engine:
            return []
        return list(self.cta_engine.classes.keys())
    
    def get_strategy_info(self, strategy_name: str) -> Optional[StrategyInfo]:
        """获取策略信息"""
        return self.strategy_info_cache.get(strategy_name)
    
    def get_all_strategies(self) -> List[StrategyInfo]:
        """获取所有策略信息"""
        return list(self.strategy_info_cache.values())
    
    def add_strategy(self, 
                     class_name: str,
                     strategy_name: str,
                     vt_symbol: str,
                     setting: Dict[str, Any]) -> bool:
        """添加策略"""
        try:
            if not self.cta_engine:
                logger.error("CTA引擎未初始化")
                return False
            
            self.cta_engine.add_strategy(class_name, strategy_name, vt_symbol, setting)
            logger.info(f"✅ 添加策略: {strategy_name} [{class_name}] - {vt_symbol}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 添加策略失败 [{strategy_name}]: {e}")
            return False
    
    def init_strategy(self, strategy_name: str) -> bool:
        """初始化策略"""
        try:
            if not self.cta_engine:
                return False
                
            self.cta_engine.init_strategy(strategy_name)
            logger.info(f"🔧 初始化策略: {strategy_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 初始化策略失败 [{strategy_name}]: {e}")
            return False
    
    def start_strategy(self, strategy_name: str) -> bool:
        """启动策略"""
        try:
            if not self.cta_engine:
                return False
                
            self.cta_engine.start_strategy(strategy_name)
            logger.info(f"🚀 启动策略: {strategy_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 启动策略失败 [{strategy_name}]: {e}")
            return False
    
    def stop_strategy(self, strategy_name: str) -> bool:
        """停止策略"""
        try:
            if not self.cta_engine:
                return False
                
            self.cta_engine.stop_strategy(strategy_name)
            logger.info(f"⏹️ 停止策略: {strategy_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 停止策略失败 [{strategy_name}]: {e}")
            return False
    
    def remove_strategy(self, strategy_name: str) -> bool:
        """移除策略"""
        try:
            if not self.cta_engine:
                return False
                
            self.cta_engine.remove_strategy(strategy_name)
            
            # 从缓存中移除
            if strategy_name in self.strategy_info_cache:
                del self.strategy_info_cache[strategy_name]
            
            logger.info(f"🗑️ 移除策略: {strategy_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 移除策略失败 [{strategy_name}]: {e}")
            return False
    
    def edit_strategy(self, strategy_name: str, setting: Dict[str, Any]) -> bool:
        """编辑策略参数"""
        try:
            if not self.cta_engine:
                return False
                
            self.cta_engine.edit_strategy(strategy_name, setting)
            logger.info(f"✏️ 编辑策略参数: {strategy_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 编辑策略失败 [{strategy_name}]: {e}")
            return False
    
    def init_all_strategies(self) -> bool:
        """初始化所有策略"""
        try:
            if not self.cta_engine:
                return False
                
            self.cta_engine.init_all_strategies()
            logger.info("🔧 初始化所有策略")
            return True
            
        except Exception as e:
            logger.error(f"❌ 初始化所有策略失败: {e}")
            return False
    
    def start_all_strategies(self) -> bool:
        """启动所有策略"""
        try:
            if not self.cta_engine:
                return False
                
            self.cta_engine.start_all_strategies()
            logger.info("🚀 启动所有策略")
            return True
            
        except Exception as e:
            logger.error(f"❌ 启动所有策略失败: {e}")
            return False
    
    def stop_all_strategies(self) -> bool:
        """停止所有策略"""
        try:
            if not self.cta_engine:
                return False
                
            self.cta_engine.stop_all_strategies()
            logger.info("⏹️ 停止所有策略")
            return True
            
        except Exception as e:
            logger.error(f"❌ 停止所有策略失败: {e}")
            return False
    
    def load_strategies_from_file(self, file_path: str) -> bool:
        """从文件加载策略配置"""
        try:
            if not self.cta_engine:
                return False
            
            path = Path(file_path)
            if not path.exists():
                logger.error(f"策略配置文件不存在: {file_path}")
                return False
            
            with open(path, 'r', encoding='utf-8') as f:
                strategies_config = json.load(f)
            
            success_count = 0
            for config in strategies_config:
                try:
                    self.add_strategy(
                        class_name=config["class_name"],
                        strategy_name=config["strategy_name"],
                        vt_symbol=config["vt_symbol"],
                        setting=config.get("setting", {})
                    )
                    success_count += 1
                except Exception as e:
                    logger.error(f"加载策略配置失败 [{config.get('strategy_name', 'Unknown')}]: {e}")
            
            logger.info(f"✅ 从文件加载策略: {success_count}/{len(strategies_config)} 成功")
            return success_count > 0
            
        except Exception as e:
            logger.error(f"❌ 从文件加载策略失败: {e}")
            return False
    
    def save_strategies_to_file(self, file_path: str) -> bool:
        """保存策略配置到文件"""
        try:
            if not self.cta_engine:
                return False
            
            strategies_config = []
            for strategy_info in self.strategy_info_cache.values():
                config = {
                    "class_name": strategy_info.class_name,
                    "strategy_name": strategy_info.strategy_name,
                    "vt_symbol": f"{strategy_info.symbol}.{strategy_info.exchange}",
                    "setting": strategy_info.parameters
                }
                strategies_config.append(config)
            
            path = Path(file_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(strategies_config, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✅ 保存策略配置到文件: {file_path} ({len(strategies_config)}个策略)")
            return True
            
        except Exception as e:
            logger.error(f"❌ 保存策略配置失败: {e}")
            return False
    
    def get_strategy_logs(self, strategy_name: Optional[str] = None, 
                          limit: int = 100) -> List[StrategyLog]:
        """获取策略日志"""
        if strategy_name:
            logs = [log for log in self.strategy_logs if log.strategy_name == strategy_name]
        else:
            logs = self.strategy_logs.copy()
        
        # 返回最新的日志
        return logs[-limit:]
    
    def get_strategy_performance(self, strategy_name: str) -> Dict[str, Any]:
        """获取策略绩效数据"""
        try:
            if not self.cta_engine:
                return {}
            
            strategy_info = self.strategy_info_cache.get(strategy_name)
            if not strategy_info:
                return {}
            
            # 基础绩效数据
            performance = {
                "strategy_name": strategy_name,
                "position": strategy_info.pos,
                "pnl": strategy_info.pnl,
                "status": strategy_info.status,
                "parameters": strategy_info.parameters.copy(),
                "variables": strategy_info.variables.copy()
            }
            
            return performance
            
        except Exception as e:
            logger.error(f"❌ 获取策略绩效失败 [{strategy_name}]: {e}")
            return {}
    
    def get_strategy_stats(self) -> Dict[str, Any]:
        """获取策略统计信息"""
        try:
            total_strategies = len(self.strategy_info_cache)
            running_strategies = len([s for s in self.strategy_info_cache.values() 
                                     if s.status == StrategyStatus.RUNNING.value])
            stopped_strategies = len([s for s in self.strategy_info_cache.values() 
                                     if s.status == StrategyStatus.STOPPED.value])
            error_strategies = len([s for s in self.strategy_info_cache.values() 
                                   if s.status == StrategyStatus.ERROR.value])
            
            total_pnl = sum(s.pnl for s in self.strategy_info_cache.values())
            total_positions = sum(abs(s.pos) for s in self.strategy_info_cache.values())
            
            stats = {
                "total_strategies": total_strategies,
                "running_strategies": running_strategies,
                "stopped_strategies": stopped_strategies,
                "error_strategies": error_strategies,
                "total_pnl": round(total_pnl, 2),
                "total_positions": total_positions,
                "cta_engine_initialized": self._strategy_initialized,
                "total_logs": len(self.strategy_logs),
                "service_status": self.get_status()
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ 获取策略统计信息失败: {e}")
            return {}


# === 全局服务实例 ===
vnpy_service = VnPyService()


# === 便捷函数 ===
async def start_vnpy_service() -> bool:
    """启动VnPy服务"""
    return vnpy_service.start()


async def stop_vnpy_service() -> bool:
    """停止VnPy服务"""
    return vnpy_service.stop()


def get_vnpy_service() -> VnPyService:
    """获取VnPy服务实例"""
    return vnpy_service
