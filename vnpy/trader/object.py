"""
交易平台基础数据结构定义文件

【1. 基类】
- BaseData
  所有数据对象的基类，包含数据来源（gateway_name）和扩展字段（extra）。

【2. 行情与K线数据】
- TickData
  逐笔行情数据，包含最新成交、盘口快照、日内统计等。
- BarData
  K线数据，表示某一周期的蜡烛图数据（如1分钟、5分钟、日线等）。

【3. 交易相关数据】
- OrderData
  订单数据，包含订单的状态、价格、数量等信息。
- TradeData
  成交数据，记录订单的每一笔成交。
- PositionData
  持仓数据，跟踪每个合约每个方向的持仓情况。
- AccountData
  账户资金数据，包含账户余额、冻结资金等信息。

【4. 合约与报价】
- ContractData
  合约信息，包含每个可交易合约的基本信息。
- QuoteData
  报价数据，跟踪某一报价的最新状态。

【5. 请求与日志】
- SubscribeRequest
  订阅行情请求。
- OrderRequest
  委托下单请求。
- CancelRequest
  撤单请求。
- HistoryRequest
  历史数据查询请求。
- QuoteRequest
  报价请求。
- LogData
  日志数据结构，用于记录日志信息。

【6. 常量与辅助】
- INFO
  日志级别常量。
- ACTIVE_STATUSES
  活跃订单状态集合。

模块导入说明：
1. dataclasses 模块
   - dataclass: Python 3.7引入的装饰器，用于自动生成特殊方法（如__init__、__repr__等）
   - field: 用于在数据类中定义字段的特殊属性

2. datetime 模块
   - datetime: 重命名为Datetime，用于处理时间相关的数据

3. 本地constant模块常量
   - Direction: 交易方向（买入/卖出）
   - Exchange: 交易所枚举
   - Interval: K线周期（如1分钟、5分钟、日线等）
   - Offset: 开平仓标志（开仓/平仓）
   - Status: 订单状态（如已提交、部分成交、全部成交等）
   - Product: 产品类型（如股票、期货、期权等）
   - OptionType: 期权类型（看涨/看跌）
   - OrderType: 订单类型（如限价单、市价单等）

核心数据结构：
1. BaseData: 所有数据对象的基类
2. TickData: 行情数据
3. BarData: K线数据
4. OrderData: 订单数据
5. TradeData: 成交数据
6. PositionData: 持仓数据
7. AccountData: 账户数据
8. ContractData: 合约数据

这些数据结构构成了vnpy交易系统的核心数据模型，用于定义系统内部数据的组织方式和交互方式。

__init__方法：
这是Python类的构造方法
当创建类的新实例时自动调用
用于初始化对象的属性
例如在BaseData类中，__init__会自动处理gateway_name和extra的初始化
__repr__方法：
这是Python类的字符串表示方法
用于返回对象的"官方"字符串表示
通常用于调试和开发
当在Python解释器中直接输入对象时，会调用这个方法
返回的字符串应该包含足够的信息，以便能够重新创建该对象
使用@dataclass装饰器后，这些方法会自动生成。例如：
"""
# 交易平台通用的基础数据结构定义

from dataclasses import dataclass, field
from datetime import datetime as Datetime

from .constant import Direction, Exchange, Interval, Offset, Status, Product, OptionType, OrderType

#定义了一个常量，用于日志级别的定义
INFO: int = 20

#定义了一个常量，用于设置订单状态的活跃状态
ACTIVE_STATUSES = set([Status.SUBMITTING, Status.NOTTRADED, Status.PARTTRADED])

#定义了一个基类，用于所有数据对象的基类
#@dataclass是Python 3.7引入的一个装饰器，它主要用于简化数据类的创建
@dataclass
class BaseData:
    
    gateway_name: str  # 数据来源网关名

    extra: dict | None = field(default=None, init=False)  # 额外扩展信息

    """
    所有数据对象的基类，包含数据来源（gateway_name）和扩展字段（extra）。
    其他数据结构都应继承自BaseData。

    字段说明：
    1. gateway_name: str
       - 数据来源网关的标识符
       - 用于标识数据来自哪个交易接口
       - 例如："CTP"（上期所）、"XTP"（中金所）等
       - 每个数据对象必须指定来源网关

    2. extra: dict | None
       - 用于存储额外的扩展信息
       - 使用field函数进行特殊配置：
         * default=None：默认值为None
         * init=False：初始化时不需要传入此参数
       - 可以存储任何自定义的数据
       - 提供了灵活的数据扩展能力

    使用示例：
    ```python
    # 创建BaseData对象
    data = BaseData(gateway_name="CTP")
    
    # 添加额外信息
    data.extra = {
        "custom_field": "value",
        "timestamp": "2024-01-01"
    }
    ```
    """


