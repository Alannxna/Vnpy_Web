"""
用户交易服务 FastAPI 应用
========================

端口: 8001
功能: 用户认证、账户管理、订单交易、风险控制
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import List, Dict, Any
import uvicorn

from src.models.schemas import (
    APIResponse, ErrorResponse, UserLoginRequest, UserRegisterRequest, UserInfo, UserSession,
    TradingAccount, RiskConfig, RiskCheckRequest, RiskCheckResponse,
    HealthCheckResponse, ServiceStatus
)
from src.models.web_models import WebUser
from src.domain.user.user_trading_service import get_user_trading_service
from config.app_config import get_app_config
from src.core.logging import get_logger

settings = get_app_config()
logger = get_logger("user_trading_api")
security = HTTPBearer()

# 创建FastAPI应用
app = FastAPI(
    title="VnPy Web - 用户交易服务",
    description="负责用户认证、账户管理、订单交易和风险控制",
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

# 获取服务实例
user_service = get_user_trading_service()


# === 依赖注入 ===

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """获取当前用户（简化版本）"""
    # 实际应该验证JWT token
    token = credentials.credentials
    # 这里简化处理，实际项目应该验证token
    return {"user_id": "admin_001", "username": "admin"}


# === 启动事件 ===

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info("🚀 用户交易服务启动中...")
    success = await user_service.start()
    if success:
        logger.info("✅ 用户交易服务启动成功")
    else:
        logger.error("❌ 用户交易服务启动失败")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info("⏹️ 用户交易服务关闭中...")
    await user_service.stop()
    logger.info("✅ 用户交易服务已关闭")


# === 健康检查 ===

@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """健康检查"""
    health_data = user_service.health_check()
    return HealthCheckResponse(
        healthy=health_data["healthy"],
        service="用户交易服务",
        status=ServiceStatus(user_service.get_service_status()),
        timestamp=health_data["timestamp"],
        checks=health_data["checks"],
        uptime=health_data.get("uptime"),
        version=settings.app_version
    )


@app.get("/", response_model=APIResponse)
async def root():
    """根路径"""
    service_info = user_service.get_service_info()
    return APIResponse(
        success=True,
        message="用户交易服务运行正常",
        data=service_info
    )


# === 用户认证API ===

@app.post("/api/v1/auth/login", response_model=APIResponse)
async def login(request: UserLoginRequest):
    """用户登录"""
    logger.info("🚀 正在使用 src.interfaces.rest.user_trading_api 处理登录请求")
    session_data = user_service.authenticate_user(
        request.username, request.password
    )
    
    if session_data:
        return APIResponse(
            success=True,
            message="登录成功",
            data=session_data
        )
    else:
        logger.warning(f"登录失败: 用户名 {request.username} 认证失败")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误"
        )


@app.post("/api/v1/auth/register", response_model=APIResponse)
async def register(request: UserRegisterRequest):
    """用户注册"""
    try:
        # 检查用户名是否已存在
        if user_service.check_user_exists(request.username, request.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名或邮箱已存在"
            )
        
        # 创建新用户
        user_data = user_service.create_user({
            "username": request.username,
            "email": request.email,
            "password": request.password,
            "phone": request.phone
        })
        
        if user_data:
            return APIResponse(
                success=True,
                message="注册成功",
                data={"user_id": user_data["user_id"], "username": user_data["username"]}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="注册失败，请稍后重试"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"用户注册失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"注册失败: {str(e)}"
        )


@app.post("/api/v1/auth/logout", response_model=APIResponse)
async def logout(current_user: dict = Depends(get_current_user)):
    """用户登出"""
    return APIResponse(
        success=True,
        message="登出成功",
        data={"user_id": current_user["user_id"]}
    )


@app.get("/api/v1/auth/me", response_model=APIResponse)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """获取当前用户信息"""
    try:
        user_info = user_service.get_user_info(current_user["user_id"])
        if user_info:
            return APIResponse(
                success=True,
                message="获取用户信息成功",
                data=user_info.__dict__
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="用户不存在"
            )
    except Exception as e:
        logger.error(f"获取用户信息失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取用户信息失败: {str(e)}"
        )


@app.get("/api/v1/sessions", response_model=APIResponse)
async def get_active_sessions(current_user: dict = Depends(get_current_user)):
    """获取活跃会话"""
    try:
        sessions = user_service.get_active_sessions()
        return APIResponse(
            success=True,
            message="获取活跃会话成功",
            data=sessions
        )
    except Exception as e:
        logger.error(f"获取活跃会话失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取活跃会话失败: {str(e)}"
        )


# === 账户管理API ===

@app.get("/api/v1/accounts", response_model=APIResponse)
async def get_user_accounts(current_user: dict = Depends(get_current_user)):
    """获取用户账户列表"""
    try:
        accounts = user_service.get_user_accounts(current_user["user_id"])
        account_data = [acc.__dict__ for acc in accounts]
        return APIResponse(
            success=True,
            message="获取账户列表成功",
            data=account_data
        )
    except Exception as e:
        logger.error(f"获取账户列表失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取账户列表失败: {str(e)}"
        )


@app.get("/api/v1/accounts/{account_id}", response_model=APIResponse)
async def get_account_info(account_id: str, current_user: dict = Depends(get_current_user)):
    """获取账户详情"""
    try:
        accounts = user_service.get_user_accounts(current_user["user_id"])
        account = next((acc for acc in accounts if acc.account_id == account_id), None)
        
        if account:
            return APIResponse(
                success=True,
                message="获取账户详情成功",
                data=account.__dict__
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="账户不存在"
            )
    except Exception as e:
        logger.error(f"获取账户详情失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取账户详情失败: {str(e)}"
        )


# === 风险控制API ===

@app.get("/api/v1/risk/config", response_model=APIResponse)
async def get_risk_config(current_user: dict = Depends(get_current_user)):
    """获取风险配置"""
    try:
        risk_config = user_service.get_risk_config(current_user["user_id"])
        if risk_config:
            return APIResponse(
                success=True,
                message="获取风险配置成功",
                data=risk_config.__dict__
            )
        else:
            return APIResponse(
                success=True,
                message="未配置风险参数",
                data={}
            )
    except Exception as e:
        logger.error(f"获取风险配置失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取风险配置失败: {str(e)}"
        )


@app.post("/api/v1/risk/check", response_model=APIResponse)
async def check_trading_risk(
    request: RiskCheckRequest, 
    current_user: dict = Depends(get_current_user)
):
    """交易风险检查"""
    try:
        # 确保检查的是当前用户的风险
        if request.user_id != current_user["user_id"]:
            request.user_id = current_user["user_id"]
        
        risk_result = user_service.check_trading_permission(
            request.user_id, request.symbol, request.volume, request.price
        )
        
        return APIResponse(
            success=True,
            message="风险检查完成",
            data=risk_result
        )
    except Exception as e:
        logger.error(f"交易风险检查失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"交易风险检查失败: {str(e)}"
        )


# === 服务统计API ===

@app.get("/api/v1/stats", response_model=APIResponse)
async def get_service_stats(current_user: dict = Depends(get_current_user)):
    """获取服务统计"""
    try:
        service_info = user_service.get_service_info()
        return APIResponse(
            success=True,
            message="获取服务统计成功",
            data=service_info
        )
    except Exception as e:
        logger.error(f"获取服务统计失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取服务统计失败: {str(e)}"
        )


# === 启动函数 ===

def start_user_trading_service():
    """启动用户交易服务"""
    from config.app_config import get_app_config
    settings = get_app_config()
    service_config = settings.get_service_config("user_trading")
    logger.info(f"启动用户交易服务 - 端口: {service_config['port']}")
    
    uvicorn.run(
        app,  # 直接使用app对象
        host=settings.service_host,
        port=service_config["port"],
        reload=False,
        log_config=None,  # 使用自定义日志配置
        access_log=False  # 禁用访问日志避免重复
    )


if __name__ == "__main__":
    start_user_trading_service()
