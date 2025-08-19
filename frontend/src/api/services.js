/**
 * VnPy Web Frontend - API服务函数
 * 对接后端77个API端点的具体实现
 */

import { api } from './client.js'
import { API_ENDPOINTS, API_ROUTES } from '../config/api.config.js'

// === VnPy核心服务API (32个) ===

// 引擎管理
export const engineAPI = {
  // 获取引擎状态
  getStatus: () => api.get(API_ROUTES.ENGINE_STATUS),
  
  // 启动引擎
  start: () => api.post(API_ROUTES.ENGINE_START),
  
  // 停止引擎
  stop: () => api.post(API_ROUTES.ENGINE_STOP)
}

// 网关管理
export const gatewayAPI = {
  // 获取所有网关列表
  getList: () => api.get(API_ROUTES.GATEWAYS_LIST),
  
  // 连接网关
  connect: (gatewayName, config) => api.post(API_ROUTES.GATEWAY_CONNECT, {
    gateway_name: gatewayName,
    config: config
  }),
  
  // 断开网关连接
  disconnect: (gatewayName) => api.delete(
    API_ROUTES.GATEWAY_DISCONNECT.replace('{gateway_name}', gatewayName)
  )
}

// 市场数据
export const marketAPI = {
  // 订阅市场数据
  subscribe: (symbols) => api.post(API_ROUTES.MARKET_SUBSCRIBE, { symbols }),
  
  // 获取单个品种Tick数据
  getTick: (symbol) => api.get(
    API_ROUTES.MARKET_TICK.replace('{symbol}', symbol)
  ),
  
  // 获取所有市场数据
  getAll: () => api.get(API_ROUTES.MARKET_ALL)
}

// 交易订单
export const orderAPI = {
  // 发送订单
  send: (orderData) => api.post(API_ROUTES.ORDERS_SEND, orderData),
  
  // 撤销订单
  cancel: (orderId) => api.delete(
    API_ROUTES.ORDERS_CANCEL.replace('{order_id}', orderId)
  ),
  
  // 获取活动订单
  getActive: () => api.get(API_ROUTES.ORDERS_ACTIVE)
}

// 持仓账户
export const accountAPI = {
  // 获取持仓信息
  getPositions: () => api.get(API_ROUTES.POSITIONS),
  
  // 获取账户信息
  getAccounts: () => api.get(API_ROUTES.ACCOUNTS)
}

// 策略管理 (集成到VnPy核心服务)
export const strategyAPI = {
  // 获取策略类列表
  getClasses: () => api.get(API_ROUTES.STRATEGY_CLASSES),
  
  // 获取策略列表
  getList: () => api.get(API_ROUTES.STRATEGIES_LIST),
  
  // 获取策略详情
  getDetail: (strategyName) => api.get(
    API_ROUTES.STRATEGY_DETAIL.replace('{strategy_name}', strategyName)
  ),
  
  // 创建策略
  create: (strategyData) => api.post(API_ROUTES.STRATEGY_CREATE, strategyData),
  
  // 更新策略
  update: (strategyName, strategyData) => api.put(
    API_ROUTES.STRATEGY_UPDATE.replace('{strategy_name}', strategyName),
    strategyData
  ),
  
  // 删除策略
  delete: (strategyName) => api.delete(
    API_ROUTES.STRATEGY_DELETE.replace('{strategy_name}', strategyName)
  ),
  
  // 初始化策略
  init: (strategyName) => api.post(
    API_ROUTES.STRATEGY_INIT.replace('{strategy_name}', strategyName)
  ),
  
  // 启动策略
  start: (strategyName) => api.post(
    API_ROUTES.STRATEGY_START.replace('{strategy_name}', strategyName)
  ),
  
  // 停止策略
  stop: (strategyName) => api.post(
    API_ROUTES.STRATEGY_STOP.replace('{strategy_name}', strategyName)
  ),
  
  // 批量初始化所有策略
  initAll: () => api.post(API_ROUTES.STRATEGIES_INIT_ALL),
  
  // 批量启动所有策略
  startAll: () => api.post(API_ROUTES.STRATEGIES_START_ALL),
  
  // 批量停止所有策略
  stopAll: () => api.post(API_ROUTES.STRATEGIES_STOP_ALL),
  
  // 获取策略日志
  getLogs: (strategyName) => api.get(
    strategyName 
      ? API_ROUTES.STRATEGY_LOGS_BY_NAME.replace('{strategy_name}', strategyName)
      : API_ROUTES.STRATEGY_LOGS
  ),
  
  // 获取策略绩效
  getPerformance: (strategyName) => api.get(
    API_ROUTES.STRATEGY_PERFORMANCE.replace('{strategy_name}', strategyName)
  ),
  
  // 获取策略统计
  getStats: () => api.get(API_ROUTES.STRATEGY_STATS)
}

