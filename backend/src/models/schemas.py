"""
VnPy Web Backend - 数据模型定义
================================

使用Pydantic定义所有API的请求响应数据结构
"""

from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, field_validator
from enum import Enum
from datetime import datetime


# === 基础响应模型 ===

class APIResponse(BaseModel):
    """标准API响应格式"""
    success: bool = True
    message: str = "操作成功"
    data: Optional[Any] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


class ErrorResponse(BaseModel):
    """错误响应格式"""
    success: bool = False
    message: str
    error_code: Optional[str] = None
    details: Optional[Dict] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


# === 服务状态枚举 ===

class ServiceStatus(str, Enum):
    """服务状态"""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"


class TradingPermission(str, Enum):
    """交易权限"""
    READ_ONLY = "read_only"
    BASIC_TRADING = "basic_trading"
    ADVANCED_TRADING = "advanced_trading"
    ADMIN = "admin"


class StrategyStatus(str, Enum):
    """策略状态"""
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


# === 用户交易服务模型 ===

class UserLoginRequest(BaseModel):
    """用户登录请求"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, description="密码")


class UserRegisterRequest(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=2, max_length=20, description="用户名")
    email: str = Field(..., description="邮箱地址")
    password: str = Field(..., min_length=6, max_length=20, description="密码")
    phone: Optional[str] = Field(None, description="手机号")
    
    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        """验证用户名格式"""
        import re
        if not re.match(r'^[a-zA-Z0-9_\u4e00-\u9fa5]+$', v):
            raise ValueError('用户名只能包含字母、数字、下划线和中文')
        return v
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        """验证邮箱格式"""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, v):
            raise ValueError('请输入正确的邮箱格式')
        return v
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        """验证密码强度"""
        import re
        if not re.search(r'[a-zA-Z]', v) or not re.search(r'\d', v):
            raise ValueError('密码必须包含字母和数字')
        return v
    
    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):
        """验证手机号格式"""
        if v:
            import re
            if not re.match(r'^1[3-9]\d{9}$', v):
                raise ValueError('请输入正确的手机号格式')
        return v


class UserInfo(BaseModel):
    """用户信息"""
    user_id: str
    username: str
    email: str
    permission: TradingPermission
    created_at: str
    last_login: str
    is_active: bool = True
    risk_limit: float = 100000.0


class UserSession(BaseModel):
    """用户会话信息"""
    session_id: str
    user_id: str
    username: str
    permission: TradingPermission
    login_time: str
    last_activity: str


class TradingAccount(BaseModel):
    """交易账户"""
    account_id: str
    user_id: str
    account_type: str  # "demo", "real"
    balance: float
    available: float
    frozen: float
    margin: float
    pnl: float
    gateway_name: str
    is_active: bool = True


class RiskConfig(BaseModel):
    """风险配置"""
    user_id: str
    max_position_value: float = Field(..., description="最大持仓价值")
    max_daily_loss: float = Field(..., description="日最大亏损")
    max_single_order: float = Field(..., description="单笔订单最大金额")
    allowed_symbols: List[str] = Field(..., description="允许交易合约")
    is_enabled: bool = True


class RiskCheckRequest(BaseModel):
    """风险检查请求"""
    user_id: str
    symbol: str
    volume: int = Field(..., gt=0, description="交易数量")
    price: float = Field(..., gt=0, description="价格")


class RiskCheckResponse(BaseModel):
    """风险检查响应"""
    allowed: bool
    reason: str


# === VnPy核心服务模型 ===

class EngineStatusResponse(BaseModel):
    """引擎状态响应"""
    status: ServiceStatus
    uptime: Optional[float] = None
    main_engine_initialized: bool = False
    event_engine_initialized: bool = False
    gateways_count: int = 0
    cached_ticks: int = 0
    cached_orders: int = 0


class GatewayConnectRequest(BaseModel):
    """网关连接请求"""
    gateway_name: str = Field(..., description="网关名称")
    settings: Dict[str, Any] = Field(..., description="网关配置")


class GatewayInfo(BaseModel):
    """网关信息"""
    gateway_name: str
    status: str  # "connected", "disconnected"
    last_update: str


class MarketDataRequest(BaseModel):
    """行情订阅请求"""
    symbols: List[str] = Field(..., description="合约列表")


class MarketData(BaseModel):
    """行情数据"""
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


class OrderRequest(BaseModel):
    """下单请求"""
    symbol: str = Field(..., description="交易合约")
    exchange: str = Field(..., description="交易所")
    direction: str = Field(..., description="交易方向 (LONG/SHORT)")
    offset: str = Field(..., description="开平仓 (OPEN/CLOSE)")
    price: float = Field(..., gt=0, description="价格")
    volume: int = Field(..., gt=0, description="数量")
    order_type: str = Field(default="LIMIT", description="订单类型")
    gateway_name: str = Field(default="", description="网关名称")


class OrderInfo(BaseModel):
    """订单信息"""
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


# === 策略管理服务模型 ===

class StrategyCreateRequest(BaseModel):
    """创建策略请求"""
    class_name: str = Field(..., description="策略类名")
    strategy_name: str = Field(..., description="策略名称")
    vt_symbol: str = Field(..., description="交易合约")
    setting: Dict[str, Any] = Field(default_factory=dict, description="策略参数")


class StrategyInfo(BaseModel):
    """策略信息"""
    strategy_name: str
    class_name: str
    symbol: str
    exchange: str
    status: StrategyStatus
    pos: int = 0
    pnl: float = 0.0
    parameters: Dict[str, Any] = Field(default_factory=dict)
    variables: Dict[str, Any] = Field(default_factory=dict)


class StrategyUpdateRequest(BaseModel):
    """策略更新请求"""
    strategy_name: str
    setting: Dict[str, Any] = Field(..., description="更新的参数")


class StrategyLog(BaseModel):
    """策略日志"""
    strategy_name: str
    msg: str
    level: str
    datetime: str


class StrategyPerformance(BaseModel):
    """策略绩效"""
    strategy_name: str
    position: int
    pnl: float
    status: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    variables: Dict[str, Any] = Field(default_factory=dict)


# === 策略数据服务模型 ===

class BacktestRequest(BaseModel):
    """回测请求"""
    strategy_config: Dict[str, Any] = Field(..., description="策略配置")
    start_date: str = Field(..., description="开始日期 YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期 YYYY-MM-DD")
    initial_capital: float = Field(default=100000.0, description="初始资金")
    commission: float = Field(default=0.0001, description="手续费率")


class BacktestResult(BaseModel):
    """回测结果"""
    backtest_id: str
    strategy_name: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_return: float
    max_drawdown: float
    sharpe_ratio: float
    total_trades: int
    win_rate: float
    status: str


class DataDownloadRequest(BaseModel):
    """数据下载请求"""
    symbol: str = Field(..., description="合约代码")
    exchange: str = Field(..., description="交易所")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    interval: str = Field(default="1m", description="数据周期")


class IndicatorRequest(BaseModel):
    """技术指标计算请求"""
    symbol: str = Field(..., description="合约代码")
    indicators: List[str] = Field(..., description="指标列表")
    period: int = Field(default=20, description="计算周期")


# === 网关适配服务模型 ===

class GatewayConfig(BaseModel):
    """网关配置"""
    gateway_name: str
    gateway_type: str  # "CTP", "IB", "BINANCE" 等
    settings: Dict[str, Any]
    is_active: bool = True


class GatewayStatus(BaseModel):
    """网关状态"""
    gateway_name: str
    gateway_type: str
    status: str  # "connected", "disconnected", "connecting"
    last_heartbeat: str
    error_count: int = 0


class InstrumentInfo(BaseModel):
    """合约信息"""
    symbol: str
    exchange: str
    name: str
    product_type: str
    size: float
    pricetick: float
    min_volume: int


# === 监控通知服务模型 ===

class SystemMetrics(BaseModel):
    """系统指标"""
    timestamp: str
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    network_io: Dict[str, float]
    active_connections: int


class AlertRule(BaseModel):
    """告警规则"""
    rule_id: str
    name: str
    condition: str
    threshold: float
    message_template: str
    is_enabled: bool = True


class NotificationRequest(BaseModel):
    """通知请求"""
    title: str = Field(..., description="通知标题")
    message: str = Field(..., description="通知内容")
    level: str = Field(default="info", description="通知级别")
    channels: List[str] = Field(default=["email"], description="通知渠道")


class ServiceHealthCheck(BaseModel):
    """服务健康检查"""
    service_name: str
    status: ServiceStatus
    healthy: bool
    last_check: str
    response_time: float
    error_message: Optional[str] = None


# === 统一健康检查响应 ===

class HealthCheckResponse(BaseModel):
    """健康检查响应"""
    healthy: bool
    service: str
    status: ServiceStatus
    timestamp: str
    checks: Dict[str, Any]
    uptime: Optional[float] = None
    version: Optional[str] = None


# === 分页响应模型 ===

class PaginatedResponse(BaseModel):
    """分页响应"""
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


# === WebSocket消息模型 ===

class WebSocketMessage(BaseModel):
    """WebSocket消息"""
    type: str = Field(..., description="消息类型")
    data: Any = Field(..., description="消息数据")
    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


class WebSocketSubscription(BaseModel):
    """WebSocket订阅"""
    channel: str = Field(..., description="订阅频道")
    symbols: Optional[List[str]] = Field(default=None, description="订阅合约")
    filters: Optional[Dict[str, Any]] = Field(default=None, description="过滤条件")
