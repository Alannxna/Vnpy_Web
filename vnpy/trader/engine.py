"""
vnpy交易引擎模块

本模块实现了vnpy的核心交易引擎系统，包括：
1. MainEngine - 主引擎，负责协调各个功能模块
2. BaseEngine - 引擎基类，定义引擎接口
3. LogEngine - 日志引擎，处理日志输出
4. OmsEngine - 订单管理系统引擎，处理订单、成交、持仓等数据
5. EmailEngine - 邮件引擎，处理邮件通知功能
"""

import smtplib
import os
import traceback
from abc import ABC, abstractmethod
from email.message import EmailMessage
from queue import Empty, Queue
from threading import Thread
from typing import TypeVar
from collections.abc import Callable

from vnpy.event import Event, EventEngine
from .app import BaseApp
from .event import (
    EVENT_TICK,
    EVENT_ORDER,
    EVENT_TRADE,
    EVENT_POSITION,
    EVENT_ACCOUNT,
    EVENT_CONTRACT,
    EVENT_LOG,
    EVENT_QUOTE
)
from .gateway import BaseGateway
from .object import (
    CancelRequest,
    LogData,
    OrderRequest,
    QuoteData,
    QuoteRequest,
    SubscribeRequest,
    HistoryRequest,
    OrderData,
    BarData,
    TickData,
    TradeData,
    PositionData,
    AccountData,
    ContractData,
    Exchange
)
from .setting import SETTINGS
from .utility import TRADER_DIR
from .converter import OffsetConverter
from .logger import logger, DEBUG, INFO, WARNING, ERROR, CRITICAL
from .locale import _


EngineType = TypeVar("EngineType", bound="BaseEngine")


class BaseEngine(ABC):
    """
    功能引擎的抽象基类
    
    所有具体的功能引擎都需要继承这个类，并实现其抽象方法。
    主要属性：
    - main_engine: 主引擎实例
    - event_engine: 事件引擎实例
    - engine_name: 引擎名称
    """

    @abstractmethod
    def __init__(
        self,
        main_engine: "MainEngine",
        event_engine: EventEngine,
        engine_name: str,
    ) -> None:
        """"""
        self.main_engine: MainEngine = main_engine
        self.event_engine: EventEngine = event_engine
        self.engine_name: str = engine_name

    def close(self) -> None:
        """
        关闭引擎的接口方法
        """
        return