// === 用户交易服务API (11个) ===
export const userAPI = {
  // 用户认证
  login: (credentials) => api.post(API_ROUTES.AUTH_LOGIN, credentials),
  logout: () => api.post(API_ROUTES.AUTH_LOGOUT),
  getMe: () => api.get(API_ROUTES.AUTH_ME),
  
  // 交易会话
  getSessions: () => api.get(API_ROUTES.SESSIONS),
  
  // 用户账户
  getAccounts: () => api.get(API_ROUTES.USER_ACCOUNTS),
  
  // 风险管理
  getRiskConfig: () => api.get(API_ROUTES.RISK_CONFIG),
  checkRisk: (data) => api.post(API_ROUTES.RISK_CHECK, data)
}

// === 策略数据服务API (11个) ===
export const dataAPI = {
  // 历史数据
  getHistorical: (symbol, params) => api.get(
    API_ROUTES.HISTORICAL_DATA.replace('{symbol}', symbol), 
    { params }
  ),
  
  // 数据下载
  download: (params) => api.post(API_ROUTES.DATA_DOWNLOAD, params),
  
  // 回测功能
  runBacktest: (params) => api.post(API_ROUTES.BACKTEST_RUN, params),
  getBacktestResult: (backtestId) => api.get(
    API_ROUTES.BACKTEST_RESULT.replace('{backtest_id}', backtestId)
  ),
  getBacktestList: () => api.get(API_ROUTES.BACKTEST_LIST),
  
  // 技术指标
  calculateIndicators: (params) => api.post(API_ROUTES.INDICATORS_CALCULATE, params),
  getAvailableIndicators: () => api.get(API_ROUTES.INDICATORS_AVAILABLE),
  
  // 数据源
  getDataSources: () => api.get(API_ROUTES.DATA_SOURCES)
}

// === 网关适配服务API (11个) ===
export const gatewayAdvAPI = {
  // 网关管理
  getList: () => api.get(API_ROUTES.GATEWAY_LIST),
  getInfo: (gatewayName) => api.get(
    API_ROUTES.GATEWAY_INFO.replace('{gateway_name}', gatewayName)
  ),
  connect: (params) => api.post(API_ROUTES.GATEWAY_CONNECT_ADV, params),
  disconnect: (gatewayName) => api.delete(
    API_ROUTES.GATEWAY_DISCONNECT_ADV.replace('{gateway_name}', gatewayName)
  ),
  
  // 合约信息
  getInstruments: () => api.get(API_ROUTES.INSTRUMENTS),
  getInstrumentInfo: (symbol) => api.get(
    API_ROUTES.INSTRUMENT_INFO.replace('{symbol}', symbol)
  ),
  
  // 订单路由
  routeOrder: (params) => api.post(API_ROUTES.ORDERS_ROUTE, params),
  
  // 协议转换
  convertProtocol: (params) => api.post(API_ROUTES.PROTOCOL_CONVERT, params)
}

