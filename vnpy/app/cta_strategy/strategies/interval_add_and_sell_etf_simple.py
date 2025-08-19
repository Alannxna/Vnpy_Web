"""
区间定投ETF策略 - 简化版本

策略核心思想：
1. 信号源：上证指数（000001.SSE），用于判断市场点位和触发交易决策
2. 交易标的：虚拟ETF（999999.SSE），实际执行买卖操作
3. 买入逻辑：当指数跨越5的倍数点位时，在对应ETF价格买入
4. 卖出逻辑：当ETF价格盈利达到设定比例时，立即卖出
5. 风险控制：每天每个点位只买一次，防止过度集中

买入策略：
- 2600以下：快速买入5份，最多35份
- 2600-3000：中速买入3份，最多18份
- 3000-3200：慢速买入2份，最多18份
- 3200以上：保守买入1份，最多9份
"""
from vnpy_ctastrategy import CtaTemplate, BarData
import datetime
from typing import Dict, List, Set, Tuple
from vnpy.trader.constant import Exchange, Interval


def get_buy_params(index_price: float, etf_low_level: int = 1000, etf_high_level: int = 4000) -> Tuple[int, int]:
    """
    根据指数点位获取买入参数
    """
    # 检查是否在允许的区间内
    if index_price < etf_low_level or index_price > etf_high_level:
        return 0, 0  # 超出区间，不买入
    
    # 新的区间划分逻辑
    if index_price < 2600:
        return 5, 35      # 2600以下：快速买入5份，最多35份
    elif 2600 <= index_price < 3000:
        return 3, 18      # 2600-3000：中速买入3份，最多18份
    elif 3000 <= index_price < 3200:
        return 2, 18      # 3000-3200：慢速买入2份，最多18份
    elif 3200 <= index_price <= etf_high_level:
        return 1, 9       # 3200以上：保守买入1份，最多9份
    else:
        return 0, 0       # 其他点位：不买入


class IntervalAddAndSellETFSimpleStrategy(CtaTemplate):
    """
    区间定投ETF策略 - 简化版本
    """
    author = "Alan"

    # --- 策略参数 ---
    A_volume: int = 1000        # 每份对应的交易数量
    signal_symbol: str = "000001.SSE"   # 信号合约代码
    trade_symbol: str = "999999.SSE"    # 交易合约代码
    etf_low_level: int = 1000   # ETF最低点位
    etf_high_level: int = 4000  # ETF最高点位
    profit_ratio: float = 0.01  # 止盈比例

    # `parameters`列表告诉框架哪些变量是策略参数，以便在UI中显示
    parameters = ["A_volume", "signal_symbol", "trade_symbol", 
                  "etf_low_level", "etf_high_level", "profit_ratio"]
    # `variables`列表告诉框架哪些变量是策略内部状态变量，可以在UI上监控它们的变化
    variables = ["buy_records", "pos_A"]

    def __init__(self, cta_engine, strategy_name, vt_symbol, setting):
        """
        策略对象初始化，设置参数、变量、数据结构。
        """
        super().__init__(cta_engine, strategy_name, vt_symbol, setting)
        self.index_bar_dict = {}  # 存储上证指数K线数据
        self.buy_records = []     # 买入记录
        self.pos_A = 0           # 当前持仓份数
        self.daily_bought_levels = set()  # 当日已买点位集合
        self.current_date = None

    def on_init(self):
        """
        策略初始化回调
        """
        self.write_log("策略初始化")
        self.write_log(f"订阅交易合约: {self.trade_symbol}")
        self.write_log("策略初始化完成")

    def on_start(self):
        """
        策略启动回调，重置策略状态。
        """
        self.buy_records = []
        self.pos_A = 0
        self.daily_bought_levels = set()
        self.current_date = None
        self.write_log("策略启动，状态已重置")

    def on_stop(self):
        """
        策略停止回调。
        """
        self.write_log("策略停止")

    def on_bar(self, bar: BarData):
        """
        以ETF（999999.SSE）K线驱动，根据bar.datetime查找同一时刻的上证指数K线，做买卖决策
        """
        # 1. 获取指数信号数据
        if bar.vt_symbol != self.trade_symbol:
            return
            
        # 模拟指数数据（简化版本）
        index_price = bar.close_price * 3000  # 假设ETF价格与指数点位的关系
        
        # 2. 更新日期和重置已买点位
        date = bar.datetime.date()
        if self.current_date != date:
            self.daily_bought_levels = set()
            self.current_date = date
        
        # 3. 生成买入信号 - 基于5的倍数点位
        index_high = int(index_price + 10)  # 模拟指数高低点
        index_low = int(index_price - 10)
        
        # 找到5的倍数点位范围
        start_level = (index_low // 5) * 5  # 向下取整到最近的5的倍数
        end_level = ((index_high // 5) + 1) * 5  # 向上取整到最近的5的倍数
        
        self.write_log(f"点位范围: {index_low}-{index_high}, 5倍数范围: {start_level}-{end_level}")
        
        # 对每个5的倍数点位判断是否买入
        for level in range(start_level, end_level + 1, 5):
            if level in self.daily_bought_levels:
                continue  # 今天已经买过这个点位了
                
            # 获取该点位的买入参数
            buy_A, max_A = get_buy_params(level, self.etf_low_level, self.etf_high_level)
            
            if buy_A > 0 and self.pos_A < max_A:
                self.write_log(f"点位{level}: buy_A={buy_A}, max_A={max_A}, 当前持仓={self.pos_A}")
                
                # 计算ETF价格
                etf_price = round(level / 3000, 4)
                
                # 执行买入
                volume = buy_A * self.A_volume
                self.buy(etf_price, volume)
                
                # 记录买入信息
                self.buy_records.append({
                    "buy_price": etf_price,
                    "buy_date": date,
                    "A": buy_A,
                    "volume": volume,
                    "status": "open",
                    "level": level
                })
                
                # 更新状态
                self.pos_A += buy_A
                self.daily_bought_levels.add(level)
                
                self.write_log(f"买入成功: 点位={level}, ETF价格={etf_price}, 数量={volume}")
        
        # 4. 生成卖出信号
        current_etf_price = bar.close_price
        sell_signals = []
        
        for record in self.buy_records:
            if record["status"] == "closed":
                continue
                
            # 计算盈利比例
            profit_ratio_calc = (current_etf_price - record["buy_price"]) / record["buy_price"]
            
            # 检查是否满足止盈条件
            if profit_ratio_calc >= self.profit_ratio:
                sell_signals.append(record)
        
        # 5. 执行卖出操作
        for record in sell_signals:
            self.sell(record["buy_price"], record["volume"])
            record["status"] = "closed"
            self.pos_A -= record["A"]
            self.write_log(f"卖出成功: ETF价格={record['buy_price']}, 数量={record['volume']}")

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