class MainEngine:
    """
    交易平台的核心引擎
    
    负责：
    1. 管理所有功能引擎
    2. 管理所有交易接口
    3. 管理所有应用模块
    4. 提供统一的数据访问接口
    5. 提供统一的交易接口
    """

    def __init__(self, event_engine: EventEngine | None = None) -> None:
        """
        初始化主引擎
        
        参数：
            event_engine: 事件引擎实例，如果为None则创建新实例
        """
        if event_engine:
            self.event_engine: EventEngine = event_engine
        else:
            self.event_engine = EventEngine()
        self.event_engine.start()

        # 存储所有交易接口实例
        self.gateways: dict[str, BaseGateway] = {}
        # 存储所有功能引擎实例
        self.engines: dict[str, BaseEngine] = {}
        # 存储所有应用模块实例
        self.apps: dict[str, BaseApp] = {}
        # 存储所有支持的交易所
        self.exchanges: list[Exchange] = []

        os.chdir(TRADER_DIR)    # 切换到交易目录
        self.init_engines()     # 初始化所有功能引擎

    def add_engine(self, engine_class: type[EngineType]) -> EngineType:
        """
        添加功能引擎
        
        参数：
            engine_class: 引擎类
            
        返回：
            创建的引擎实例
        """
        engine: EngineType = engine_class(self, self.event_engine)      # type: ignore
        self.engines[engine.engine_name] = engine
        return engine

    def add_gateway(self, gateway_class: type[BaseGateway], gateway_name: str = "") -> BaseGateway:
        """
        添加交易接口
        
        参数：
            gateway_class: 交易接口类
            gateway_name: 交易接口名称，如果为空则使用默认名称
            
        返回：
            创建的交易接口实例
        """
        # 使用默认名称如果未指定
        if not gateway_name:
            gateway_name = gateway_class.default_name

        gateway: BaseGateway = gateway_class(self.event_engine, gateway_name)
        self.gateways[gateway_name] = gateway

        # 将交易接口支持的交易所添加到引擎中
        for exchange in gateway.exchanges:
            if exchange not in self.exchanges:
                self.exchanges.append(exchange)

        return gateway

    def add_app(self, app_class: type[BaseApp]) -> BaseEngine:
        """
        添加应用模块
        
        参数：
            app_class: 应用模块类
            
        返回：
            创建的应用引擎实例
        """
        app: BaseApp = app_class()
        self.apps[app.app_name] = app

        engine: BaseEngine = self.add_engine(app.engine_class)
        return engine

    def init_engines(self) -> None:
        """
        初始化所有功能引擎
        
        包括：
        1. 日志引擎
        2. 订单管理系统引擎
        3. 邮件引擎
        """
        self.add_engine(LogEngine)

        # 初始化订单管理系统引擎并绑定其方法
        oms_engine: OmsEngine = self.add_engine(OmsEngine)
        self.get_tick: Callable[[str], TickData | None] = oms_engine.get_tick
        self.get_order: Callable[[str], OrderData | None] = oms_engine.get_order
        self.get_trade: Callable[[str], TradeData | None] = oms_engine.get_trade
        self.get_position: Callable[[str], PositionData | None] = oms_engine.get_position
        self.get_account: Callable[[str], AccountData | None] = oms_engine.get_account
        self.get_contract: Callable[[str], ContractData | None] = oms_engine.get_contract
        self.get_quote: Callable[[str], QuoteData | None] = oms_engine.get_quote
        self.get_all_ticks: Callable[[], list[TickData]] = oms_engine.get_all_ticks
        self.get_all_orders: Callable[[], list[OrderData]] = oms_engine.get_all_orders
        self.get_all_trades: Callable[[], list[TradeData]] = oms_engine.get_all_trades
        self.get_all_positions: Callable[[], list[PositionData]] = oms_engine.get_all_positions
        self.get_all_accounts: Callable[[], list[AccountData]] = oms_engine.get_all_accounts
        self.get_all_contracts: Callable[[], list[ContractData]] = oms_engine.get_all_contracts
        self.get_all_quotes: Callable[[], list[QuoteData]] = oms_engine.get_all_quotes
        self.get_all_active_orders: Callable[[], list[OrderData]] = oms_engine.get_all_active_orders
        self.get_all_active_quotes: Callable[[], list[QuoteData]] = oms_engine.get_all_active_quotes
        self.update_order_request: Callable[[OrderRequest, str, str], None] = oms_engine.update_order_request
        self.convert_order_request: Callable[[OrderRequest, str, bool, bool], list[OrderRequest]] = oms_engine.convert_order_request
        self.get_converter: Callable[[str], OffsetConverter | None] = oms_engine.get_converter

        # 初始化邮件引擎并绑定其方法
        email_engine: EmailEngine = self.add_engine(EmailEngine)
        self.send_email: Callable[[str, str, str | None], None] = email_engine.send_email

    def write_log(self, msg: str, source: str = "") -> None:
        """
        输出日志信息
        
        参数：
            msg: 日志信息
            source: 日志来源
        """
        log: LogData = LogData(msg=msg, gateway_name=source)
        event: Event = Event(EVENT_LOG, log)
        self.event_engine.put(event)

    def get_gateway(self, gateway_name: str) -> BaseGateway | None:
        """
        获取交易接口实例
        
        参数：
            gateway_name: 交易接口名称
            
        返回：
            交易接口实例，如果不存在则返回None
        """
        gateway: BaseGateway | None = self.gateways.get(gateway_name, None)
        if not gateway:
            self.write_log(_("找不到底层接口：{}").format(gateway_name))
        return gateway

    def get_engine(self, engine_name: str) -> BaseEngine | None:
        """
        获取功能引擎实例
        
        参数：
            engine_name: 引擎名称
            
        返回：
            功能引擎实例，如果不存在则返回None
        """
        engine: BaseEngine | None = self.engines.get(engine_name, None)
        if not engine:
            self.write_log(_("找不到引擎：{}").format(engine_name))
        return engine

    def get_default_setting(self, gateway_name: str) -> dict[str, str | bool | int | float] | None:
        """
        获取交易接口的默认配置
        
        参数：
            gateway_name: 交易接口名称
            
        返回：
            默认配置字典，如果接口不存在则返回None
        """
        gateway: BaseGateway | None = self.get_gateway(gateway_name)
        if gateway:
            return gateway.get_default_setting()
        return None

    def get_all_gateway_names(self) -> list[str]:
        """
        获取所有已添加的交易接口名称
        
        返回：
            交易接口名称列表
        """
        return list(self.gateways.keys())

    def get_all_apps(self) -> list[BaseApp]:
        """
        获取所有已添加的应用模块实例
        
        返回：
            应用模块实例列表
        """
        return list(self.apps.values())

    def get_all_exchanges(self) -> list[Exchange]:
        """
        获取所有支持的交易所
        
        返回：
            交易所列表
        """
        return self.exchanges

    def connect(self, setting: dict, gateway_name: str) -> None:
        """
        连接交易接口
        
        参数：
            setting: 连接配置
            gateway_name: 交易接口名称
        """
        gateway: BaseGateway | None = self.get_gateway(gateway_name)
        if gateway:
            gateway.connect(setting)

    def subscribe(self, req: SubscribeRequest, gateway_name: str) -> None:
        """
        订阅行情数据
        
        参数：
            req: 订阅请求
            gateway_name: 交易接口名称
        """
        gateway: BaseGateway | None = self.get_gateway(gateway_name)
        if gateway:
            gateway.subscribe(req)

    def send_order(self, req: OrderRequest, gateway_name: str) -> str:
        """
        发送委托请求
        
        参数：
            req: 委托请求
            gateway_name: 交易接口名称
            
        返回：
            委托编号
        """
        gateway: BaseGateway | None = self.get_gateway(gateway_name)
        if gateway:
            return gateway.send_order(req)
        else:
            return ""

    def cancel_order(self, req: CancelRequest, gateway_name: str) -> None:
        """
        发送撤单请求
        
        参数：
            req: 撤单请求
            gateway_name: 交易接口名称
        """
        gateway: BaseGateway | None = self.get_gateway(gateway_name)
        if gateway:
            gateway.cancel_order(req)

    def send_quote(self, req: QuoteRequest, gateway_name: str) -> str:
        """
        发送报价请求
        
        参数：
            req: 报价请求
            gateway_name: 交易接口名称
            
        返回：
            报价编号
        """
        gateway: BaseGateway | None = self.get_gateway(gateway_name)
        if gateway:
            return gateway.send_quote(req)
        else:
            return ""

    def cancel_quote(self, req: CancelRequest, gateway_name: str) -> None:
        """
        发送撤销报价请求
        
        参数：
            req: 撤销报价请求
            gateway_name: 交易接口名称
        """
        gateway: BaseGateway | None = self.get_gateway(gateway_name)
        if gateway:
            gateway.cancel_quote(req)

    def query_history(self, req: HistoryRequest, gateway_name: str) -> list[BarData]:
        """
        查询历史数据
        
        参数：
            req: 历史数据请求
            gateway_name: 交易接口名称
            
        返回：
            K线数据列表
        """
        gateway: BaseGateway | None = self.get_gateway(gateway_name)
        if gateway:
            return gateway.query_history(req)
        else:
            return []

    def close(self) -> None:
        """
        关闭主引擎
        
        包括：
        1. 关闭所有交易接口
        2. 关闭所有功能引擎
        3. 关闭事件引擎
        """
        for gateway in self.gateways.values():
            gateway.close()

        for engine in self.engines.values():
            engine.close()

        self.event_engine.stop()


