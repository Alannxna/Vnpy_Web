"""
策略数据服务 FastAPI 应用
=======================

端口: 8002
功能: 数据管理、回测分析、技术指标计算
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional
import uvicorn
import asyncio
from datetime import datetime, timedelta
import uuid

from src.models.schemas import (
    APIResponse, ErrorResponse, BacktestRequest, BacktestResult,
    DataDownloadRequest, IndicatorRequest, HealthCheckResponse, ServiceStatus
)
from config.app_config import get_app_config
from src.core.logging import get_logger

settings = get_app_config()
logger = get_logger("strategy_data_api")

# 创建FastAPI应用
app = FastAPI(
    title="VnPy Web - 策略数据服务",
    description="负责数据管理、回测分析和技术指标计算",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 模拟数据存储
historical_data_cache = {}
backtest_results_cache = {}
indicators_cache = {}
service_stats = {
    "start_time": None,
    "data_requests": 0,
    "backtest_count": 0,
    "indicator_calculations": 0
}


# === 启动事件 ===

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info("🚀 策略数据服务启动中...")
    service_stats["start_time"] = datetime.now()
    # 初始化数据源连接
    await initialize_data_sources()
    logger.info("✅ 策略数据服务启动成功")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info("⏹️ 策略数据服务关闭中...")
    logger.info("✅ 策略数据服务已关闭")


async def initialize_data_sources():
    """初始化数据源"""
    try:
        # 模拟初始化各种数据源
        data_sources = ["tushare", "yahoo", "akshare", "local_csv"]
        for source in data_sources:
            logger.debug(f"初始化数据源: {source}")
        logger.info("数据源初始化完成")
    except Exception as e:
        logger.error(f"数据源初始化失败: {e}")


# === 健康检查 ===

@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """健康检查"""
    is_healthy = True  # 简化的健康检查
    
    checks = {
        "service_running": True,
        "data_sources_available": True,
        "backtest_engine_ready": True,
        "indicators_calculator_ready": True,
    }
    
    return HealthCheckResponse(
        healthy=is_healthy,
        service="策略数据服务",
        status=ServiceStatus.RUNNING,
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        checks=checks,
        version=settings.app_version
    )


@app.get("/", response_model=APIResponse)
async def root():
    """根路径"""
    uptime = 0
    if service_stats["start_time"]:
        uptime = (datetime.now() - service_stats["start_time"]).total_seconds()
    
    return APIResponse(
        success=True,
        message="策略数据服务运行正常",
        data={
            "service": "策略数据服务",
            "version": "1.0.0",
            "features": ["历史数据", "实时数据", "回测分析", "技术指标", "数据下载"],
            "uptime_seconds": int(uptime),
            "stats": service_stats
        }
    )


# === 历史数据API ===

@app.get("/api/v1/data/historical/{symbol}", response_model=APIResponse)
async def get_historical_data(
    symbol: str,
    exchange: str,
    start_date: str,
    end_date: str,
    interval: str = "1m"
):
    """获取历史数据"""
    try:
        service_stats["data_requests"] += 1
        
        # 模拟生成历史数据
        cache_key = f"{symbol}.{exchange}_{start_date}_{end_date}_{interval}"
        
        if cache_key not in historical_data_cache:
            # 模拟数据生成
            data = generate_mock_historical_data(symbol, start_date, end_date, interval)
            historical_data_cache[cache_key] = data
        
        data = historical_data_cache[cache_key]
        
        return APIResponse(
            success=True,
            message=f"获取 {symbol} 历史数据成功，共 {len(data)} 条记录",
            data={
                "symbol": symbol,
                "exchange": exchange,
                "start_date": start_date,
                "end_date": end_date,
                "interval": interval,
                "data": data
            }
        )
    except Exception as e:
        logger.error(f"获取历史数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/data/download", response_model=APIResponse)
async def download_data(request: DataDownloadRequest):
    """下载数据到本地"""
    try:
        service_stats["data_requests"] += 1
        
        # 模拟数据下载过程
        task_id = f"download_{uuid.uuid4().hex[:8]}"
        
        # 这里应该启动异步下载任务
        await simulate_data_download(request)
        
        return APIResponse(
            success=True,
            message=f"数据下载任务已启动，任务ID: {task_id}",
            data={
                "task_id": task_id,
                "symbol": request.symbol,
                "exchange": request.exchange,
                "start_date": request.start_date,
                "end_date": request.end_date,
                "status": "downloading"
            }
        )
    except Exception as e:
        logger.error(f"数据下载失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def simulate_data_download(request: DataDownloadRequest):
    """模拟数据下载过程"""
    logger.info(f"开始下载数据: {request.symbol} {request.start_date} - {request.end_date}")
    await asyncio.sleep(0.5)  # 模拟下载时间
    logger.info(f"数据下载完成: {request.symbol}")


def generate_mock_historical_data(symbol: str, start_date: str, end_date: str, interval: str):
    """生成模拟历史数据"""
    import random
    
    data = []
    current_price = 100.0  # 起始价格
    
    # 简单生成几条数据
    for i in range(10):
        price_change = random.uniform(-2, 2)
        current_price += price_change
        
        data.append({
            "datetime": f"{start_date} {9+i}:00:00",
            "open": round(current_price - random.uniform(0, 1), 2),
            "high": round(current_price + random.uniform(0, 2), 2),
            "low": round(current_price - random.uniform(0, 2), 2),
            "close": round(current_price, 2),
            "volume": random.randint(1000, 10000)
        })
    
    return data


# === 回测API ===

@app.post("/api/v1/backtest/run", response_model=APIResponse)
async def run_backtest(request: BacktestRequest):
    """运行策略回测"""
    try:
        service_stats["backtest_count"] += 1
        
        backtest_id = f"backtest_{uuid.uuid4().hex[:8]}"
        
        # 模拟回测过程
        result = await simulate_backtest(backtest_id, request)
        
        # 缓存回测结果
        backtest_results_cache[backtest_id] = result
        
        return APIResponse(
            success=True,
            message=f"回测任务启动成功，回测ID: {backtest_id}",
            data=result.__dict__
        )
    except Exception as e:
        logger.error(f"回测运行失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/backtest/{backtest_id}", response_model=APIResponse)
async def get_backtest_result(backtest_id: str):
    """获取回测结果"""
    try:
        if backtest_id in backtest_results_cache:
            result = backtest_results_cache[backtest_id]
            return APIResponse(
                success=True,
                message="获取回测结果成功",
                data=result.__dict__
            )
        else:
            raise HTTPException(status_code=404, detail=f"回测结果 {backtest_id} 不存在")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取回测结果失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/backtest", response_model=APIResponse)
async def get_all_backtest_results():
    """获取所有回测结果"""
    try:
        results = []
        for backtest_id, result in backtest_results_cache.items():
            results.append(result.__dict__)
        
        return APIResponse(
            success=True,
            message=f"获取回测结果成功，共 {len(results)} 个结果",
            data=results
        )
    except Exception as e:
        logger.error(f"获取回测结果失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def simulate_backtest(backtest_id: str, request: BacktestRequest):
    """模拟回测过程"""
    logger.info(f"开始回测: {backtest_id}")
    await asyncio.sleep(1.0)  # 模拟回测时间
    
    import random
    
    # 生成模拟回测结果
    final_capital = request.initial_capital * random.uniform(0.8, 1.3)
    total_return = (final_capital - request.initial_capital) / request.initial_capital
    
    result = BacktestResult(
        backtest_id=backtest_id,
        strategy_name=request.strategy_config.get("strategy_name", "unknown"),
        start_date=request.start_date,
        end_date=request.end_date,
        initial_capital=request.initial_capital,
        final_capital=round(final_capital, 2),
        total_return=round(total_return * 100, 2),
        max_drawdown=round(random.uniform(0, 20), 2),
        sharpe_ratio=round(random.uniform(-1, 3), 2),
        total_trades=random.randint(50, 500),
        win_rate=round(random.uniform(30, 70), 2),
        status="completed"
    )
    
    logger.info(f"回测完成: {backtest_id}")
    return result


# === 技术指标API ===

@app.post("/api/v1/indicators/calculate", response_model=APIResponse)
async def calculate_indicators(request: IndicatorRequest):
    """计算技术指标"""
    try:
        service_stats["indicator_calculations"] += 1
        
        # 模拟指标计算
        indicators_data = {}
        
        for indicator in request.indicators:
            indicators_data[indicator] = await calculate_single_indicator(
                request.symbol, indicator, request.period
            )
        
        # 缓存指标结果
        cache_key = f"{request.symbol}_{'-'.join(request.indicators)}_{request.period}"
        indicators_cache[cache_key] = indicators_data
        
        return APIResponse(
            success=True,
            message=f"技术指标计算成功，共 {len(request.indicators)} 个指标",
            data={
                "symbol": request.symbol,
                "indicators": indicators_data,
                "period": request.period
            }
        )
    except Exception as e:
        logger.error(f"技术指标计算失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def calculate_single_indicator(symbol: str, indicator: str, period: int):
    """计算单个技术指标"""
    import random
    
    # 模拟不同类型的指标
    if indicator.upper() in ["SMA", "EMA", "WMA"]:
        # 移动平均线
        return [round(100 + random.uniform(-5, 5), 2) for _ in range(10)]
    elif indicator.upper() in ["RSI"]:
        # RSI指标
        return [round(random.uniform(20, 80), 2) for _ in range(10)]
    elif indicator.upper() in ["MACD"]:
        # MACD指标
        return {
            "macd": [round(random.uniform(-2, 2), 2) for _ in range(10)],
            "signal": [round(random.uniform(-2, 2), 2) for _ in range(10)],
            "histogram": [round(random.uniform(-1, 1), 2) for _ in range(10)]
        }
    elif indicator.upper() in ["BOLL", "BOLLINGER"]:
        # 布林带
        return {
            "upper": [round(105 + random.uniform(0, 5), 2) for _ in range(10)],
            "middle": [round(100 + random.uniform(-2, 2), 2) for _ in range(10)],
            "lower": [round(95 + random.uniform(-5, 0), 2) for _ in range(10)]
        }
    else:
        # 默认返回价格序列
        return [round(100 + random.uniform(-10, 10), 2) for _ in range(10)]


@app.get("/api/v1/indicators/available", response_model=APIResponse)
async def get_available_indicators():
    """获取可用的技术指标列表"""
    try:
        indicators = {
            "trend": ["SMA", "EMA", "WMA", "MACD", "ADX"],
            "oscillator": ["RSI", "STOCH", "CCI", "MFI"],
            "volatility": ["BOLL", "ATR", "KELTNER"],
            "volume": ["OBV", "VWAP", "AD"],
            "custom": ["CUSTOM_INDICATOR_1", "CUSTOM_INDICATOR_2"]
        }
        
        return APIResponse(
            success=True,
            message=f"获取可用指标成功，共 {sum(len(v) for v in indicators.values())} 个指标",
            data=indicators
        )
    except Exception as e:
        logger.error(f"获取可用指标失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 数据源管理API ===

@app.get("/api/v1/data/sources", response_model=APIResponse)
async def get_data_sources():
    """获取数据源状态"""
    try:
        sources = {
            "tushare": {"status": "connected", "description": "Tushare专业数据源"},
            "yahoo": {"status": "connected", "description": "Yahoo Finance免费数据"},
            "akshare": {"status": "connected", "description": "AKShare开源数据"},
            "local_csv": {"status": "available", "description": "本地CSV文件"},
        }
        
        return APIResponse(
            success=True,
            message="获取数据源状态成功",
            data=sources
        )
    except Exception as e:
        logger.error(f"获取数据源状态失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 统计信息API ===

@app.get("/api/v1/stats", response_model=APIResponse)
async def get_service_stats():
    """获取服务统计信息"""
    try:
        uptime = 0
        if service_stats["start_time"]:
            uptime = (datetime.now() - service_stats["start_time"]).total_seconds()
        
        stats = {
            **service_stats,
            "uptime_seconds": int(uptime),
            "cached_historical_data": len(historical_data_cache),
            "cached_backtest_results": len(backtest_results_cache),
            "cached_indicators": len(indicators_cache)
        }
        
        return APIResponse(
            success=True,
            message="获取服务统计成功",
            data=stats
        )
    except Exception as e:
        logger.error(f"获取服务统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === 启动函数 ===

def start_strategy_data_service():
    """启动策略数据服务"""
    logger.info("启动策略数据服务 - 端口: 8002")
    from config.app_config import get_app_config
    settings = get_app_config()
    service_config = settings.get_service_config("strategy_data")
    
    uvicorn.run(
        app,  # 直接使用app对象
        host=settings.service_host,
        port=service_config["port"],
        reload=False,
        log_config=None,  # 使用自定义日志配置
        access_log=False  # 禁用访问日志避免重复
    )


if __name__ == "__main__":
    start_strategy_data_service()
