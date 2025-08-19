"""
策略数据服务 (Strategy-Data Service)
===================================

负责功能：
📈 策略引擎管理
📊 数据管理和存储
📋 回测分析
📡 行情订阅管理
🧮 技术指标计算
"""

import asyncio
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import time
from datetime import datetime, timedelta
import uuid
import pandas as pd
import numpy as np

from vnpy_ctastrategy import CtaEngine, CtaTemplate
from vnpy.trader.constant import Interval
from vnpy.trader.object import HistoryRequest, BarData

from ..trading.vnpy_service import get_vnpy_service
from config.app_config import get_app_config
from src.core.logging import get_logger

settings = get_app_config()
logger = get_logger("strategy_data_service")


class ServiceStatus(Enum):
    """服务状态"""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"


class StrategyStatus(Enum):
    """策略状态"""
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


@dataclass
class StrategyInfo:
    """策略信息"""
    strategy_id: str
    strategy_name: str
    class_name: str
    symbol: str
    exchange: str
    status: str
    pos: int = 0
    pnl: float = 0.0
    parameters: Dict[str, Any] = None
    variables: Dict[str, Any] = None
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
        if self.variables is None:
            self.variables = {}


@dataclass
class BacktestResult:
    """回测结果"""
    strategy_name: str
    start_date: str
    end_date: str
    total_pnl: float
    total_return: float
    annual_return: float
    max_drawdown: float
    sharpe_ratio: float
    trade_count: int
    win_rate: float
    created_at: str


@dataclass
class MarketSubscription:
    """行情订阅"""
    subscription_id: str
    symbol: str
    exchange: str
    interval: str
    subscribers: List[str]  # 订阅者列表
    created_at: str
    is_active: bool = True


