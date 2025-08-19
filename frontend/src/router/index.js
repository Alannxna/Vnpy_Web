/**
 * VnPy Web Frontend - 路由配置
 * Vue Router 路由定义和配置
 */

import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../store/user'

// 路由组件懒加载
const Dashboard = () => import('../views/Dashboard.vue')
const Strategy = () => import('../views/Strategy.vue')
const Trading = () => import('../views/Trading.vue')
const Data = () => import('../views/Data.vue')
const System = () => import('../views/System.vue')
const Monitor = () => import('../views/Monitor.vue')
const Login = () => import('../views/Login.vue')
const Register = () => import('../views/Register.vue')

const NotFound = () => import('../views/NotFound.vue')

// 路由定义
const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: Dashboard,
    meta: {
      title: '主控台',
      icon: 'House',
      requiresAuth: true   // 恢复认证要求
    }
  },
  {
    path: '/strategy',
    name: 'Strategy',
    component: Strategy,
    meta: {
      title: '策略管理',
      icon: 'SetUp',
      requiresAuth: true
    }
  },
  {
    path: '/trading',
    name: 'Trading',
    component: Trading,
    meta: {
      title: '交易监控',
      icon: 'TrendCharts',
      requiresAuth: true
    }
  },
  {
    path: '/data',
    name: 'Data',
    component: Data,
    meta: {
      title: '数据分析',
      icon: 'DataAnalysis',
      requiresAuth: true
    }
  },
  {
    path: '/system',
    name: 'System',
    component: System,
    meta: {
      title: '系统设置',
      icon: 'Setting',
      requiresAuth: true
    }
  },
  {
    path: '/monitor',
    name: 'Monitor',
    component: Monitor,
    meta: {
      title: '系统监控',
      icon: 'Monitor',
      requiresAuth: true
    }
  },
  {
    path: '/login',
    name: 'Login',
    component: Login,
    meta: {
      title: '用户登录',
      requiresAuth: false
    }
  },
  {
    path: '/register',
    name: 'Register',
    component: Register,
    meta: {
      title: '用户注册',
      requiresAuth: false
    }
  },

  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: NotFound,
    meta: {
      title: '页面未找到',
      requiresAuth: false
    }
  }
]

// 创建路由实例
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to, from, savedPosition) {
    // 路由切换时的滚动行为
    if (savedPosition) {
      return savedPosition
    } else {
      return { top: 0 }
    }
  }
})

// 全局前置守卫
router.beforeEach(async (to, from, next) => {
  // 设置页面标题
  document.title = to.meta.title ? `${to.meta.title} - VnPy Web` : 'VnPy Web 量化交易系统'
  
  // 检查是否需要认证
  if (to.meta.requiresAuth) {
    const userStore = useUserStore()
    
    // 检查用户是否已登录
    if (!userStore.isLoggedIn) {
      // 尝试从localStorage恢复登录状态
      const token = localStorage.getItem('vnpy_token')
      if (token) {
        try {
          await userStore.verifyToken(token)
          next()
        } catch (error) {
          console.error('Token验证失败:', error)
          localStorage.removeItem('vnpy_token')
          next({
            path: '/login',
            query: { redirect: to.fullPath }
          })
        }
      } else {
        next({
          path: '/login',
          query: { redirect: to.fullPath }
        })
      }
    } else {
      next()
    }
  } else {
    // 不需要认证的页面
    if (to.path === '/login' || to.path === '/register') {
      const userStore = useUserStore()
      if (userStore.isLoggedIn) {
        // 已登录用户访问登录/注册页，重定向到首页
        next('/')
        return
      }
    }
    next()
  }
})

// 全局后置守卫
router.afterEach((to, from) => {
  // 路由切换完成后的处理
  console.log(`路由切换: ${from.path} → ${to.path}`)
})

// 路由错误处理
router.onError((error) => {
  console.error('路由错误:', error)
})

export default router
