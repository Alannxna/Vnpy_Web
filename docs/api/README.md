# VnPy Web API 文档

## 📚 API 概览

VnPy Web 系统采用微服务架构，提供多个API服务模块，每个模块负责特定的功能领域。

### 🔥 核心服务 API

#### VnPy集成核心服务 (8006端口)
**主要功能**: VnPy引擎管理、CTA策略管理、Redis消息队列、WebSocket推送

- [VnPy核心API](./vnpy-core-api.md) - VnPy引擎和策略管理接口
- [WebSocket API](./websocket-api.md) - 实时数据推送接口
- [策略管理API](./strategy-api.md) - CTA策略操作接口

### 💡 辅助服务 API

#### 用户交易服务 (8001端口)
**主要功能**: 用户认证、账户管理、交易订单处理

- [用户认证API](./auth-api.md) - 用户登录、注册、权限管理
- [账户管理API](./account-api.md) - 用户账户信息管理
- [交易订单API](./order-api.md) - 交易订单处理

#### 策略数据服务 (8002端口)
**主要功能**: 历史数据管理、实时行情、技术指标计算

- [数据管理API](./data-api.md) - 历史数据查询和管理
- [行情数据API](./market-api.md) - 实时行情数据
- [技术指标API](./indicator-api.md) - 技术指标计算

#### 网关适配服务 (8004端口)
**主要功能**: 交易接口适配、连接管理

- [网关管理API](./gateway-api.md) - 交易接口连接管理
- [连接状态API](./connection-api.md) - 连接状态监控

#### 监控通知服务 (8005端口)
**主要功能**: 系统监控、性能分析、告警通知

- [系统监控API](./monitor-api.md) - 系统状态监控
- [性能分析API](./performance-api.md) - 性能指标分析
- [告警通知API](./alert-api.md) - 告警和通知管理

## 🚀 快速开始

### 1. 启动服务
```bash
# 启动核心服务
cd backend
python run_services.py core

# 启动所有服务
python run_services.py all
```

### 2. 访问API文档
- **Swagger UI**: http://localhost:8006/docs
- **ReDoc**: http://localhost:8006/redoc
- **OpenAPI JSON**: http://localhost:8006/openapi.json

### 3. 认证方式
```bash
# 获取访问令牌
curl -X POST "http://localhost:8001/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin"}'

# 使用令牌访问API
curl -X GET "http://localhost:8006/api/v1/strategies" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 📊 API 响应格式

### 成功响应
```json
{
  "code": 200,
  "message": "success",
  "data": {
    // 具体数据
  },
  "timestamp": "2024-12-19T10:30:00Z"
}
```

### 错误响应
```json
{
  "code": 400,
  "message": "Bad Request",
  "error": "详细错误信息",
  "timestamp": "2024-12-19T10:30:00Z"
}
```

## 🔐 认证和授权

### JWT Token
- **访问令牌**: 有效期30分钟
- **刷新令牌**: 有效期7天
- **算法**: HS256

### 权限级别
- **admin**: 管理员权限，可访问所有功能
- **user**: 普通用户权限，基础功能访问
- **guest**: 访客权限，只读功能访问

## 📡 WebSocket 实时数据

### 连接地址
```
ws://localhost:8006/ws
```

### 消息格式
```json
{
  "type": "strategy_update",
  "data": {
    "strategy_name": "MA_Cross",
    "status": "running",
    "positions": [...]
  },
  "timestamp": "2024-12-19T10:30:00Z"
}
```

## 🛠️ 开发工具

### API 测试
- **Postman**: 导入OpenAPI规范
- **curl**: 命令行测试
- **Python requests**: 程序化测试

### 代码示例
```python
import requests

# 登录获取令牌
response = requests.post("http://localhost:8001/auth/login", json={
    "username": "admin",
    "password": "admin"
})
token = response.json()["data"]["access_token"]

# 使用令牌访问API
headers = {"Authorization": f"Bearer {token}"}
response = requests.get("http://localhost:8006/api/v1/strategies", headers=headers)
strategies = response.json()["data"]
```

## 📝 错误代码

| 代码 | 说明 |
|------|------|
| 200 | 成功 |
| 400 | 请求参数错误 |
| 401 | 未认证 |
| 403 | 权限不足 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

## 🔄 版本控制

- **当前版本**: v1.0.0
- **兼容性**: 向后兼容
- **弃用策略**: 提前3个月通知

## 📞 技术支持

- **API文档**: http://localhost:8006/docs
- **问题反馈**: GitHub Issues
- **技术交流**: 项目讨论区

---

**更新时间**: 2024年12月  
**版本**: 4.0.0