class LogEngine(BaseEngine):
    """
    日志引擎
    
    负责：
    1. 处理日志事件
    2. 输出日志信息
    3. 支持不同级别的日志输出
    """

    level_map: dict[int, str] = {
        DEBUG: "调试",
        INFO: "信息",
        WARNING: "警告",
        ERROR: "错误",
        CRITICAL: "严重错误"
    }

    def __init__(self, main_engine: MainEngine, event_engine: EventEngine) -> None:
        """
        初始化日志引擎
        
        参数：
            main_engine: 主引擎实例
            event_engine: 事件引擎实例
        """
        super().__init__(main_engine, event_engine, "log")

        self.active = SETTINGS["log.active"]

        self.register_log(EVENT_LOG)

    def process_log_event(self, event: Event) -> None:
        """
        处理日志事件
        
        参数：
            event: 日志事件
        """
        if not self.active:
            return

        log: LogData = event.data
        level: int = log.level
        msg: str = log.msg
        gateway_name: str = log.gateway_name

        if gateway_name:
            msg: str = f"[{gateway_name}] {msg}"

        logger.log(level, msg)

    def register_log(self, event_type: str) -> None:
        """
        注册日志事件处理函数
        
        参数：
            event_type: 事件类型
        """
        self.event_engine.register(event_type, self.process_log_event)