@dataclass
class TickData(BaseData):
    """
    Tick逐笔行情数据类，继承自BaseData。
    用于存储实时行情数据，包括最新成交、委托簿快照和日内市场统计信息。

    本类的数据结构不仅可用于股票、期货等标的的行情数据，也可用于指数数据的回测和信号研究。
    尤其在没有ETF分钟线数据时，可以用指数分钟线近似模拟ETF走势进行策略开发和信号测试。
    """

    # 基础信息
    symbol: str                # 合约代码，字符串类型，如"rb2405"
    exchange: Exchange         # 交易所，这里的Exchange是一个枚举类型（Enum），在vnpy/trader/constant.py文件中定义
    datetime: Datetime         # Tick时间，行情数据的时间戳，类型为datetime
    name: str = ""             # 合约名称，字符串类型，默认为空

    # 成交信息
    volume: float = 0          # 成交量，float类型，表示该tick的总成交量
    turnover: float = 0        # 成交额，float类型，表示该tick的总成交金额
    open_interest: float = 0   # 持仓量，float类型，表示当前持仓总量
    last_price: float = 0      # 最新价，float类型，表示最新成交价格
    last_volume: float = 0     # 最新成交量，float类型，表示最新一笔成交的数量

    # 价格限制
    limit_up: float = 0        # 涨停价，float类型，表示该合约的涨停价格
    limit_down: float = 0      # 跌停价，float类型，表示该合约的跌停价格

    # 日内统计
    open_price: float = 0      # 今开盘价，float类型，表示今日开盘价
    high_price: float = 0      # 今日最高价，float类型
    low_price: float = 0       # 今日最低价，float类型
    pre_close: float = 0       # 昨收盘价，float类型

    # 五档买价
    bid_price_1: float = 0     # 买一价，float类型
    bid_price_2: float = 0     # 买二价，float类型
    bid_price_3: float = 0     # 买三价，float类型
    bid_price_4: float = 0     # 买四价，float类型
    bid_price_5: float = 0     # 买五价，float类型

    # 五档卖价
    ask_price_1: float = 0     # 卖一价，float类型
    ask_price_2: float = 0     # 卖二价，float类型
    ask_price_3: float = 0     # 卖三价，float类型
    ask_price_4: float = 0     # 卖四价，float类型
    ask_price_5: float = 0     # 卖五价，float类型

    # 五档买量
    bid_volume_1: float = 0    # 买一量，float类型
    bid_volume_2: float = 0    # 买二量，float类型
    bid_volume_3: float = 0    # 买三量，float类型
    bid_volume_4: float = 0    # 买四量，float类型
    bid_volume_5: float = 0    # 买五量，float类型

    # 五档卖量
    ask_volume_1: float = 0    # 卖一量，float类型
    ask_volume_2: float = 0    # 卖二量，float类型
    ask_volume_3: float = 0    # 卖三量，float类型
    ask_volume_4: float = 0    # 卖四量，float类型
    ask_volume_5: float = 0    # 卖五量，float类型

    # 时间信息
    localtime: Datetime | None = None  # 本地时间戳，类型为datetime或None，表示本地接收tick的时间

    def __post_init__(self) -> None:
        """
        初始化后自动生成唯一合约标识 vt_symbol（合约.交易所），如"rb2405.SHFE"
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"

"""
TickData 类说明
----------------
Tick逐笔行情数据类，继承自 BaseData。
用于存储实时行情数据，包括最新成交、委托簿快照和日内市场统计信息。

字段分类说明：
1. 基础信息
   - symbol: 合约代码
   - exchange: 交易所
   - datetime: Tick时间
   - name: 合约名称

2. 成交信息
   - volume: 成交量
   - turnover: 成交额
   - last_price: 最新价
   - last_volume: 最新成交量
   - open_interest: 持仓量

3. 价格限制
   - limit_up: 涨停价
   - limit_down: 跌停价

4. 日内统计
   - open_price: 今开盘价
   - high_price: 今日最高价
   - low_price: 今日最低价
   - pre_close: 昨收盘价

5. 委托簿信息（五档）
   - bid_price_1~5: 买一~买五价
   - ask_price_1~5: 卖一~卖五价
   - bid_volume_1~5: 买一~买五量
   - ask_volume_1~5: 卖一~卖五量

6. 时间信息
   - localtime: 本地时间戳

特殊方法：
- __post_init__：初始化后自动生成唯一合约标识 vt_symbol（格式：合约.交易所）

