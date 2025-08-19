/**
 * VnPy Web Frontend - 应用入口文件
 * 初始化Vue3应用、Element Plus、路由、状态管理等
 */

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/dark/css-vars.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'

import App from './App.vue'
import router from './router/index.js'
import { useUserStore } from './store/user'

// 导入全局样式
import './styles/global.scss'

// 创建Vue应用实例
const app = createApp(App)

// 创建Pinia状态管理
const pinia = createPinia()

// 注册Element Plus图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

// 配置插件
app.use(pinia)
app.use(router)
app.use(ElementPlus, {
  locale: zhCn, // 中文语言包
  size: 'default'
})

// 全局错误处理
app.config.errorHandler = (error, instance, info) => {
  console.error('Vue应用错误:', error)
  console.error('错误信息:', info)
  console.error('组件实例:', instance)
  
  // 可以在这里添加错误上报逻辑
  // reportError({ error, info, instance })
}

// 全局警告处理
app.config.warnHandler = (msg, instance, trace) => {
  console.warn('Vue应用警告:', msg)
  console.warn('组件追踪:', trace)
}

// 挂载应用
app.mount('#app')

// 移除加载动画
document.body.classList.add('app-loaded')

// 初始化用户状态
const userStore = useUserStore()
userStore.initUserInfo()

// 开发环境下的调试信息
if (import.meta.env.DEV) {
  console.log('🚀 VnPy Web Frontend 开发模式已启动')
  console.log('📋 环境信息:', {
    mode: import.meta.env.MODE,
    baseUrl: import.meta.env.BASE_URL,
    dev: import.meta.env.DEV,
    prod: import.meta.env.PROD
  })
  
  // 全局挂载，方便调试
  window.vue = app
  window.router = router
  window.pinia = pinia
}

// 全局API错误处理
window.addEventListener('unhandledrejection', (event) => {
  console.error('未处理的Promise拒绝:', event.reason)
  event.preventDefault()
})

export default app