class StrategyDataService:
    """策略数据服务核心类"""
    
    def __init__(self):
        """初始化策略数据服务"""
        self.status = ServiceStatus.STOPPED
        self.service_id = f"strategy-data-{uuid.uuid4().hex[:8]}"
        
        # 策略管理
        self.strategies_cache: Dict[str, StrategyInfo] = {}
        self.strategy_classes: Dict[str, type] = {}  # 可用策略类
        
        # 数据管理
        self.market_subscriptions: Dict[str, MarketSubscription] = {}
        self.market_data_cache: Dict[str, List[Dict]] = {}  # 历史数据缓存
        self.technical_indicators: Dict[str, Dict] = {}  # 技术指标缓存
        
        # 回测管理
        self.backtest_results: Dict[str, BacktestResult] = {}
        self.backtest_tasks: Dict[str, Dict] = {}  # 运行中的回测任务
        
        # 事件处理器
        self.event_handlers: Dict[str, List[Callable]] = {}
        
        # 统计信息
        self.stats = {
            "total_strategies": 0,
            "active_strategies": 0,
            "paused_strategies": 0,
            "error_strategies": 0,
            "total_subscriptions": 0,
            "active_subscriptions": 0,
            "backtest_count": 0,
            "data_points_cached": 0,
            "indicators_calculated": 0,
            "service_uptime": 0,
            "start_time": None
        }
        
        logger.info(f"策略数据服务初始化完成 - ID: {self.service_id}")
    
    async def start(self) -> bool:
        """启动策略数据服务"""
        try:
            if self.status == ServiceStatus.RUNNING:
                logger.warning("策略数据服务已在运行")
                return True
                
            self.status = ServiceStatus.STARTING
            logger.info("正在启动策略数据服务...")
            
            # 初始化服务组件
            await self._initialize_components()
            
            # 加载策略数据
            await self._load_strategy_data()
            
            # 启动后台任务
            await self._start_background_tasks()
            
            self.status = ServiceStatus.RUNNING
            self.stats["start_time"] = datetime.now()
            logger.info("✅ 策略数据服务启动成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ 策略数据服务启动失败: {e}")
            self.status = ServiceStatus.ERROR
            return False
    
    async def stop(self) -> bool:
        """停止策略数据服务"""
        try:
            if self.status == ServiceStatus.STOPPED:
                logger.info("策略数据服务已停止")
                return True
                
            self.status = ServiceStatus.STOPPING
            logger.info("正在停止策略数据服务...")
            
            # 停止所有策略
            await self._stop_all_strategies()
            
            # 清理订阅
            await self._cleanup_subscriptions()
            
            # 保存数据
            await self._save_strategy_data()
            
            self.status = ServiceStatus.STOPPED
            logger.info("✅ 策略数据服务停止成功")
            return True
            
        except Exception as e:
            logger.error(f"❌ 策略数据服务停止失败: {e}")
            self.status = ServiceStatus.ERROR
            return False
    
    async def _initialize_components(self):
        """初始化服务组件"""
        # 注册默认策略类
        self.strategy_classes = {
            "DualMaStrategy": type("DualMaStrategy", (), {"class_name": "DualMaStrategy"}),
            "BollingerBandStrategy": type("BollingerBandStrategy", (), {"class_name": "BollingerBandStrategy"}),
            "RSIStrategy": type("RSIStrategy", (), {"class_name": "RSIStrategy"})
        }
        
        # 创建示例策略
        demo_strategy = StrategyInfo(
            strategy_id="demo_001",
            strategy_name="Demo双均线策略",
            class_name="DualMaStrategy",
            symbol="rb2501",
            exchange="SHFE",
            status=StrategyStatus.STOPPED.value,
            parameters={"fast_ma": 5, "slow_ma": 20, "volume": 1},
            variables={"fast_ma_value": 0, "slow_ma_value": 0, "signal": 0},
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            updated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        self.strategies_cache["demo_001"] = demo_strategy
        
        # 创建示例订阅
        subscription = MarketSubscription(
            subscription_id="sub_001",
            symbol="rb2501",
            exchange="SHFE",
            interval="1m",
            subscribers=["demo_001"],
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        self.market_subscriptions["sub_001"] = subscription
        
        logger.debug("策略数据组件初始化完成")
    
    async def _load_strategy_data(self):
        """加载策略数据"""
        # TODO: 从数据库加载策略配置和历史数据
        
        # 生成模拟历史数据
        await self._generate_mock_data()
        
        # 更新统计
        self.stats["total_strategies"] = len(self.strategies_cache)
        self.stats["active_strategies"] = len([s for s in self.strategies_cache.values() 
                                             if s.status == StrategyStatus.RUNNING.value])
        self.stats["total_subscriptions"] = len(self.market_subscriptions)
        self.stats["active_subscriptions"] = len([s for s in self.market_subscriptions.values() if s.is_active])
        
        logger.debug(f"策略数据加载完成 - 策略: {self.stats['total_strategies']}, 订阅: {self.stats['total_subscriptions']}")
    
    async def _generate_mock_data(self):
        """生成模拟历史数据"""
        try:
            # 为rb2501生成30天的1分钟数据
            base_price = 3500
            dates = pd.date_range(end=datetime.now(), periods=30*24*60, freq='1T')
            
            mock_data = []
            price = base_price
            
            for i, dt in enumerate(dates):
                # 简单的随机游走模型
                change = np.random.normal(0, 10)  # 均值0，标准差10的正态分布
                price = max(price + change, base_price * 0.8)  # 防止价格过低
                price = min(price, base_price * 1.2)  # 防止价格过高
                
                bar_data = {
                    "datetime": dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "open_price": round(price + np.random.normal(0, 2), 1),
                    "high_price": round(price + abs(np.random.normal(5, 3)), 1),
                    "low_price": round(price - abs(np.random.normal(5, 3)), 1),
                    "close_price": round(price, 1),
                    "volume": int(np.random.normal(1000, 300))
                }
                mock_data.append(bar_data)
            
            self.market_data_cache["rb2501.SHFE.1m"] = mock_data[-1440:]  # 保留最近1天数据
            self.stats["data_points_cached"] = len(mock_data)
            
            # 计算技术指标
            await self._calculate_technical_indicators("rb2501.SHFE.1m")
            
        except Exception as e:
            logger.error(f"生成模拟数据失败: {e}")
    
    async def _calculate_technical_indicators(self, data_key: str):
        """计算技术指标"""
        try:
            if data_key not in self.market_data_cache:
                return
            
            data = self.market_data_cache[data_key]
            if len(data) < 20:  # 需要足够的数据点
                return
            
            # 转换为pandas DataFrame
            df = pd.DataFrame(data)
            df['close_price'] = pd.to_numeric(df['close_price'])
            
            # 计算移动平均线
            df['ma5'] = df['close_price'].rolling(window=5).mean()
            df['ma10'] = df['close_price'].rolling(window=10).mean()
            df['ma20'] = df['close_price'].rolling(window=20).mean()
            
            # 计算RSI
            delta = df['close_price'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))
            
            # 计算布林带
            df['bb_middle'] = df['close_price'].rolling(window=20).mean()
            bb_std = df['close_price'].rolling(window=20).std()
            df['bb_upper'] = df['bb_middle'] + 2 * bb_std
            df['bb_lower'] = df['bb_middle'] - 2 * bb_std
            
            # 保存指标数据
            latest_indicators = {
                "ma5": float(df['ma5'].iloc[-1]) if not pd.isna(df['ma5'].iloc[-1]) else 0,
                "ma10": float(df['ma10'].iloc[-1]) if not pd.isna(df['ma10'].iloc[-1]) else 0,
                "ma20": float(df['ma20'].iloc[-1]) if not pd.isna(df['ma20'].iloc[-1]) else 0,
                "rsi": float(df['rsi'].iloc[-1]) if not pd.isna(df['rsi'].iloc[-1]) else 50,
                "bb_upper": float(df['bb_upper'].iloc[-1]) if not pd.isna(df['bb_upper'].iloc[-1]) else 0,
                "bb_middle": float(df['bb_middle'].iloc[-1]) if not pd.isna(df['bb_middle'].iloc[-1]) else 0,
                "bb_lower": float(df['bb_lower'].iloc[-1]) if not pd.isna(df['bb_lower'].iloc[-1]) else 0,
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            self.technical_indicators[data_key] = latest_indicators
            self.stats["indicators_calculated"] += 1
            
        except Exception as e:
            logger.error(f"计算技术指标失败 [{data_key}]: {e}")
    
    async def _start_background_tasks(self):
        """启动后台任务"""
        # 启动数据更新任务
        asyncio.create_task(self._data_update_task())
        
        # 启动指标计算任务
        asyncio.create_task(self._indicator_calculation_task())
        
        logger.debug("后台任务启动完成")
    
    async def _data_update_task(self):
        """数据更新任务"""
        while self.status == ServiceStatus.RUNNING:
            try:
                await asyncio.sleep(60)  # 每分钟更新一次
                
                # 更新市场数据
                for data_key in self.market_data_cache.keys():
                    await self._update_market_data(data_key)
                
                logger.debug("数据更新任务完成")
                
            except Exception as e:
                logger.error(f"数据更新任务异常: {e}")
                await asyncio.sleep(30)
    
    async def _indicator_calculation_task(self):
        """指标计算任务"""
        while self.status == ServiceStatus.RUNNING:
            try:
                await asyncio.sleep(300)  # 每5分钟计算一次指标
                
                for data_key in self.market_data_cache.keys():
                    await self._calculate_technical_indicators(data_key)
                
                logger.debug("指标计算任务完成")
                
            except Exception as e:
                logger.error(f"指标计算任务异常: {e}")
                await asyncio.sleep(60)
    
    async def _update_market_data(self, data_key: str):
        """更新市场数据"""
        # TODO: 从网关服务获取最新数据
        pass
    
    async def _stop_all_strategies(self):
        """停止所有策略"""
        for strategy_id in self.strategies_cache.keys():
            await self.stop_strategy(strategy_id)
    
    async def _cleanup_subscriptions(self):
        """清理订阅"""
        for subscription in self.market_subscriptions.values():
            subscription.is_active = False
    
    async def _save_strategy_data(self):
        """保存策略数据"""
        # TODO: 保存到数据库
        pass
    
    # === 策略管理API ===
    
    async def create_strategy(self, strategy_name: str, class_name: str, 
                            symbol: str, exchange: str, parameters: Dict[str, Any]) -> str:
        """创建策略"""
        try:
            strategy_id = f"strategy_{uuid.uuid4().hex[:8]}"
            
            strategy_info = StrategyInfo(
                strategy_id=strategy_id,
                strategy_name=strategy_name,
                class_name=class_name,
                symbol=symbol,
                exchange=exchange,
                status=StrategyStatus.STOPPED.value,
                parameters=parameters,
                created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                updated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
            
            self.strategies_cache[strategy_id] = strategy_info
            self.stats["total_strategies"] += 1
            
            logger.info(f"✅ 策略创建成功: {strategy_name} [{strategy_id}]")
            return strategy_id
            
        except Exception as e:
            logger.error(f"❌ 策略创建失败: {e}")
            raise
    
    async def start_strategy(self, strategy_id: str) -> bool:
        """启动策略"""
        try:
            if strategy_id not in self.strategies_cache:
                logger.error(f"策略不存在: {strategy_id}")
                return False
            
            strategy = self.strategies_cache[strategy_id]
            strategy.status = StrategyStatus.RUNNING.value
            strategy.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # 创建市场数据订阅
            await self._create_subscription(strategy)
            
            self.stats["active_strategies"] = len([s for s in self.strategies_cache.values() 
                                                 if s.status == StrategyStatus.RUNNING.value])
            
            logger.info(f"🚀 策略启动成功: {strategy.strategy_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 策略启动失败 [{strategy_id}]: {e}")
            return False
    
    async def stop_strategy(self, strategy_id: str) -> bool:
        """停止策略"""
        try:
            if strategy_id not in self.strategies_cache:
                logger.error(f"策略不存在: {strategy_id}")
                return False
            
            strategy = self.strategies_cache[strategy_id]
            strategy.status = StrategyStatus.STOPPED.value
            strategy.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            self.stats["active_strategies"] = len([s for s in self.strategies_cache.values() 
                                                 if s.status == StrategyStatus.RUNNING.value])
            
            logger.info(f"⏹️ 策略停止成功: {strategy.strategy_name}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 策略停止失败 [{strategy_id}]: {e}")
            return False
    
    async def _create_subscription(self, strategy: StrategyInfo):
        """为策略创建市场数据订阅"""
        subscription_key = f"{strategy.symbol}.{strategy.exchange}.1m"
        
        if subscription_key not in self.market_subscriptions:
            subscription = MarketSubscription(
                subscription_id=f"sub_{uuid.uuid4().hex[:8]}",
                symbol=strategy.symbol,
                exchange=strategy.exchange,
                interval="1m",
                subscribers=[strategy.strategy_id],
                created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
            self.market_subscriptions[subscription_key] = subscription
        else:
            # 添加到现有订阅
            existing_sub = self.market_subscriptions[subscription_key]
            if strategy.strategy_id not in existing_sub.subscribers:
                existing_sub.subscribers.append(strategy.strategy_id)
    
    # === 回测功能API ===
    
    async def run_backtest(self, strategy_id: str, start_date: str, end_date: str) -> str:
        """运行回测"""
        try:
            if strategy_id not in self.strategies_cache:
                raise ValueError(f"策略不存在: {strategy_id}")
            
            strategy = self.strategies_cache[strategy_id]
            backtest_id = f"backtest_{uuid.uuid4().hex[:8]}"
            
            # 创建回测任务
            backtest_task = {
                "backtest_id": backtest_id,
                "strategy_id": strategy_id,
                "strategy_name": strategy.strategy_name,
                "start_date": start_date,
                "end_date": end_date,
                "status": "running",
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            self.backtest_tasks[backtest_id] = backtest_task
            
            # 启动回测任务
            asyncio.create_task(self._execute_backtest(backtest_id))
            
            logger.info(f"🔄 回测启动: {strategy.strategy_name} [{backtest_id}]")
            return backtest_id
            
        except Exception as e:
            logger.error(f"❌ 回测启动失败: {e}")
            raise
    
    async def _execute_backtest(self, backtest_id: str):
        """执行回测"""
        try:
            task = self.backtest_tasks[backtest_id]
            
            # 模拟回测过程
            await asyncio.sleep(5)  # 模拟回测计算时间
            
            # 生成模拟回测结果
            result = BacktestResult(
                strategy_name=task["strategy_name"],
                start_date=task["start_date"],
                end_date=task["end_date"],
                total_pnl=np.random.normal(5000, 2000),
                total_return=np.random.normal(0.05, 0.02),
                annual_return=np.random.normal(0.12, 0.05),
                max_drawdown=np.random.uniform(0.02, 0.15),
                sharpe_ratio=np.random.normal(1.2, 0.5),
                trade_count=int(np.random.uniform(50, 200)),
                win_rate=np.random.uniform(0.4, 0.7),
                created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
            
            self.backtest_results[backtest_id] = result
            task["status"] = "completed"
            self.stats["backtest_count"] += 1
            
            logger.info(f"✅ 回测完成: {task['strategy_name']} - 总收益: {result.total_pnl:.2f}")
            
        except Exception as e:
            logger.error(f"❌ 回测执行失败 [{backtest_id}]: {e}")
            if backtest_id in self.backtest_tasks:
                self.backtest_tasks[backtest_id]["status"] = "error"
    
    # === 数据查询API ===
    
    def get_strategy_classes(self) -> List[str]:
        """获取可用策略类"""
        return list(self.strategy_classes.keys())
    
    def get_strategies(self) -> List[StrategyInfo]:
        """获取所有策略"""
        return list(self.strategies_cache.values())
    
    def get_strategy(self, strategy_id: str) -> Optional[StrategyInfo]:
        """获取指定策略"""
        return self.strategies_cache.get(strategy_id)
    
    def get_market_data(self, symbol: str, exchange: str, interval: str = "1m") -> List[Dict]:
        """获取市场数据"""
        data_key = f"{symbol}.{exchange}.{interval}"
        return self.market_data_cache.get(data_key, [])
    
    def get_technical_indicators(self, symbol: str, exchange: str, interval: str = "1m") -> Dict:
        """获取技术指标"""
        data_key = f"{symbol}.{exchange}.{interval}"
        return self.technical_indicators.get(data_key, {})
    
    def get_backtest_result(self, backtest_id: str) -> Optional[BacktestResult]:
        """获取回测结果"""
        return self.backtest_results.get(backtest_id)
    
    # === 状态和统计API ===
    
    def get_service_status(self) -> str:
        """获取服务状态"""
        return self.status.value
    
    def get_service_info(self) -> Dict[str, Any]:
        """获取服务信息"""
        uptime = 0
        if self.stats["start_time"]:
            uptime = (datetime.now() - self.stats["start_time"]).total_seconds()
        
        return {
            "service_id": self.service_id,
            "service_name": "策略数据服务",
            "status": self.status.value,
            "uptime_seconds": int(uptime),
            "version": settings.app_version,
            **self.stats
        }
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        is_healthy = (
            self.status == ServiceStatus.RUNNING and
            len(self.strategies_cache) > 0 and
            len(self.market_subscriptions) > 0
        )
        
        return {
            "healthy": is_healthy,
            "status": self.status.value,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "checks": {
                "service_running": self.status == ServiceStatus.RUNNING,
                "strategies_available": len(self.strategies_cache) > 0,
                "subscriptions_active": len(self.market_subscriptions) > 0,
                "data_cached": len(self.market_data_cache) > 0,
                "indicators_available": len(self.technical_indicators) > 0
            }
        }


# === 全局服务实例 ===
strategy_data_service = StrategyDataService()


# === 便捷函数 ===
async def start_strategy_data_service() -> bool:
    """启动策略数据服务"""
    return await strategy_data_service.start()


async def stop_strategy_data_service() -> bool:
    """停止策略数据服务"""
    return await strategy_data_service.stop()


def get_strategy_data_service() -> StrategyDataService:
    """获取策略数据服务实例"""
    return strategy_data_service
