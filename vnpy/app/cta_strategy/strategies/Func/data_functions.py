"""
数据处理功能函数模块

包含区间定投ETF策略的数据处理相关函数，按功能分组：

1. 数据加载函数：
   - load_index_bar_data: 从数据库加载指数K线数据
   - load_index_bar_data_with_defaults: 带默认时间的指数数据加载

2. 数据查询函数：
   - get_bar_data_info: 获取K线数据的基本信息
   - get_bar_at_time: 获取指定时间点的K线数据

3. 数据过滤函数：
   - filter_bars_by_date_range: 按日期范围过滤K线数据

这些函数可以从主策略类中独立使用，便于代码复用和测试。
"""
import datetime
from typing import Dict, Any, Optional, Tuple
from vnpy.trader.constant import Exchange, Interval
from vnpy.trader.database import get_database
from vnpy.trader.object import BarData


# ==================== 数据加载函数 ====================

def load_index_bar_data(cta_engine, symbol: str = "000001", 
                       exchange: Exchange = Exchange.SSE,
                       interval: Interval = Interval.MINUTE,
                       start_date: Optional[datetime.datetime] = None,
                       end_date: Optional[datetime.datetime] = None) -> Dict[datetime.datetime, BarData]:
    """
    从MySQL数据库加载指数K线数据
    
    参数:
    - cta_engine: CTA策略引擎对象
    - symbol: 合约代码，默认为"000001"（上证指数）
    - exchange: 交易所，默认为SSE
    - interval: K线周期，默认为MINUTE
    - start_date: 开始日期，如果为None则从cta_engine获取
    - end_date: 结束日期，如果为None则从cta_engine获取
    
    返回:
    - index_bar_dict: 指数K线数据字典，key为datetime，value为BarData
    
    逻辑说明：
    - 从数据库加载指定合约的K线数据
    - 时间范围优先级：参数传入 > cta_engine设置 > 抛出异常
    - 返回以datetime为key的字典，便于快速查找
    """
    # 获取时间范围，优先级：参数 > cta_engine > 异常
    if start_date is None:
        start_date = getattr(cta_engine, "data_start_date", None)
        if start_date is None:
            raise ValueError("未指定开始日期，请在参数中传入start_date或在cta_engine中设置data_start_date")
    
    if end_date is None:
        end_date = getattr(cta_engine, "data_end_date", None)
        if end_date is None:
            raise ValueError("未指定结束日期，请在参数中传入end_date或在cta_engine中设置data_end_date")
    
    # 确保时区一致性
    if start_date.tzinfo is None:
        start_date = start_date.replace(tzinfo=datetime.timezone.utc)
    if end_date.tzinfo is None:
        end_date = end_date.replace(tzinfo=datetime.timezone.utc)
    
    # 从数据库加载数据
    db = get_database()
    bars = db.load_bar_data(
        symbol=symbol,
        exchange=exchange,
        interval=interval,
        start=start_date,
        end=end_date
    )
    
    # 转换为字典格式
    index_bar_dict = {}
    for bar in bars:
        index_bar_dict[bar.datetime] = bar
    
    return index_bar_dict


def load_index_bar_data_with_defaults(cta_engine, symbol: str = "000001", 
                                     exchange: Exchange = Exchange.SSE,
                                     interval: Interval = Interval.MINUTE,
                                     start_date: Optional[datetime.datetime] = None,
                                     end_date: Optional[datetime.datetime] = None,
                                     default_start_date: Optional[datetime.datetime] = None,
                                     default_end_date: Optional[datetime.datetime] = None) -> Dict[datetime.datetime, BarData]:
    """
    从MySQL数据库加载指数K线数据（带默认时间）
    
    参数:
    - cta_engine: CTA策略引擎对象
    - symbol: 合约代码，默认为"000001"（上证指数）
    - exchange: 交易所，默认为SSE
    - interval: K线周期，默认为MINUTE
    - start_date: 开始日期，优先级最高
    - end_date: 结束日期，优先级最高
    - default_start_date: 默认开始日期，当start_date为None时使用
    - default_end_date: 默认结束日期，当end_date为None时使用
    
    返回:
    - index_bar_dict: 指数K线数据字典，key为datetime，value为BarData
    
    逻辑说明：
    - 时间范围优先级：参数传入 > cta_engine设置 > 默认值 > 异常
    - 提供向后兼容性，同时保持灵活性
    """
    # 设置默认值
    if default_start_date is None:
        default_start_date = datetime.datetime(2023, 1, 1)
    if default_end_date is None:
        default_end_date = datetime.datetime(2025, 1, 1)
    
    # 如果参数中没有指定时间，使用默认值
    if start_date is None:
        start_date = default_start_date
    if end_date is None:
        end_date = default_end_date
    
    return load_index_bar_data(cta_engine, symbol, exchange, interval, start_date, end_date)