----------------
继承关系说明
----------------
1. BaseData（基类）
   - 作用：所有数据对象的基类
   - 核心字段：gateway_name（数据来源网关名）、extra（额外扩展信息）
   - 功能：提供基础的数据结构框架

2. TickData（扩展类）
   - 继承自 BaseData
   - 扩展了行情相关的字段
   - 特殊方法 __post_init__ 用于生成 vt_symbol

3. 继承关系优势
   - 代码复用：子类继承 BaseData 的基本功能
   - 统一接口：所有数据对象具有相同的基础结构
   - 扩展性：便于添加新的数据类
   - 维护性：基础功能只需在基类中维护一次

----------------
使用示例
----------------
```python
tick = TickData(
    gateway_name="CTP",      # 继承自BaseData
    symbol="rb2405",         # TickData特有
    exchange=Exchange.SHFE,
    datetime=datetime.now()
)
print(tick.gateway_name)     # 输出: "CTP"
tick.extra = {"custom": "value"}  # 使用extra字段
print(tick.last_price)       # 输出: 0.0
```
"""


@dataclass
class BarData(BaseData):
    """
    K线数据结构，表示某一周期的蜡烛图数据（如1分钟、5分钟、日线等）。
    """

    symbol: str
    exchange: Exchange
    datetime: Datetime

    interval: Interval | None = None   # K线周期
    volume: float = 0                  # 成交量
    turnover: float = 0                # 成交额
    open_interest: float = 0           # 持仓量
    open_price: float = 0              # 开盘价
    high_price: float = 0              # 最高价
    low_price: float = 0               # 最低价
    close_price: float = 0             # 收盘价

    def __post_init__(self) -> None:
        """
        初始化后自动生成唯一合约标识 vt_symbol（合约.交易所）
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"


@dataclass
class OrderData(BaseData):
    """
    订单数据结构，包含订单的最新状态、价格、数量等信息。
    用于跟踪某一订单的生命周期。
    """

    symbol: str
    exchange: Exchange
    orderid: str

    type: OrderType = OrderType.LIMIT  # 订单类型（限价、市价等）
    direction: Direction | None = None # 买卖方向
    offset: Offset = Offset.NONE       # 开平标志
    price: float = 0                   # 委托价格
    volume: float = 0                  # 委托数量
    traded: float = 0                  # 已成交数量
    status: Status = Status.SUBMITTING # 订单状态
    datetime: Datetime | None = None   # 委托时间
    reference: str = ""                # 订单参考信息

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约标识和订单标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"
        self.vt_orderid: str = f"{self.gateway_name}.{self.orderid}"

    def is_active(self) -> bool:
        """
        判断订单是否处于活跃状态（可撤销/未成交完）。
        """
        return self.status in ACTIVE_STATUSES

    def create_cancel_request(self) -> "CancelRequest":
        """
        由当前订单生成撤单请求对象。
        """
        req: CancelRequest = CancelRequest(
            orderid=self.orderid, symbol=self.symbol, exchange=self.exchange
        )
        return req


@dataclass
class TradeData(BaseData):
    """
    成交数据结构，记录订单的每一笔成交。
    一个订单可能有多笔成交。
    """

    symbol: str
    exchange: Exchange
    orderid: str
    tradeid: str
    direction: Direction | None = None

    offset: Offset = Offset.NONE
    price: float = 0
    volume: float = 0
    datetime: Datetime | None = None

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约、订单、成交标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"
        self.vt_orderid: str = f"{self.gateway_name}.{self.orderid}"
        self.vt_tradeid: str = f"{self.gateway_name}.{self.tradeid}"


@dataclass
class PositionData(BaseData):
    """
    持仓数据结构，用于跟踪每个合约每个方向的持仓情况。
    """

    symbol: str
    exchange: Exchange
    direction: Direction

    volume: float = 0      # 持仓数量
    frozen: float = 0      # 冻结数量
    price: float = 0       # 持仓均价
    pnl: float = 0         # 持仓盈亏
    yd_volume: float = 0   # 昨日持仓

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约和持仓标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"
        self.vt_positionid: str = f"{self.gateway_name}.{self.vt_symbol}.{self.direction.value}"


@dataclass
class AccountData(BaseData):
    """
    账户资金数据结构，包含账户余额、冻结资金、可用资金等信息。
    """

    accountid: str

    balance: float = 0     # 账户总余额
    frozen: float = 0      # 冻结资金

    def __post_init__(self) -> None:
        """
        初始化后计算可用资金和唯一账户标识
        """
        self.available: float = self.balance - self.frozen
        self.vt_accountid: str = f"{self.gateway_name}.{self.accountid}"


