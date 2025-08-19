"""
区间定投ETF策略 - 基于上证指数信号交易虚拟ETF

策略核心思想：
1. 信号源：上证指数（000001.SSE），用于判断市场点位和触发交易决策
2. 交易标的：虚拟ETF（999999.SSE），实际执行买卖操作
3. 买入逻辑：当指数跨越3的倍数点位时，在对应ETF价格买入
4. 卖出逻辑：当ETF价格盈利达到设定比例时，立即卖出
5. 风险控制：每天每个点位只买一次，防止过度集中

买入策略：
- 2600以下：快速买入5份，最多35份
- 2600-3000：中速买入3份，最多18份
- 3000-3200：慢速买入2份，最多18份
- 3200以上：保守买入1份，最多9份

设计优势：
- 指数信号与ETF交易分离，逻辑清晰
- 价格越低买入越多，体现"越跌越买"思想
- 及时止盈，控制风险
- 模块化设计，便于维护和扩展
"""
from vnpy_ctastrategy import CtaTemplate, BarData
import datetime
from vnpy.trader.constant import Exchange, Interval

# 使用相对导入，避免模块识别问题
try:
    from .Func.data_functions import load_index_bar_data, load_index_bar_data_with_defaults, get_bar_data_info, get_available_date_range
    from .Func.trading_functions import (
        process_bar_trading_logic, initialize_strategy_state, reset_strategy_state
    )
except ImportError:
    # 如果相对导入失败，尝试绝对导入
    try:
        from Func.data_functions import load_index_bar_data, load_index_bar_data_with_defaults, get_bar_data_info, get_available_date_range
        from Func.trading_functions import (
            process_bar_trading_logic, initialize_strategy_state, reset_strategy_state
        )
    except ImportError:
        # 如果都失败，使用内联函数（降级方案）
        def load_index_bar_data(cta_engine, symbol, start_date=None, end_date=None):
            return {}
        
        def load_index_bar_data_with_defaults(cta_engine, symbol, start_date=None, end_date=None):
            return {}
        
        def get_bar_data_info(index_bar_dict):
            return {'start_date': None, 'end_date': None}
        
        def get_available_date_range(cta_engine, symbol="000001"):
            return datetime.datetime(2023, 1, 1), datetime.datetime(2024, 12, 31)
        
        def process_bar_trading_logic(index_bar, bar, strategy_params, strategy_state, buy_func, sell_func, write_log_func):
            return strategy_state
        
        def initialize_strategy_state():
            return {'buy_records': [], 'pos_A': 0, 'daily_bought_levels': set(), 'current_date': None}
        
        def reset_strategy_state():
            return {'buy_records': [], 'pos_A': 0, 'daily_bought_levels': set(), 'current_date': None}