# ==================== 数据查询函数 ====================

def get_available_date_range(cta_engine, symbol: str = "000001", 
                            exchange: Exchange = Exchange.SSE,
                            interval: Interval = Interval.MINUTE) -> Tuple[Optional[datetime.datetime], Optional[datetime.datetime]]:
    """
    获取数据库中指定合约的可用日期范围
    
    参数:
    - cta_engine: CTA策略引擎对象
    - symbol: 合约代码，默认为"000001"（上证指数）
    - exchange: 交易所，默认为SSE
    - interval: K线周期，默认为MINUTE
    
    返回:
    - start_date: 最早可用日期
    - end_date: 最晚可用日期
    
    逻辑说明：
    - 查询数据库获取指定合约的所有数据
    - 返回最早和最晚的日期
    - 如果没有数据，返回(None, None)
    """
    try:
        # 从数据库加载数据（使用一个很大的时间范围）
        db = get_database()
        bars = db.load_bar_data(
            symbol=symbol,
            exchange=exchange,
            interval=interval,
            start=datetime.datetime(2000, 1, 1),  # 使用很早的开始日期
            end=datetime.datetime(2030, 12, 31)    # 使用很晚的结束日期
        )
        
        if not bars:
            return None, None
        
        # 找到最早和最晚的日期
        dates = [bar.datetime for bar in bars]
        start_date = min(dates)
        end_date = max(dates)
        
        return start_date, end_date
        
    except Exception as e:
        print(f"获取可用日期范围时出错: {e}")
        return None, None


def get_bar_data_info(index_bar_dict: Dict[datetime.datetime, BarData]) -> Dict[str, Any]:
    """
    获取K线数据的基本信息
    
    参数:
    - index_bar_dict: K线数据字典
    
    返回:
    - info: 包含数据基本信息的字典，包括：
        - count: 数据条数
        - start_date: 开始日期
        - end_date: 结束日期
        - symbols: 合约代码集合
    """
    if not index_bar_dict:
        return {
            "count": 0,
            "start_date": None,
            "end_date": None,
            "symbols": set()
        }
    
    # 获取所有日期并排序
    dates = list(index_bar_dict.keys())
    dates.sort()
    
    info = {
        "count": len(index_bar_dict),
        "start_date": dates[0] if dates else None,
        "end_date": dates[-1] if dates else None,
        "symbols": set()
    }
    
    # 收集所有合约代码
    for bar in index_bar_dict.values():
        info["symbols"].add(bar.symbol)
    
    return info


def get_bar_at_time(index_bar_dict: Dict[datetime.datetime, BarData],
                    target_datetime: datetime.datetime,
                    tolerance_seconds: int = 60) -> Optional[BarData]:
    """
    获取指定时间点的K线数据，支持时间容差
    
    参数:
    - index_bar_dict: K线数据字典
    - target_datetime: 目标时间
    - tolerance_seconds: 时间容差（秒），默认为60秒
    
    返回:
    - bar: 匹配的K线数据，如果未找到则返回None
    
    逻辑说明：
    - 首先尝试精确匹配时间
    - 如果未找到，在容差范围内查找最接近的K线
    - 返回最接近的K线数据
    """
    # 精确匹配
    if target_datetime in index_bar_dict:
        return index_bar_dict[target_datetime]
    
    # 在容差范围内查找最接近的K线
    closest_bar = None
    min_diff = float('inf')
    
    for dt, bar in index_bar_dict.items():
        diff = abs((dt - target_datetime).total_seconds())
        if diff <= tolerance_seconds and diff < min_diff:
            min_diff = diff
            closest_bar = bar
    
    return closest_bar


# ==================== 数据过滤函数 ====================

def filter_bars_by_date_range(index_bar_dict: Dict[datetime.datetime, BarData],
                             start_date: datetime.datetime,
                             end_date: datetime.datetime) -> Dict[datetime.datetime, BarData]:
    """
    按日期范围过滤K线数据
    
    参数:
    - index_bar_dict: 原始K线数据字典
    - start_date: 开始日期
    - end_date: 结束日期
    
    返回:
    - filtered_dict: 过滤后的K线数据字典
    
    逻辑说明：
    - 遍历原始数据，保留在指定日期范围内的K线
    - 返回过滤后的数据字典
    """
    filtered_dict = {}
    for dt, bar in index_bar_dict.items():
        if start_date <= dt <= end_date:
            filtered_dict[dt] = bar
    
    return filtered_dict 