// === 监控通知服务API (15个) ===
export const monitorAPI = {
  // 系统指标
  getSystemMetrics: () => api.get(`${API_ENDPOINTS.MONITOR}${API_ROUTES.SYSTEM_METRICS}`),
  getMetricsHistory: (hours = 1) => api.get(`${API_ENDPOINTS.MONITOR}${API_ROUTES.METRICS_HISTORY}?hours=${hours}`),
  
  // 服务健康检查
  getServicesHealth: () => api.get(`${API_ENDPOINTS.MONITOR}${API_ROUTES.SERVICES_HEALTH}`),
  getServiceHealth: (serviceName) => api.get(
    `${API_ENDPOINTS.MONITOR}${API_ROUTES.SERVICE_HEALTH.replace('{service_name}', serviceName)}`
  ),
  
  // 告警规则
  getAlertRules: () => api.get(`${API_ENDPOINTS.MONITOR}${API_ROUTES.ALERT_RULES}`),
  createAlertRule: (rule) => api.post(`${API_ENDPOINTS.MONITOR}${API_ROUTES.ALERT_RULES_CREATE}`, rule),
  updateAlertRule: (ruleId, rule) => api.put(`${API_ENDPOINTS.MONITOR}/api/v1/alerts/rules/${ruleId}`, rule),
  deleteAlertRule: (ruleId) => api.delete(`${API_ENDPOINTS.MONITOR}/api/v1/alerts/rules/${ruleId}`),
  
  // 通知管理
  sendNotification: (params) => api.post(`${API_ENDPOINTS.MONITOR}${API_ROUTES.NOTIFICATIONS_SEND}`, params),
  getNotificationHistory: (limit = 50) => api.get(`${API_ENDPOINTS.MONITOR}${API_ROUTES.NOTIFICATIONS_HISTORY}?limit=${limit}`),
  
  // 服务统计
  getServiceStats: () => api.get(`${API_ENDPOINTS.MONITOR}/api/v1/stats`),
  
  // 服务状态
  getMonitorStatus: () => api.get(`${API_ENDPOINTS.MONITOR}/`),
  getHealthCheck: () => api.get(`${API_ENDPOINTS.MONITOR}/health`),
  
  // 监控仪表板
  getDashboard: () => api.get(`${API_ENDPOINTS.MONITOR}/dashboard`)
}

// === 健康检查和连接测试 ===
export const healthAPI = {
  // 测试所有服务连接
  testAllConnections: async () => {
    const services = {
      vnpy_core: `${API_ENDPOINTS.VNPY_CORE}/health`,
      user_trading: `${API_ENDPOINTS.USER_TRADING}/health`, 
      strategy_data: `${API_ENDPOINTS.STRATEGY_DATA}/health`,
      gateway: `${API_ENDPOINTS.GATEWAY}/health`,
      monitor: `${API_ENDPOINTS.MONITOR}/health`
    }

    const results = {}
    for (const [name, url] of Object.entries(services)) {
      try {
        const response = await api.get(url)
        results[name] = {
          status: 'healthy',
          data: response,
          timestamp: new Date().toISOString()
        }
      } catch (error) {
        results[name] = {
          status: 'error',
          error: error.message,
          timestamp: new Date().toISOString()
        }
      }
    }
    return results
  },

  // 测试单个服务连接
  testService: async (serviceName) => {
    const serviceUrls = {
      vnpy_core: `${API_ENDPOINTS.VNPY_CORE}/health`,
      user_trading: `${API_ENDPOINTS.USER_TRADING}/health`,
      strategy_data: `${API_ENDPOINTS.STRATEGY_DATA}/health`, 
      gateway: `${API_ENDPOINTS.GATEWAY}/health`,
      monitor: `${API_ENDPOINTS.MONITOR}/health`
    }

    const url = serviceUrls[serviceName]
    if (!url) {
      throw new Error(`未知服务: ${serviceName}`)
    }

    try {
      const response = await api.get(url)
      return {
        service: serviceName,
        status: 'healthy',
        data: response,
        timestamp: new Date().toISOString()
      }
    } catch (error) {
      return {
        service: serviceName,
        status: 'error',
        error: error.message,
        timestamp: new Date().toISOString()
      }
    }
  }
}

// 导出所有API服务
export default {
  engine: engineAPI,
  gateway: gatewayAPI,
  market: marketAPI,
  order: orderAPI,
  account: accountAPI,
  strategy: strategyAPI,
  user: userAPI,
  data: dataAPI,
  gatewayAdv: gatewayAdvAPI,
  monitor: monitorAPI,
  health: healthAPI
}