class IntervalAddAndSellETFStrategy(CtaTemplate):
    """
    区间定投ETF策略
    
    继承自CtaTemplate，这是vn.py中所有CTA策略的标准基类
    提供交易、日志、数据订阅等核心功能
    """
    author = "Alan"

    # --- 策略参数 ---
    fast_size: int = 3          # 快速买入份数（已废弃，保留兼容性）
    mid_size: int = 2           # 中速买入份数（已废弃，保留兼容性）
    slow_size: int = 1          # 慢速买入份数（已废弃，保留兼容性）
    A_volume: int = 1000        # 每份对应的交易数量
    signal_symbol: str = "000001.SSE"   # 信号合约代码
    trade_symbol: str = "999999.SSE"    # 交易合约代码
    etf_low_level: int = 1000   # ETF最低点位
    etf_high_level: int = 4000  # ETF最高点位
    profit_ratio: float = 0.01  # 止盈比例

    # 买入策略说明：
    # 2600以下：快速买入5份，最多35份
    # 2600-3000：中速买入3份，最多18份  
    # 3000-3200：慢速买入2份，最多18份
    # 3200以上：保守买入1份，最多9份
    # 买入触发：当指数跨越3的倍数点位时触发买入

    # `parameters`列表告诉框架哪些变量是策略参数，以便在UI中显示
    parameters = ["fast_size", "mid_size", "slow_size", "A_volume", "signal_symbol", "trade_symbol", 
                  "etf_low_level", "etf_high_level", "profit_ratio"]
    # `variables`列表告诉框架哪些变量是策略内部状态变量，可以在UI上监控它们的变化
    variables = ["buy_records", "pos_A"]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """
        策略对象初始化，设置参数、变量、数据结构。
        """
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)
        self.index_bar_dict = {}  # 存储上证指数K线数据
        self.strategy_state = initialize_strategy_state()  # 策略状态

    def on_init(self):
        """
        策略初始化回调，加载指数K线数据。
        """
        self.write_log("策略初始化")
        
        # 订阅交易合约
        self.write_log(f"订阅交易合约: {self.trade_symbol}")
        
        # 获取UI设置的日期范围
        start_date = getattr(self.cta_engine, "data_start_date", None)
        end_date = getattr(self.cta_engine, "data_end_date", None)
        
        if start_date and end_date:
            self.write_log(f"使用UI设置的日期范围: {start_date.date()} 到 {end_date.date()}")
        else:
            self.write_log("警告：未找到UI设置的日期范围，将动态获取可用数据范围")
            
            # 动态获取数据库中可用的日期范围
            available_start, available_end = get_available_date_range(self.cta_engine, "000001")
            
            if available_start and available_end:
                # 使用可用数据范围作为默认值
                if not start_date:
                    start_date = available_start
                    self.write_log(f"使用数据库最早可用日期: {start_date.date()}")
                if not end_date:
                    end_date = available_end
                    self.write_log(f"使用数据库最晚可用日期: {end_date.date()}")
            else:
                # 如果无法获取可用范围，使用保守的默认值
                self.write_log("无法获取数据库可用日期范围，使用保守默认值")
                if not start_date:
                    start_date = datetime.datetime(2023, 1, 1)
                    self.write_log(f"使用保守默认开始日期: {start_date.date()}")
                if not end_date:
                    end_date = datetime.datetime(2024, 12, 31)
                    self.write_log(f"使用保守默认结束日期: {end_date.date()}")
        
        # 加载指数数据 - 使用动态获取的日期范围
        self.index_bar_dict = load_index_bar_data(
            self.cta_engine, 
            symbol="000001",
            start_date=start_date,
            end_date=end_date
        )
        
        # 检查数据加载情况
        self.write_log(f"指数数据加载完成，共{len(self.index_bar_dict)}条记录")
        if len(self.index_bar_dict) == 0:
            self.write_log("警告：没有加载到指数数据！")
        else:
            # 显示实际加载的数据范围
            info = get_bar_data_info(self.index_bar_dict)
            if info['start_date'] and info['end_date']:
                self.write_log(f"实际数据范围: {info['start_date'].date()} 到 {info['end_date'].date()}")
        
        self.write_log("策略初始化完成")

    def on_start(self):
        """
        策略启动回调，重置策略状态。
        """
        self.strategy_state = reset_strategy_state()
        # 同步到UI显示的变量
        self.buy_records = self.strategy_state['buy_records']
        self.pos_A = self.strategy_state['pos_A']

    def on_stop(self):
        """
        策略停止回调。
        """
        pass

    def on_bar(self, bar: BarData):
        """
        以ETF（999999.SSE）K线驱动，根据bar.datetime查找同一时刻的上证指数K线，做买卖决策
        """
        # 1. 获取指数信号数据
        if bar.vt_symbol != self.trade_symbol:
            self.write_log(f"跳过非交易合约: {bar.vt_symbol} (期望: {self.trade_symbol})")
            return
            
        # index_bar为当前Min的上证指数Bar
        index_bar = self.index_bar_dict.get(bar.datetime)
        if not index_bar:
            self.write_log(f"未找到对应时间的指数数据: {bar.datetime}")
            return
        
        # 添加调试信息
        self.write_log(f"处理K线: ETF时间={bar.datetime}, 指数时间={index_bar.datetime}")
        self.write_log(f"指数数据: 开={index_bar.open_price}, 高={index_bar.high_price}, 低={index_bar.low_price}, 收={index_bar.close_price}")
        self.write_log(f"ETF数据: 开={bar.open_price}, 高={bar.high_price}, 低={bar.low_price}, 收={bar.close_price}")
        
        # 2. 准备策略参数
        strategy_params = {
            'fast_size': self.fast_size,
            'mid_size': self.mid_size,
            'slow_size': self.slow_size,
            'A_volume': self.A_volume,
            'etf_low_level': self.etf_low_level,
            'etf_high_level': self.etf_high_level,
            'profit_ratio': self.profit_ratio,
            'trade_symbol': self.trade_symbol
        }
        
        # 3. 调用Func模块处理完整交易逻辑
        updated_state = process_bar_trading_logic(
            index_bar=index_bar,
            bar=bar,
            strategy_params=strategy_params,
            strategy_state=self.strategy_state,
            buy_func=self.buy,
            sell_func=self.sell,
            write_log_func=self.write_log
        )
        
        # 4. 更新策略状态
        self.strategy_state = updated_state
        # 同步到UI显示的变量
        self.buy_records = self.strategy_state['buy_records']
        self.pos_A = self.strategy_state['pos_A']

    def on_order(self, order):
        """
        订单状态更新回调
        """
        pass

    def on_trade(self, trade):
        """
        成交回报回调
        """
        pass 