class OmsEngine(BaseEngine):
    """
    订单管理系统引擎
    
    负责：
    1. 管理所有交易数据（订单、成交、持仓等）
    2. 提供数据查询接口
    3. 处理订单转换
    4. 维护数据字典
    """

    def __init__(self, main_engine: MainEngine, event_engine: EventEngine) -> None:
        """
        初始化订单管理系统引擎
        
        参数：
            main_engine: 主引擎实例
            event_engine: 事件引擎实例
        """
        super().__init__(main_engine, event_engine, "oms")

        # 数据字典
        self.ticks: dict[str, TickData] = {}
        self.orders: dict[str, OrderData] = {}
        self.trades: dict[str, TradeData] = {}
        self.positions: dict[str, PositionData] = {}
        self.accounts: dict[str, AccountData] = {}
        self.contracts: dict[str, ContractData] = {}
        self.quotes: dict[str, QuoteData] = {}

        # 委托请求转换器字典
        self.converters: dict[str, OffsetConverter] = {}

        self.register_event()

    def register_event(self) -> None:
        """
        注册事件处理函数
        """
        self.event_engine.register(EVENT_TICK, self.process_tick_event)
        self.event_engine.register(EVENT_ORDER, self.process_order_event)
        self.event_engine.register(EVENT_TRADE, self.process_trade_event)
        self.event_engine.register(EVENT_POSITION, self.process_position_event)
        self.event_engine.register(EVENT_ACCOUNT, self.process_account_event)
        self.event_engine.register(EVENT_CONTRACT, self.process_contract_event)
        self.event_engine.register(EVENT_QUOTE, self.process_quote_event)

    def process_tick_event(self, event: Event) -> None:
        """
        处理行情事件
        
        参数：
            event: 行情事件
        """
        tick: TickData = event.data
        self.ticks[tick.vt_symbol] = tick

    def process_order_event(self, event: Event) -> None:
        """
        处理委托事件
        
        参数：
            event: 委托事件
        """
        order: OrderData = event.data
        self.orders[order.vt_orderid] = order

        # If order is active, then update data in dict.
        if order.is_active():
            self.active_orders[order.vt_orderid] = order
        # Otherwise, pop inactive order from in dict
        elif order.vt_orderid in self.active_orders:
            self.active_orders.pop(order.vt_orderid)

        # Update to offset converter
        converter: OffsetConverter | None = self.converters.get(order.gateway_name, None)
        if converter:
            converter.update_order(order)

    def process_trade_event(self, event: Event) -> None:
        """
        处理成交事件
        
        参数：
            event: 成交事件
        """
        trade: TradeData = event.data
        self.trades[trade.vt_tradeid] = trade

        # Update to offset converter
        converter: OffsetConverter | None = self.converters.get(trade.gateway_name, None)
        if converter:
            converter.update_trade(trade)

    def process_position_event(self, event: Event) -> None:
        """
        处理持仓事件
        
        参数：
            event: 持仓事件
        """
        position: PositionData = event.data
        self.positions[position.vt_positionid] = position

        # Update to offset converter
        converter: OffsetConverter | None = self.converters.get(position.gateway_name, None)
        if converter:
            converter.update_position(position)

    def process_account_event(self, event: Event) -> None:
        """
        处理账户事件
        
        参数：
            event: 账户事件
        """
        account: AccountData = event.data
        self.accounts[account.vt_accountid] = account

    def process_contract_event(self, event: Event) -> None:
        """
        处理合约事件
        
        参数：
            event: 合约事件
        """
        contract: ContractData = event.data
        self.contracts[contract.vt_symbol] = contract

        # Initialize offset converter for each gateway
        if contract.gateway_name not in self.converters:
            self.converters[contract.gateway_name] = OffsetConverter(self)

    def process_quote_event(self, event: Event) -> None:
        """
        处理报价事件
        
        参数：
            event: 报价事件
        """
        quote: QuoteData = event.data
        self.quotes[quote.vt_quoteid] = quote

        # If quote is active, then update data in dict.
        if quote.is_active():
            self.active_quotes[quote.vt_quoteid] = quote
        # Otherwise, pop inactive quote from in dict
        elif quote.vt_quoteid in self.active_quotes:
            self.active_quotes.pop(quote.vt_quoteid)

    def get_tick(self, vt_symbol: str) -> TickData | None:
        """
        获取行情数据
        
        参数：
            vt_symbol: 合约代码
            
        返回：
            行情数据，如果不存在则返回None
        """
        return self.ticks.get(vt_symbol, None)

    def get_order(self, vt_orderid: str) -> OrderData | None:
        """
        获取委托数据
        
        参数：
            vt_orderid: 委托编号
            
        返回：
            委托数据，如果不存在则返回None
        """
        return self.orders.get(vt_orderid, None)

    def get_trade(self, vt_tradeid: str) -> TradeData | None:
        """
        获取成交数据
        
        参数：
            vt_tradeid: 成交编号
            
        返回：
            成交数据，如果不存在则返回None
        """
        return self.trades.get(vt_tradeid, None)

    def get_position(self, vt_positionid: str) -> PositionData | None:
        """
        获取持仓数据
        
        参数：
            vt_positionid: 持仓编号
            
        返回：
            持仓数据，如果不存在则返回None
        """
        return self.positions.get(vt_positionid, None)

    def get_account(self, vt_accountid: str) -> AccountData | None:
        """
        获取账户数据
        
        参数：
            vt_accountid: 账户编号
            
        返回：
            账户数据，如果不存在则返回None
        """
        return self.accounts.get(vt_accountid, None)

    def get_contract(self, vt_symbol: str) -> ContractData | None:
        """
        获取合约数据
        
        参数：
            vt_symbol: 合约代码
            
        返回：
            合约数据，如果不存在则返回None
        """
        return self.contracts.get(vt_symbol, None)

    def get_quote(self, vt_quoteid: str) -> QuoteData | None:
        """
        获取报价数据
        
        参数：
            vt_quoteid: 报价编号
            
        返回：
            报价数据，如果不存在则返回None
        """
        return self.quotes.get(vt_quoteid, None)

    def get_all_ticks(self) -> list[TickData]:
        """
        获取所有行情数据
        
        返回：
            行情数据列表
        """
        return list(self.ticks.values())

    def get_all_orders(self) -> list[OrderData]:
        """
        获取所有委托数据
        
        返回：
            委托数据列表
        """
        return list(self.orders.values())

    def get_all_trades(self) -> list[TradeData]:
        """
        获取所有成交数据
        
        返回：
            成交数据列表
        """
        return list(self.trades.values())

    def get_all_positions(self) -> list[PositionData]:
        """
        获取所有持仓数据
        
        返回：
            持仓数据列表
        """
        return list(self.positions.values())

    def get_all_accounts(self) -> list[AccountData]:
        """
        获取所有账户数据
        
        返回：
            账户数据列表
        """
        return list(self.accounts.values())

    def get_all_contracts(self) -> list[ContractData]:
        """
        获取所有合约数据
        
        返回：
            合约数据列表
        """
        return list(self.contracts.values())

    def get_all_quotes(self) -> list[QuoteData]:
        """
        获取所有报价数据
        
        返回：
            报价数据列表
        """
        return list(self.quotes.values())

    def get_all_active_orders(self) -> list[OrderData]:
        """
        获取所有活动委托数据
        
        返回：
            活动委托数据列表
        """
        return list(self.active_orders.values())

    def get_all_active_quotes(self) -> list[QuoteData]:
        """
        获取所有活动报价数据
        
        返回：
            活动报价数据列表
        """
        return list(self.active_quotes.values())

    def update_order_request(self, req: OrderRequest, vt_orderid: str, gateway_name: str) -> None:
        """
        更新委托请求
        
        参数：
            req: 委托请求
            vt_orderid: 委托编号
            gateway_name: 交易接口名称
        """
        converter: OffsetConverter | None = self.get_converter(gateway_name)
        if converter:
            converter.update_order_request(req, vt_orderid)

    def convert_order_request(
        self,
        req: OrderRequest,
        gateway_name: str,
        lock: bool,
        net: bool = False
    ) -> list[OrderRequest]:
        """
        转换委托请求
        
        参数：
            req: 委托请求
            gateway_name: 交易接口名称
            lock: 是否锁定
            net: 是否净仓
            
        返回：
            转换后的委托请求列表
        """
        converter: OffsetConverter | None = self.get_converter(gateway_name)
        if converter:
            return converter.convert_order_request(req, lock, net)
        else:
            return [req]

    def get_converter(self, gateway_name: str) -> OffsetConverter | None:
        """
        获取委托请求转换器
        
        参数：
            gateway_name: 交易接口名称
            
        返回：
            委托请求转换器，如果不存在则返回None
        """
        return self.converters.get(gateway_name, None)