@dataclass
class LogData(BaseData):
    """
    日志数据结构，用于在界面或日志文件中记录日志信息。
    """

    msg: str               # 日志内容
    level: int = INFO      # 日志级别

    def __post_init__(self) -> None:
        """
        初始化后自动记录日志时间
        """
        self.time: Datetime = Datetime.now()


@dataclass
class ContractData(BaseData):
    """
    合约信息数据结构，包含每个可交易合约的基本信息。
    """

    symbol: str
    exchange: Exchange
    name: str
    product: Product
    size: float
    pricetick: float

    min_volume: float = 1                   # 最小下单量
    max_volume: float | None = None         # 最大下单量
    stop_supported: bool = False            # 是否支持服务器端止损单
    net_position: bool = False              # 网关是否使用净持仓模式
    history_data: bool = False              # 网关是否提供历史K线数据

    option_strike: float | None = None
    option_underlying: str | None = None     # 标的合约vt_symbol
    option_type: OptionType | None = None
    option_listed: Datetime | None = None
    option_expiry: Datetime | None = None
    option_portfolio: str | None = None
    option_index: str | None = None          # 用于区分同一行权价的期权

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"


@dataclass
class QuoteData(BaseData):
    """
    报价数据结构，用于跟踪某一报价的最新状态。
    """

    symbol: str
    exchange: Exchange
    quoteid: str

    bid_price: float = 0.0
    bid_volume: int = 0
    ask_price: float = 0.0
    ask_volume: int = 0
    bid_offset: Offset = Offset.NONE
    ask_offset: Offset = Offset.NONE
    status: Status = Status.SUBMITTING
    datetime: Datetime | None = None
    reference: str = ""

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约和报价标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"
        self.vt_quoteid: str = f"{self.gateway_name}.{self.quoteid}"

    def is_active(self) -> bool:
        """
        判断报价是否处于活跃状态。
        """
        return self.status in ACTIVE_STATUSES

    def create_cancel_request(self) -> "CancelRequest":
        """
        由当前报价生成撤单请求对象。
        """
        req: CancelRequest = CancelRequest(
            orderid=self.quoteid, symbol=self.symbol, exchange=self.exchange
        )
        return req


@dataclass
class SubscribeRequest:
    """
    订阅行情请求数据结构，发送给网关以订阅Tick数据。
    """

    symbol: str
    exchange: Exchange

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"


@dataclass
class OrderRequest:
    """
    委托下单请求数据结构，发送给网关以创建新订单。
    """

    symbol: str
    exchange: Exchange
    direction: Direction
    type: OrderType
    volume: float
    price: float = 0
    offset: Offset = Offset.NONE
    reference: str = ""

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"

    def create_order_data(self, orderid: str, gateway_name: str) -> OrderData:
        """
        由下单请求生成订单数据对象。
        """
        order: OrderData = OrderData(
            symbol=self.symbol,
            exchange=self.exchange,
            orderid=orderid,
            type=self.type,
            direction=self.direction,
            offset=self.offset,
            price=self.price,
            volume=self.volume,
            reference=self.reference,
            gateway_name=gateway_name,
        )
        return order


@dataclass
class CancelRequest:
    """
    撤单请求数据结构，发送给网关以撤销已有订单。
    """

    orderid: str
    symbol: str
    exchange: Exchange

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"


@dataclass
class HistoryRequest:
    """
    历史数据查询请求数据结构，发送给网关以查询历史K线数据。
    """

    symbol: str
    exchange: Exchange
    start: Datetime
    end: Datetime | None = None
    interval: Interval | None = None

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"


@dataclass
class QuoteRequest:
    """
    报价请求数据结构，发送给网关以创建新报价。
    """

    symbol: str
    exchange: Exchange
    bid_price: float
    bid_volume: int
    ask_price: float
    ask_volume: int
    bid_offset: Offset = Offset.NONE
    ask_offset: Offset = Offset.NONE
    reference: str = ""

    def __post_init__(self) -> None:
        """
        初始化后生成唯一合约标识
        """
        self.vt_symbol: str = f"{self.symbol}.{self.exchange.value}"

    def create_quote_data(self, quoteid: str, gateway_name: str) -> QuoteData:
        """
        由报价请求生成报价数据对象。
        """
        quote: QuoteData = QuoteData(
            symbol=self.symbol,
            exchange=self.exchange,
            quoteid=quoteid,
            bid_price=self.bid_price,
            bid_volume=self.bid_volume,
            ask_price=self.ask_price,
            ask_volume=self.ask_volume,
            bid_offset=self.bid_offset,
            ask_offset=self.ask_offset,
            reference=self.reference,
            gateway_name=gateway_name,
        )
        return quote
