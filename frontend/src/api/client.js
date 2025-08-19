/**
 * VnPy Web Frontend - API客户端
 * 统一的HTTP请求客户端，对接后端77个API端点
 */

import axios from 'axios'
import { ElMessage } from 'element-plus'

// 创建axios实例
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8006', // VnPy核心服务地址
  timeout: 30000, // 30秒超时
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    // 添加认证token
    const token = localStorage.getItem('vnpy_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }

    // 开发环境下打印请求信息
    if (import.meta.env.DEV) {
      console.log(`🚀 API请求: ${config.method?.toUpperCase()} ${config.url}`)
    }

    return config
  },
  (error) => {
    console.error('❌ 请求错误:', error)
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    if (import.meta.env.DEV) {
      console.log(`✅ API响应: ${response.config.url}`, response.data)
    }
    return response.data
  },
  (error) => {
    console.error(`❌ API错误: ${error.config?.url}`, error)
    
    if (error.response) {
      const { status } = error.response
      switch (status) {
        case 401:
          localStorage.removeItem('vnpy_token')
          localStorage.removeItem('vnpy_user')
          ElMessage.error('登录已过期，请重新登录')
          window.location.href = '/login'
          break
        case 500:
          ElMessage.error('服务器内部错误')
          break
        default:
          ElMessage.error(`请求失败 (${status})`)
      }
    } else if (error.request) {
      ElMessage.error('网络连接失败')
    }
    
    return Promise.reject(error)
  }
)

// WebSocket连接管理器
export class WebSocketManager {
  constructor() {
    this.connections = new Map()
    this.subscribers = new Map()
  }

  connect(serviceName, url) {
    if (this.connections.has(serviceName)) {
      return this.connections.get(serviceName)
    }

    console.log(`🔌 连接WebSocket: ${serviceName}`)
    const ws = new WebSocket(url)
    this.connections.set(serviceName, ws)
    
    ws.onopen = () => {
      console.log(`✅ WebSocket连接成功: ${serviceName}`)
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        const subscribers = this.subscribers.get(serviceName) || []
        subscribers.forEach(callback => callback(data))
      } catch (error) {
        console.error('WebSocket消息解析错误:', error)
      }
    }

    ws.onclose = () => {
      console.log(`🔌 WebSocket连接关闭: ${serviceName}`)
      this.connections.delete(serviceName)
    }

    return ws
  }

  subscribe(serviceName, callback) {
    if (!this.subscribers.has(serviceName)) {
      this.subscribers.set(serviceName, [])
    }
    this.subscribers.get(serviceName).push(callback)
  }

  disconnect(serviceName) {
    const ws = this.connections.get(serviceName)
    if (ws) {
      ws.close()
    }
  }
}

// 全局实例
export const wsManager = new WebSocketManager()

// API方法封装
export const api = {
  get: (url, config = {}) => apiClient.get(url, config),
  post: (url, data = {}, config = {}) => apiClient.post(url, data, config),
  put: (url, data = {}, config = {}) => apiClient.put(url, data, config),
  delete: (url, config = {}) => apiClient.delete(url, config)
}

export default apiClient