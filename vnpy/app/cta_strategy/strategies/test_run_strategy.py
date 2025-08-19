"""
测试区间定投ETF策略的运行逻辑

这个脚本用于测试策略在实际运行中的买卖逻辑，包括：
1. 数据加载和匹配
2. 买卖信号生成
3. 交易执行
4. 状态更新
"""
import csv
from datetime import datetime
from vnpy.trader.database import get_database
from vnpy.trader.constant import Exchange, Interval
from vnpy_ctastrategy import BarData

# 导入策略类和Func模块中的函数
from interval_add_and_sell_etf import IntervalAddAndSellETFStrategy
from Func.data_functions import load_index_bar_data

def test_strategy_three_days():
    """测试策略前三天的买卖逻辑"""
    print("=== 开始测试策略前三天的买卖逻辑 ===")
    
    # 创建CSV文件用于记录详细日志
    csv_filename = "strategy_test_log.csv"
    csv_data = []
    
    # 实例化策略对象，参数与回测界面一致
    strategy = IntervalAddAndSellETFStrategy(
        cta_engine=None,
        strategy_name="test_three_days",
        vt_symbol="999999.SSE",
        setting={
            "fast_size": 3,
            "mid_size": 2,
            "slow_size": 1,
            "A_volume": 1000,  # 改为1000，便于观察
            "signal_symbol": "000001.SSE",
            "trade_symbol": "999999.SSE",
        }
    )
    
    # 重写write_log方法，将日志同时输出到控制台和TXT文件
    log_txt_filename = "strategy_debug_log.txt"
    def custom_write_log(msg):
        # 控制台输出
        print(msg)
        # 追加写入TXT日志
        with open(log_txt_filename, 'a', encoding='utf-8') as f:
            f.write(msg + '\n')
        # 解析日志消息，提取关键信息
        if "信号源:" in msg:
            # 解析信号源信息
            parts = msg.split("信号源: ")[1].split(", ")
            time_str = parts[0].split("=")[1]
            high_price = parts[1].split("=")[1]
            low_price = parts[2].split("=")[1]
            
            csv_data.append({
                "时间": time_str,
                "指数最高价": high_price,
                "指数最低价": low_price,
                "ETF收盘价": "",
                "当前持仓": "",
                "信号匹配": "",
                "指数时间": "",
                "指数收盘价": "",
                "买入操作": "",
                "卖出操作": "",
                "备注": ""
            })
        elif "点位范围:" in msg:
            # 解析点位范围信息
            if csv_data:
                csv_data[-1]["备注"] = "点位范围: " + msg.split("点位范围: ")[1]
        elif "点位" in msg and "buy_A=" in msg:
            # 解析点位买入信息
            if csv_data:
                csv_data[-1]["买入操作"] = msg
        elif "买入成功:" in msg:
            # 解析买入成功信息
            if csv_data:
                csv_data[-1]["买入操作"] = msg.split("买入成功: ")[1]
        elif "卖出成功:" in msg:
            # 解析卖出成功信息
            if csv_data:
                csv_data[-1]["卖出操作"] = msg.split("卖出成功: ")[1]
        elif "资金不足" in msg:
            # 解析资金不足信息
            if csv_data:
                csv_data[-1]["买入操作"] = "资金不足，跳过"
        elif "价格校验:" in msg:
            # 解析价格校验信息
            if csv_data:
                csv_data[-1]["备注"] = "价格校验: " + msg.split("价格校验: ")[1]
    strategy.write_log = custom_write_log
    
    # 测试前三天的数据
    # 使用2024年的数据，确保数据库中有数据
    start_date = datetime(2024, 1, 1).date()
    end_date = datetime(2024, 1, 4).date()  # 测试前3天
    
    start_dt = datetime.combine(start_date, datetime.min.time())
    end_dt = datetime.combine(end_date, datetime.max.time())
    
    print(f"测试时间范围: {start_date} 到 {end_date}")
    
    # 加载指数数据 - 使用Func模块中的函数
    print("\n正在加载指数数据...")
    strategy.index_bar_dict = load_index_bar_data(
        cta_engine=strategy.cta_engine,
        symbol="000001",
        start_date=start_dt,
        end_date=end_dt
    )
    print(f"指数数据加载完成，共{len(strategy.index_bar_dict)}条记录")
    
    # 加载ETF数据
    print("\n正在加载ETF数据...")
    db = get_database()
    etf_bars = db.load_bar_data(
        symbol="999999",
        exchange=Exchange.SSE,
        interval=Interval.MINUTE,
        start=start_dt,
        end=end_dt
    )
    print(f"ETF数据加载完成，共{len(etf_bars)}条记录")
    
    # 启动策略
    print("\n启动策略...")
    strategy.on_start()
    
    # 模拟K线驱动
    print("\n开始模拟K线驱动...")
    total_bars = len(etf_bars)
    
    for i, bar in enumerate(etf_bars):
        if i % 100 == 0:
            print(f"处理进度: {i}/{total_bars} ({i/total_bars*100:.1f}%)")
        
        # 调用on_bar方法
        strategy.on_bar(bar)
    
    print(f"\n处理完成，共处理{total_bars}个K线")
    
    # 输出交易统计
    print("\n=== 交易统计 ===")
    print(f"总K线数量: {total_bars}")
    print(f"买入次数: {len(strategy.buy_records)}")
    
    # 统计卖出次数
    sold_count = sum(1 for record in strategy.buy_records if record.get("status") == "closed")
    print(f"卖出次数: {sold_count}")
    
    # 输出买入记录详情
    print("\n=== 买入记录详情 ===")
    for i, record in enumerate(strategy.buy_records, 1):
        status = "已卖出" if record.get("status") == "closed" else "持仓中"
        print(f"{i}. 买入价: {record['buy_price']}, 买入日期: {record['buy_date']}, "
              f"份数: {record['A']}, 数量: {record['volume']}, 状态: {status}")
    
    # 计算盈亏明细
    print("\n=== 盈亏明细（含手续费和滑点） ===")
    total_pnl = 0
    for record in strategy.buy_records:
        if record.get("status") == "closed":
            buy_price = record["buy_price"]
            sell_price = record["sell_price"]
            volume = record["volume"]
            pnl = (sell_price - buy_price) * volume
            total_pnl += pnl
            print(f"买入价: {buy_price}, 卖出价: {sell_price}, 数量: {volume}, 盈亏: {pnl:.2f} 元")
    
    print(f"\n=== 总收益（含手续费和滑点） ===")
    print(f"总盈亏: {total_pnl:.2f} 元")
    
    # 计算资金占用
    max_position_value = 0
    for record in strategy.buy_records:
        if record.get("status") != "closed":
            position_value = record["buy_price"] * record["volume"]
            max_position_value = max(max_position_value, position_value)
    
    print(f"\n=== 资金占用统计 ===")
    print(f"最大持仓市值: {max_position_value:.2f} 元")
    print(f"最大资金占用比率: {max_position_value/20000*100:.2f}%")
    
    # 输出当前持仓状态
    print(f"\n=== 当前持仓状态 ===")
    for i, record in enumerate(strategy.buy_records, 1):
        if record.get("status") != "closed":
            print(f"{i}. 买入价: {record['buy_price']}, 买入日期: {record['buy_date']}, "
                  f"份数: {record['A']}, 数量: {record['volume']}")
    
    # 重新启用CSV输出
    with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
        if csv_data:
            fieldnames = csv_data[0].keys()
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv_data)
    print(f"CSV文件已生成: {csv_filename}")
    print(f"共记录 {len(csv_data)} 条详细日志")
    
    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    test_strategy_three_days()