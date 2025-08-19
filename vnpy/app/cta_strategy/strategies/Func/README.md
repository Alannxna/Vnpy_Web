# 区间定投ETF策略 - 模块化设计说明

## 文件结构

```
strategies/
├── interval_add_and_sell_etf.py          # 主策略文件
└── Func/                                 # 功能模块目录
    ├── __init__.py                       # 模块初始化文件
    ├── data_functions.py                 # 数据处理函数模块
    ├── trading_functions.py              # 交易逻辑函数模块
    └── README.md                         # 本文档
```

## 调用层次

### 1. 主策略文件 (interval_add_and_sell_etf.py)
**作用**: 策略的主要入口和框架集成
**职责**:
- 继承CtaTemplate，实现vn.py策略框架接口
- 定义策略参数和变量
- 管理策略生命周期（初始化、启动、停止）
- 协调各个功能模块的调用

**主要方法**:
- `on_init()`: 策略初始化，加载数据
- `on_start()`: 策略启动，重置状态
- `on_bar()`: 核心交易逻辑，协调买卖信号生成和执行

### 2. 数据处理模块 (data_functions.py)
**作用**: 负责数据的加载、查询和过滤
**职责**:
- 从数据库加载指数K线数据
- 提供数据查询和过滤功能
- 处理数据格式转换

**核心函数**:
- `load_index_bar_data()`: 加载指数K线数据
- `get_bar_data_info()`: 获取数据基本信息
- `get_bar_at_time()`: 获取指定时间点的数据
- `filter_bars_by_date_range()`: 按日期范围过滤数据

### 3. 交易逻辑模块 (trading_functions.py)
**作用**: 实现核心的交易逻辑和信号生成
**职责**:
- 计算买入参数
- 生成买卖信号
- 校验价格有效性
- 更新交易状态

**核心函数**:
- `get_buy_params()`: 根据指数点位计算买入参数
- `generate_buy_signals()`: 生成买入信号
- `generate_sell_signals()`: 生成卖出信号
- `check_etf_price_valid()`: 校验ETF价格有效性
- `update_buy_records_after_sell()`: 更新买入记录状态

## 调用流程

```
策略启动
    ↓
on_init() → load_index_bar_data() → 加载指数数据
    ↓
on_start() → 重置策略状态
    ↓
on_bar() (每个K线周期)
    ↓
├── 获取指数信号数据
    ↓
├── get_buy_params() → 计算买入参数
    ↓
├── generate_buy_signals() → 生成买入信号
    ↓
├── 执行买入操作 (self.buy())
    ↓
├── generate_sell_signals() → 生成卖出信号
    ↓
├── 执行卖出操作 (self.sell())
    ↓
└── update_buy_records_after_sell() → 更新记录状态
```

## 代码特点

### 1. 模块化设计
- **职责分离**: 每个模块专注于特定功能
- **代码复用**: 函数可以在不同策略中复用
- **易于测试**: 每个函数都可以独立测试

### 2. 清晰的调用层次
- **主策略层**: 负责框架集成和状态管理
- **业务逻辑层**: 负责交易信号生成
- **数据访问层**: 负责数据加载和处理

### 3. 良好的可读性
- **函数命名**: 使用描述性的函数名
- **参数说明**: 详细的参数文档
- **逻辑分组**: 按功能对函数进行分组
- **注释完整**: 每个函数都有详细的说明

### 4. 向后兼容性
- **历史函数**: 保留旧的函数接口
- **渐进升级**: 可以逐步迁移到新接口
- **错误处理**: 完善的异常处理机制

## 使用示例

### 在主策略中使用

```python
# 导入功能模块
from .Func.data_functions import load_index_bar_data
from .Func.trading_functions import (
    get_buy_params, generate_buy_signals, generate_sell_signals
)

class MyStrategy(CtaTemplate):
    def on_init(self):
        # 加载数据
        self.index_bar_dict = load_index_bar_data(self.cta_engine, symbol="000001")
    
    def on_bar(self, bar):
        # 生成交易信号
        buy_A, max_A = get_buy_params(self.fast_size, self.mid_size, self.slow_size, index_price)
        new_pos_A, new_daily_bought_levels, buy_signals = generate_buy_signals(...)
        
        # 执行交易
        for signal in buy_signals:
            self.buy(signal["price"], signal["volume"])
```

### 独立使用功能函数

```python
# 直接使用数据处理函数
from Func.data_functions import load_index_bar_data, get_bar_data_info

# 加载数据
data = load_index_bar_data(cta_engine, symbol="000001")

# 获取数据信息
info = get_bar_data_info(data)
print(f"数据条数: {info['count']}")

# 直接使用交易函数
from Func.trading_functions import get_buy_params

# 计算买入参数
buy_A, max_A = get_buy_params(3, 2, 1, 3000, 1000, 4000)
```

## 扩展建议

### 1. 添加新的数据处理函数
在 `data_functions.py` 中添加新的数据处理逻辑，如：
- 数据预处理函数
- 技术指标计算函数
- 数据验证函数

### 2. 添加新的交易逻辑函数
在 `trading_functions.py` 中添加新的交易逻辑，如：
- 风险管理函数
- 仓位管理函数
- 信号过滤函数

### 3. 创建新的功能模块
根据功能复杂度，可以创建新的模块，如：
- `risk_functions.py`: 风险管理函数
- `indicator_functions.py`: 技术指标函数
- `utils_functions.py`: 工具函数

## 维护说明

### 1. 函数命名规范
- 使用小写字母和下划线
- 函数名要描述其功能
- 避免缩写，使用完整单词

### 2. 参数设计原则
- 提供合理的默认值
- 使用类型注解
- 参数顺序：必需参数 → 可选参数 → 默认参数

### 3. 错误处理
- 使用try-except捕获异常
- 提供有意义的错误信息
- 记录详细的日志信息

### 4. 文档维护
- 及时更新函数文档
- 添加使用示例
- 说明参数含义和返回值

这种模块化设计使得代码结构清晰、易于维护和扩展，同时保持了良好的可读性和可复用性。 