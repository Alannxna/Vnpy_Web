"""
交易功能函数模块

包含区间定投ETF策略的核心交易逻辑函数，按功能分组：

1. 参数计算函数：
   - get_buy_params: 根据指数点位获取买入参数

2. 信号生成函数：
   - generate_buy_signals: 生成买入信号
   - generate_sell_signals: 生成卖出信号

3. 状态更新函数：
   - update_buy_records_after_sell: 更新买入记录状态

4. 价格校验函数：
   - check_etf_price_valid: 校验ETF价格有效性
   - check_etf_price_valid_method: 价格校验方法包装器

5. 历史函数（保留兼容性）：
   - buy_logic: 买入逻辑函数（已废弃，建议使用generate_buy_signals）
   - sell_logic: 卖出逻辑函数（已废弃，建议使用generate_sell_signals）

这些函数可以从主策略类中独立使用，便于代码复用和测试。
"""
from typing import Dict, List, Set, Tuple, Any, Optional, Callable
from vnpy.trader.object import BarData


# ==================== 参数计算函数 ====================

def get_buy_params(fast_size: int, mid_size: int, slow_size: int, index_price: float,
                   etf_low_level: int = 1000, etf_high_level: int = 4000) -> Tuple[int, int]:
    """
    根据指数点位获取买入参数
    
    参数:
    - fast_size: 快速买入份数（已废弃，保留兼容性）
    - mid_size: 中速买入份数（已废弃，保留兼容性）
    - slow_size: 慢速买入份数（已废弃，保留兼容性）
    - index_price: 当前指数点位
    - etf_low_level: ETF最低点位，低于此点位不买入
    - etf_high_level: ETF最高点位，高于此点位不买入
    
    返回:
    - buy_A: 本次买入的份数
    - max_A: 该价格区间的最大持仓份数
    
    逻辑说明：
    - 2600以下：快速买入5份，最多35份
    - 2600-3000：中速买入3份，最多18份
    - 3000-3200：慢速买入2份，最多18份
    - 3200以上：保守买入1份，最多9份
    - 支持自定义ETF区间范围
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


# ==================== 价格校验函数 ====================

def check_etf_price_valid(etf_price: float, current_bar: Optional[BarData] = None, 
                         trade_symbol: str = "999999.SSE", 
                         get_data_func: Optional[Callable] = None, 
                         write_log_func: Optional[Callable] = None) -> bool:
    """
    校验ETF价格是否在ETF的最高和最低价格之间
    
    参数:
    - etf_price: 要校验的ETF价格
    - current_bar: 当前K线数据，如果为None则尝试获取
    - trade_symbol: 交易合约代码
    - get_data_func: 获取数据的函数，用于获取ETF K线数据
    - write_log_func: 日志输出函数
    
    返回:
    - bool: True表示价格有效，False表示价格无效
    
    逻辑说明：
    - 获取当前ETF的K线数据
    - 检查etf_price是否在ETF的最高价和最低价之间
    - 如果无法获取ETF数据，则默认返回True
    """
    try:
        # 优先使用传入的K线数据
        if current_bar:
            etf_high = current_bar.high_price
            etf_low = current_bar.low_price
            return etf_low <= etf_price <= etf_high
        
        # 如果没有传入K线数据，尝试获取ETF数据
        if get_data_func:
            etf_bar = get_data_func(trade_symbol)
            if etf_bar:
                etf_high = etf_bar.high_price
                etf_low = etf_bar.low_price
                # 检查价格是否在区间内
                return etf_low <= etf_price <= etf_high
        
        # 如果无法获取ETF数据，默认返回True
        return True
    except Exception as e:
        if write_log_func:
            write_log_func(f"获取ETF数据时发生异常: {e}, 合约: {trade_symbol}")
        return True


def check_etf_price_valid_method(etf_price: float, current_bar: Optional[BarData] = None, 
                                trade_symbol: str = "999999.SSE", 
                                get_data_func: Optional[Callable] = None, 
                                write_log_func: Optional[Callable] = None) -> bool:
    """
    校验ETF价格是否在ETF的最高和最低价格之间（方法包装器）
    
    参数:
    - etf_price: 要校验的ETF价格
    - current_bar: 当前K线数据，如果为None则尝试获取
    - trade_symbol: 交易合约代码
    - get_data_func: 获取数据的函数，用于获取ETF K线数据
    - write_log_func: 日志输出函数
    
    返回:
    - bool: True表示价格有效，False表示价格无效
    """
    return check_etf_price_valid(etf_price, current_bar, trade_symbol, get_data_func, write_log_func)


# ==================== 信号生成函数 ====================

def generate_buy_signals(index_bar: BarData, buy_A: int, max_A: int, 
                        pos_A: int, daily_bought_levels: Set[int], A_volume: int,
                        check_etf_price_valid_func: Callable, write_log_func: Callable,
                        has_can_buy_func: Optional[Callable] = None, 
                        can_buy_func: Optional[Callable] = None) -> Tuple[int, Set[int], List[Dict]]:
    """
    生成买入信号：遍历level，判断是否可以买入，生成买入信号列表。
    
    参数:
    - index_bar: 指数K线数据
    - buy_A: 买入份数
    - max_A: 最大持仓份数
    - pos_A: 当前持仓份数
    - daily_bought_levels: 当日已买点位集合
    - A_volume: 每份对应的交易数量
    - check_etf_price_valid_func: 价格校验函数
    - write_log_func: 日志输出函数
    - has_can_buy_func: 检查是否有风控函数的函数
    - can_buy_func: 风控函数
    
    返回:
    - new_pos_A: 更新后的持仓份数
    - new_daily_bought_levels: 更新后的已买点位集合
    - buy_signals: 买入信号列表，包含价格和数量信息
    """
    index_high = index_bar.high_price
    index_low = index_bar.low_price
    date = index_bar.datetime.date()
    buy_signals = []
    
    for level in range(int(index_low), int(index_high) + 1):
        level = int(level)
        write_log_func(f"当前已买集合: {daily_bought_levels}\n")
        
        # 检查是否已买过该点位
        if level in daily_bought_levels:
            continue
            
        # 检查是否可以买入
        if buy_A > 0 and pos_A < max_A:
            A = round(level / 3000, 4)
            
            # 风控检查
            if has_can_buy_func and can_buy_func and not can_buy_func(buy_A):
                continue
                
            # 价格校验
            if check_etf_price_valid_func(A, None):  # 这里传入None，因为还没有bar数据
                buy_signals.append({
                    "price": A,
                    "volume": buy_A * A_volume,
                    "buy_date": date,
                    "A": buy_A,
                    "level": level
                })
                pos_A += buy_A
                daily_bought_levels.add(level)
    
    return pos_A, daily_bought_levels, buy_signals


def generate_sell_signals(index_price: float, buy_records: List[Dict], 
                         check_etf_price_valid_func: Callable, 
                         profit_ratio: float = 0.01) -> List[Dict]:
    """
    生成卖出信号：遍历买入记录，判断是否满足止盈条件，生成卖出信号列表。
    
    参数:
    - index_price: 当前指数价格
    - buy_records: 买入记录列表
    - check_etf_price_valid_func: 价格校验函数
    - profit_ratio: 止盈比例，默认为0.01（1%）
    
    返回:
    - sell_signals: 卖出信号列表，包含价格和数量信息
    """
    current_level = int(index_price)
    current_etf_price = round(current_level / 3000, 4)
    sell_signals = []
    
    for record in buy_records:
        # 跳过已关闭的记录
        if record["status"] == "closed":
            continue
            
        # 计算盈利比例
        profit_ratio_calc = (current_etf_price - record["buy_price"]) / record["buy_price"]
        
        # 检查是否满足止盈条件
        if profit_ratio_calc >= profit_ratio:
            if check_etf_price_valid_func(current_etf_price, None):  # 这里传入None，因为还没有bar数据
                sell_signals.append({
                    "price": current_etf_price,
                    "volume": record["volume"],
                    "record": record
                })
    
    return sell_signals


# ==================== 状态更新函数 ====================

def update_buy_records_after_sell(sell_signals: List[Dict], buy_records: List[Dict], pos_A: int) -> Tuple[int, List[Dict]]:
    """
    更新买入记录：根据卖出信号更新买入记录状态。
    
    参数:
    - sell_signals: 卖出信号列表
    - buy_records: 买入记录列表
    - pos_A: 当前持仓份数
    
    返回:
    - new_pos_A: 更新后的持仓份数
    - updated_records: 更新后的买入记录列表
    
    逻辑说明：
    - 遍历卖出信号，找到对应的买入记录
    - 将匹配的买入记录状态更新为"closed"
    - 更新总持仓份数
    """
    new_pos_A = pos_A
    updated_records = buy_records.copy()
    
    for signal in sell_signals:
        for record in updated_records:
            if (record["buy_price"] == signal["record"]["buy_price"] and 
                record["buy_date"] == signal["record"]["buy_date"] and
                record["A"] == signal["record"]["A"] and
                record["status"] == "open"):
                record["status"] = "closed"
                new_pos_A -= record["A"]
                break
    
    return new_pos_A, updated_records


# ==================== 完整交易逻辑函数 ====================

def process_bar_trading_logic(index_bar: BarData, bar: BarData, strategy_params: Dict, 
                            strategy_state: Dict, buy_func: Callable, sell_func: Callable,
                            write_log_func: Callable) -> Dict:
    # 解包参数
    fast_size = strategy_params['fast_size']
    mid_size = strategy_params['mid_size']
    slow_size = strategy_params['slow_size']
    A_volume = strategy_params['A_volume']
    etf_low_level = strategy_params['etf_low_level']
    etf_high_level = strategy_params['etf_high_level']
    profit_ratio = strategy_params['profit_ratio']
    trade_symbol = strategy_params['trade_symbol']
    
    # 解包状态
    buy_records = strategy_state['buy_records']
    pos_A = strategy_state['pos_A']
    daily_bought_levels = strategy_state['daily_bought_levels']
    current_date = strategy_state['current_date']
    
    # 输出信号源信息
    write_log_func(f"信号源: 时间={index_bar.datetime}, 最高价={index_bar.high_price}, 最低价={index_bar.low_price}\n")
    
    # 更新日期和重置已买点位
    index_price = index_bar.close_price
    date = index_bar.datetime.date()
    if current_date != date:
        daily_bought_levels = set()
        current_date = date
    
    # 生成买入信号 - 基于3的倍数点位
    index_high = int(index_bar.high_price)
    index_low = int(index_bar.low_price)
    
    # 找到3的倍数点位范围
    start_level = (index_low // 3) * 3  # 向下取整到最近的3的倍数
    end_level = ((index_high // 3) + 1) * 3  # 向上取整到最近的3的倍数
    
    write_log_func(f"点位范围: {index_low}-{index_high}, 3倍数范围: {start_level}-{end_level}\n")
    
    # 对每个3的倍数点位判断是否买入
    for level in range(start_level, end_level + 1, 3):
        if level in daily_bought_levels:
            continue  # 今天已经买过这个点位了
            
        # 获取该点位的买入参数
        buy_A, max_A = get_buy_params(
            fast_size, mid_size, slow_size, level,  # 传递点位值，不是收盘价
            etf_low_level, etf_high_level
        )
        
        if buy_A > 0 and pos_A < max_A:
            write_log_func(f"点位{level}: buy_A={buy_A}, max_A={max_A}, 当前持仓={pos_A}\n")
            
            # 计算ETF价格
            etf_price = round(level / 3000, 4)
            
            # 检查价格有效性
            if check_etf_price_valid_method(etf_price, bar, trade_symbol, None, write_log_func):
                # 执行买入
                volume = buy_A * A_volume
                buy_func(etf_price, volume)
                
                # 记录买入信息
                buy_records.append({
                    "buy_price": etf_price,
                    "buy_date": date,
                    "A": buy_A,
                    "volume": volume,
                    "status": "open",
                    "level": level
                })
                
                # 更新状态
                pos_A += buy_A
                daily_bought_levels.add(level)
                
                write_log_func(f"买入成功: 点位={level}, ETF价格={etf_price}, 数量={volume}\n")
    
    # 生成卖出信号
    sell_signals = generate_sell_signals(
        index_price, buy_records, check_etf_price_valid_method, profit_ratio
    )
    
    # 执行卖出操作
    for signal in sell_signals:
        if check_etf_price_valid_method(signal["price"], bar, trade_symbol, None, write_log_func):
            sell_func(signal["price"], signal["volume"])
    
    # 更新买入记录状态
    new_pos_A, updated_records = update_buy_records_after_sell(sell_signals, buy_records, pos_A)
    
    # 返回更新后的状态
    return {
        'buy_records': updated_records,
        'pos_A': new_pos_A,
        'daily_bought_levels': daily_bought_levels,
        'current_date': current_date
    }


def initialize_strategy_state() -> Dict:
    """
    初始化策略状态
    
    返回:
    - state: 初始化的策略状态字典
    """
    return {
        'buy_records': [],
        'pos_A': 0,
        'daily_bought_levels': set(),
        'current_date': None
    }


def reset_strategy_state() -> Dict:
    """
    重置策略状态（用于策略启动时）
    
    返回:
    - state: 重置后的策略状态字典
    """
    return initialize_strategy_state()


# ==================== 历史函数（保留兼容性） ====================

def buy_logic(index_bar: BarData, bar: BarData, buy_A: int, max_A: int, 
              pos_A: int, daily_bought_levels: Set[int], A_volume: int,
              buy_func: Callable, check_etf_price_valid_func: Callable, write_log_func: Callable,
              has_can_buy_func: Optional[Callable] = None, 
              can_buy_func: Optional[Callable] = None) -> Tuple[int, Set[int], List[Dict]]:
    """
    买入逻辑：遍历level，判断是否可以买入，执行买入操作。
    
    注意：此函数已废弃，建议使用generate_buy_signals函数替代。
    
    参数:
    - index_bar: 指数K线数据
    - bar: 当前ETF K线数据
    - buy_A: 买入份数
    - max_A: 最大持仓份数
    - pos_A: 当前持仓份数
    - daily_bought_levels: 当日已买点位集合
    - A_volume: 每份对应的交易数量
    - buy_func: 买入函数
    - check_etf_price_valid_func: 价格校验函数
    - write_log_func: 日志输出函数
    - has_can_buy_func: 检查是否有风控函数的函数
    - can_buy_func: 风控函数
    
    返回:
    - new_pos_A: 更新后的持仓份数
    - new_daily_bought_levels: 更新后的已买点位集合
    - buy_records: 买入记录列表
    """
    index_high = index_bar.high_price
    index_low = index_bar.low_price
    date = index_bar.datetime.date()
    buy_records = []
    
    for level in range(int(index_low), int(index_high) + 1):
        level = int(level)
        write_log_func(f"当前已买集合: {daily_bought_levels}\n")
        
        if level in daily_bought_levels:
            continue
            
        if buy_A > 0 and pos_A < max_A:
            A = round(level / 3000, 4)
            
            if has_can_buy_func and can_buy_func and not can_buy_func(buy_A):
                continue
                
            if check_etf_price_valid_func(A, bar):
                buy_func(A, buy_A * A_volume)
                buy_records.append({
                    "buy_price": A,
                    "buy_date": date,
                    "A": buy_A,
                    "volume": buy_A * A_volume,
                    "status": "open"
                })
                pos_A += buy_A
                daily_bought_levels.add(level)
    
    return pos_A, daily_bought_levels, buy_records


def sell_logic(index_price: float, bar: BarData, buy_records: List[Dict], 
               pos_A: int, sell_func: Callable, check_etf_price_valid_func: Callable) -> Tuple[int, List[Dict]]:
    """
    卖出逻辑：遍历买入记录，判断是否满足止盈条件，执行卖出操作。
    
    注意：此函数已废弃，建议使用generate_sell_signals函数替代。
    
    参数:
    - index_price: 当前指数价格
    - bar: 当前ETF K线数据
    - buy_records: 买入记录列表
    - pos_A: 当前持仓份数
    - sell_func: 卖出函数
    - check_etf_price_valid_func: 价格校验函数
    
    返回:
    - new_pos_A: 更新后的持仓份数
    - updated_buy_records: 更新后的买入记录列表
    """
    current_level = int(index_price)
    current_etf_price = round(current_level / 3000, 4)
    
    for record in buy_records:
        if record["status"] == "closed":
            continue
            
        profit_ratio = (current_etf_price - record["buy_price"]) / record["buy_price"]
        
        if profit_ratio >= 0.01:
            if check_etf_price_valid_func(current_etf_price, bar):
                sell_func(current_etf_price, record["volume"])
            record["status"] = "closed"
            record["sell_price"] = current_etf_price
            pos_A -= record["A"]
            record["volume"] = 0
    
    return pos_A, buy_records 

