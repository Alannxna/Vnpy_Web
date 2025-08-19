"""
策略管理服务模块
负责CTA策略的加载、运行、监控和管理
"""

import asyncio
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
import json
import time

from vnpy_ctastrategy import CtaEngine, CtaTemplate
from vnpy_ctastrategy.engine import EVENT_CTA_LOG, EVENT_CTA_STRATEGY, EVENT_CTA_STOPORDER
from vnpy.trader.constant import Interval
from vnpy.trader.object import HistoryRequest
from vnpy.event import Event

from ..trading.vnpy_service import get_vnpy_service, VnPyService
from config.app_config import get_app_config
from src.core.logging import get_logger

settings = get_app_config()
logger = get_logger("strategy_service")


class StrategyStatus(Enum):
    """策略状态枚举"""
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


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


class StrategyService:
    """策略管理服务核心类"""
    
    def __init__(self, vnpy_service: VnPyService):
        """初始化策略服务"""
        self.vnpy_service = vnpy_service
        self.cta_engine: Optional[CtaEngine] = None
        
        # 策略信息缓存
        self.strategy_info_cache: Dict[str, StrategyInfo] = {}
        self.strategy_logs: List[StrategyLog] = []
        
        # 事件处理器
        self.event_handlers: Dict[str, List[Callable]] = {}
        
        # 运行状态
        self._initialized = False
        
        logger.info("策略服务初始化完成")
    
    def initialize(self) -> bool:
        """初始化CTA引擎"""
        try:
            if self._initialized:
                logger.warning("策略引擎已初始化")
                return True
                
            if not self.vnpy_service.main_engine:
                logger.error("VnPy主引擎未启动")
                return False
            
            # 初始化CTA引擎
            self.cta_engine = self.vnpy_service.main_engine.add_app(CtaEngine)
            
            # 注册CTA事件处理器
            self._register_cta_events()
            
            self._initialized = True
            logger.info("✅ CTA策略引擎初始化成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ CTA策略引擎初始化失败: {e}")
            return False
    
    def _register_cta_events(self):
        """注册CTA事件处理器"""
        if not self.vnpy_service.event_engine or not self.cta_engine:
            return
            
        # 注册CTA相关事件
        event_handlers = {
            EVENT_CTA_LOG: self._on_cta_log_event,
            EVENT_CTA_STRATEGY: self._on_cta_strategy_event,
            EVENT_CTA_STOPORDER: self._on_cta_stoporder_event,
        }
        
        for event_type, handler in event_handlers.items():
            self.vnpy_service.event_engine.register(event_type, handler)
            logger.debug(f"注册CTA事件处理器: {event_type}")
        
        logger.info("✅ CTA事件处理器注册完成")
    
    def _on_cta_log_event(self, event: Event):
        """处理CTA日志事件"""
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
        log_msg = f"[{strategy_log.strategy_name}] {strategy_log.msg}"
        if strategy_log.level == "info":
            logger.info(log_msg)
        elif strategy_log.level == "warning":
            logger.warning(log_msg)
        elif strategy_log.level == "error":
            logger.error(log_msg)
        else:
            logger.debug(log_msg)
        
        # 推送异步事件
        asyncio.create_task(self._push_strategy_event("strategy_log", asdict(strategy_log)))
    
    def _on_cta_strategy_event(self, event: Event):
        """处理CTA策略状态事件"""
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
        asyncio.create_task(self._push_strategy_event("strategy_status", asdict(strategy_info)))
    
    def _on_cta_stoporder_event(self, event: Event):
        """处理CTA停止单事件"""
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
        asyncio.create_task(self._push_strategy_event("stop_order", stop_order_info))
    
    async def _push_strategy_event(self, event_type: str, data: Dict[str, Any]):
        """推送策略异步事件"""
        try:
            # 调用注册的事件处理器
            if event_type in self.event_handlers:
                for handler in self.event_handlers[event_type]:
                    try:
                        if asyncio.iscoroutinefunction(handler):
                            await handler(data)
                        else:
                            handler(data)
                    except Exception as e:
                        logger.error(f"策略事件处理器错误 [{event_type}]: {e}")
                        
        except Exception as e:
            logger.error(f"推送策略事件失败 [{event_type}]: {e}")
    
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
            
            # TODO: 添加更详细的绩效统计（收益率、最大回撤、夏普比率等）
            # 这需要跟踪历史交易记录和净值曲线
            
            return performance
            
        except Exception as e:
            logger.error(f"❌ 获取策略绩效失败 [{strategy_name}]: {e}")
            return {}
    
    def register_event_handler(self, event_type: str, handler: Callable):
        """注册策略事件处理器"""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)
        logger.info(f"注册策略事件处理器: {event_type}")
    
    def unregister_event_handler(self, event_type: str, handler: Callable):
        """取消注册策略事件处理器"""
        if event_type in self.event_handlers:
            self.event_handlers[event_type].remove(handler)
            logger.info(f"取消注册策略事件处理器: {event_type}")
    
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
                "cta_engine_initialized": self._initialized,
                "total_logs": len(self.strategy_logs),
                "vnpy_service_status": self.vnpy_service.get_status()
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ 获取策略统计信息失败: {e}")
            return {}
    
    def get_vnpy_status(self) -> str:
        """获取VnPy服务状态"""
        try:
            return self.vnpy_service.get_status()
        except Exception as e:
            logger.error(f"❌ 获取VnPy服务状态失败: {e}")
            return "unknown"
    
    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """获取账户信息"""
        try:
            if not self.vnpy_service or not self.vnpy_service.main_engine:
                return None
                
            # 从VnPy服务的账户缓存获取信息
            account_cache = self.vnpy_service.account_cache
            if not account_cache:
                return {"accounts": [], "total_balance": 0, "available": 0}
                
            total_balance = 0
            total_available = 0
            accounts = []
            
            for account_id, account_data in account_cache.items():
                account_info = {
                    "account_id": account_id,
                    "balance": account_data.get("balance", 0),
                    "available": account_data.get("available", 0),
                    "frozen": account_data.get("frozen", 0),
                    "gateway": account_data.get("gateway_name", "unknown")
                }
                accounts.append(account_info)
                total_balance += account_info["balance"]
                total_available += account_info["available"]
            
            return {
                "accounts": accounts,
                "total_balance": round(total_balance, 2),
                "total_available": round(total_available, 2),
                "account_count": len(accounts)
            }
            
        except Exception as e:
            logger.error(f"❌ 获取账户信息失败: {e}")
            return None


# === 全局服务实例 ===
strategy_service = StrategyService(get_vnpy_service())


# === 便捷函数 ===
def get_strategy_service() -> StrategyService:
    """获取策略服务实例"""
    return strategy_service


async def initialize_strategy_service() -> bool:
    """初始化策略服务"""
    return strategy_service.initialize()