class EmailEngine(BaseEngine):
    """
    邮件引擎
    
    负责：
    1. 发送邮件通知
    2. 异步处理邮件发送
    3. 支持自定义邮件接收者
    """

    def __init__(self, main_engine: MainEngine, event_engine: EventEngine) -> None:
        """
        初始化邮件引擎
        
        参数：
            main_engine: 主引擎实例
            event_engine: 事件引擎实例
        """
        super().__init__(main_engine, event_engine, "email")

        self.thread: Thread | None = None
        self.queue: Queue = Queue()
        self.active: bool = False

    def send_email(self, subject: str, content: str, receiver: str | None = None) -> None:
        """
        发送邮件
        
        参数：
            subject: 邮件主题
            content: 邮件内容
            receiver: 接收者邮箱，如果为None则使用默认接收者
        """
        # 如果没有指定接收者，使用默认接收者
        if not receiver:
            receiver = SETTINGS["email.receiver"]

        msg: EmailMessage = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = SETTINGS["email.sender"]
        msg["To"] = receiver
        msg.set_content(content)

        self.queue.put(msg)

    def run(self) -> None:
        """
        运行邮件发送线程
        """
        while self.active:
            try:
                msg: EmailMessage = self.queue.get(block=True, timeout=1)
                
                # 获取邮件配置
                server: str = SETTINGS["email.server"]
                port: int = SETTINGS["email.port"]  
                username: str = SETTINGS["email.username"]
                password: str = SETTINGS["email.password"]
                
                try:
                    with smtplib.SMTP_SSL(server, port) as smtp:
                        smtp.login(username, password)
                        smtp.send_message(msg)
                        smtp.close()
                except Exception:
                    log_msg: str = _("邮件发送失败: {}").format(traceback.format_exc())
                    self.main_engine.write_log(log_msg, "EMAIL")
            except Empty:
                pass

    def start(self) -> None:
        """
        启动邮件引擎
        """
        self.active = True
        self.thread = Thread(target=self.run)
        self.thread.start()

    def close(self) -> None:
        """
        关闭邮件引擎
        """
        self.active = False
        if self.thread:
            self.thread.join()
