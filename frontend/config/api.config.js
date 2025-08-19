/**
 * VnPy Web Frontend - API配置
 * 对接后端77个API端点的统一配置
 */

// 后端服务端点配置
export const API_ENDPOINTS = {
  // VnPy核心服务 (8006) - 32个API
  VNPY_CORE: 'http://localhost:8006',
  
  // 用户交易服务 (8001) - 11个API
  USER_TRADING: 'http://localhost:8001',
  
  // 策略数据服务 (8002) - 11个API 
  STRATEGY_DATA: 'http://localhost:8002',
  
  // 网关适配服务 (8004) - 11个API
  GATEWAY: 'http://localhost:8004',
  
  // 监控通知服务 (8005) - 12个API
  MONITOR: 'http://localhost:8005'
}

// WebSocket连接配置
export const WS_ENDPOINTS = {
  VNPY_CORE: 'ws://localhost:8006/ws',
  MONITOR: 'ws://localhost:8005/ws'
}

// API路径映射
export const API_ROUTES = {
  // === VnPy核心服务API ===
  ENGINE_STATUS: '/api/v1/engine/status',
  ENGINE_START: '/api/v1/engine/start',
  ENGINE_STOP: '/api/v1/engine/stop',
  
  // 网关管理
  GATEWAYS_LIST: '/api/v1/gateways',
  GATEWAY_CONNECT: '/api/v1/gateways/connect',
  GATEWAY_DISCONNECT: '/api/v1/gateways/{gateway_name}/disconnect',
  
  // 市场数据
  MARKET_SUBSCRIBE: '/api/v1/market/subscribe',
  MARKET_TICK: '/api/v1/market/tick/{symbol}',
  MARKET_ALL: '/api/v1/market/all',
  
  // 交易订单
  ORDERS_SEND: '/api/v1/orders/send',
  ORDERS_CANCEL: '/api/v1/orders/{order_id}/cancel',
  ORDERS_ACTIVE: '/api/v1/orders/active',
  
  // 持仓账户
  POSITIONS: '/api/v1/positions',
  ACCOUNTS: '/api/v1/accounts',
  
  // === 策略管理API (VnPy核心服务) ===
  STRATEGY_CLASSES: '/api/v1/strategies/classes',
  STRATEGIES_LIST: '/api/v1/strategies',
  STRATEGY_DETAIL: '/api/v1/strategies/{strategy_name}',
  STRATEGY_CREATE: '/api/v1/strategies',
  STRATEGY_UPDATE: '/api/v1/strategies/{strategy_name}',
  STRATEGY_DELETE: '/api/v1/strategies/{strategy_name}',
  
  // 策略控制
  STRATEGY_INIT: '/api/v1/strategies/{strategy_name}/init',
  STRATEGY_START: '/api/v1/strategies/{strategy_name}/start',
  STRATEGY_STOP: '/api/v1/strategies/{strategy_name}/stop',
  STRATEGIES_INIT_ALL: '/api/v1/strategies/init_all',
  STRATEGIES_START_ALL: '/api/v1/strategies/start_all',
  STRATEGIES_STOP_ALL: '/api/v1/strategies/stop_all',
  
  // 策略数据
  STRATEGY_LOGS: '/api/v1/strategies/logs',
  STRATEGY_LOGS_BY_NAME: '/api/v1/strategies/{strategy_name}/logs',
  STRATEGY_PERFORMANCE: '/api/v1/strategies/{strategy_name}/performance',
  STRATEGY_STATS: '/api/v1/strategies/stats',
  
  // === 用户交易服务API ===
  AUTH_LOGIN: '/api/v1/auth/login',
  AUTH_LOGOUT: '/api/v1/auth/logout',
  AUTH_ME: '/api/v1/auth/me',
  SESSIONS: '/api/v1/sessions',
  USER_ACCOUNTS: '/api/v1/accounts',
  RISK_CONFIG: '/api/v1/risk/config',
  RISK_CHECK: '/api/v1/risk/check',
  
  // === 策略数据服务API ===
  HISTORICAL_DATA: '/api/v1/data/historical/{symbol}',
  DATA_DOWNLOAD: '/api/v1/data/download',
  BACKTEST_RUN: '/api/v1/backtest/run',
  BACKTEST_RESULT: '/api/v1/backtest/{backtest_id}',
  BACKTEST_LIST: '/api/v1/backtest',
  INDICATORS_CALCULATE: '/api/v1/indicators/calculate',
  INDICATORS_AVAILABLE: '/api/v1/indicators/available',
  DATA_SOURCES: '/api/v1/data/sources',
  
  // === 网关适配服务API ===
  GATEWAY_LIST: '/api/v1/gateways',
  GATEWAY_INFO: '/api/v1/gateways/{gateway_name}',
  GATEWAY_CONNECT_ADV: '/api/v1/gateways/connect',
  GATEWAY_DISCONNECT_ADV: '/api/v1/gateways/{gateway_name}/disconnect',
  INSTRUMENTS: '/api/v1/instruments',
  INSTRUMENT_INFO: '/api/v1/instruments/{symbol}',
  ORDERS_ROUTE: '/api/v1/orders/route',
  PROTOCOL_CONVERT: '/api/v1/protocol/convert',
  
  // === 监控通知服务API ===
  SYSTEM_METRICS: '/api/v1/metrics/system',
  METRICS_HISTORY: '/api/v1/metrics/history',
  SERVICES_HEALTH: '/api/v1/services/health',
  SERVICE_HEALTH: '/api/v1/services/{service_name}/health',
  ALERT_RULES: '/api/v1/alerts/rules',
  ALERT_RULES_CREATE: '/api/v1/alerts/rules',
  NOTIFICATIONS_SEND: '/api/v1/notifications/send',
  NOTIFICATIONS_HISTORY: '/api/v1/notifications/history'
}

// 请求超时配置
export const REQUEST_CONFIG = {
  timeout: 30000, // 30秒超时
  retry: 3,       // 重试3次
  retryDelay: 1000 // 重试间隔1秒
}

// 错误处理配置
export const ERROR_CODES = {
  NETWORK_ERROR: 'NETWORK_ERROR',
  TIMEOUT_ERROR: 'TIMEOUT_ERROR',
  AUTH_ERROR: 'AUTH_ERROR',
  SERVER_ERROR: 'SERVER_ERROR',
  VALIDATION_ERROR: 'VALIDATION_ERROR'
}