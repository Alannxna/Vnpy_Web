<template>
  <div id="app">
    <!-- 主布局容器 -->
    <el-container class="app-container">
      
      <!-- 头部导航 - 只在已登录状态显示 -->
      <el-header v-if="showNavigation" class="app-header">
        <div class="header-left">
          <img src="/favicon.svg" alt="VnPy" class="logo" />
          <h1 class="app-title">VnPy Web 量化交易系统</h1>
        </div>
        
        <div class="header-center">
          <el-menu
            :default-active="$route.path"
            mode="horizontal"
            router
            class="nav-menu"
          >
            <el-menu-item index="/">
              <el-icon><House /></el-icon>
              <span>主控台</span>
            </el-menu-item>
            <el-menu-item index="/strategy">
              <el-icon><SetUp /></el-icon>
              <span>策略管理</span>
            </el-menu-item>
            <el-menu-item index="/trading">
              <el-icon><TrendCharts /></el-icon>
              <span>交易监控</span>
            </el-menu-item>
            <el-menu-item index="/data">
              <el-icon><DataAnalysis /></el-icon>
              <span>数据分析</span>
            </el-menu-item>
            <el-menu-item index="/monitor">
              <el-icon><Monitor /></el-icon>
              <span>系统监控</span>
            </el-menu-item>
            <el-menu-item index="/system">
              <el-icon><Setting /></el-icon>
              <span>系统设置</span>
            </el-menu-item>
          </el-menu>
        </div>
        
        <div class="header-right">
          <!-- 系统状态指示器 -->
          <div class="status-indicators">
            <el-badge :value="servicesStatus.online" class="status-badge">
              <el-tag :type="servicesStatus.type" size="small">
                {{ servicesStatus.text }}
              </el-tag>
            </el-badge>
          </div>
          
          <!-- 用户菜单 -->
          <el-dropdown @command="handleUserCommand">
            <span class="user-dropdown">
              <el-avatar :size="32" :src="userInfo.avatar" />
              <span class="username">{{ userInfo.username }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><User /></el-icon>
                  个人设置
                </el-dropdown-item>
                <el-dropdown-item command="theme">
                  <el-icon><Sunny /></el-icon>
                  主题设置
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      
      <!-- 主内容区域 -->
      <el-main :class="['app-main', { 'full-height': !showNavigation }]">
        <router-view v-slot="{ Component, route }">
          <transition name="fade" mode="out-in">
            <div :key="route.path">
              <component :is="Component" />
            </div>
          </transition>
        </router-view>
      </el-main>
      
      <!-- 底部状态栏 - 只在已登录状态显示 -->
      <el-footer v-if="showNavigation" class="app-footer">
        <div class="footer-left">
          <span class="connection-status">
            <el-icon :class="{ connected: wsConnected, disconnected: !wsConnected }">
              <Connection />
            </el-icon>
            {{ wsConnected ? '实时连接正常' : '连接已断开' }}
          </span>
        </div>
        
        <div class="footer-center">
          <span class="copyright">
            © 2024 VnPy Web 量化交易系统 | 当前版本: v1.0.0
          </span>
        </div>
        
        <div class="footer-right">
          <span class="time">{{ currentTime }}</span>
        </div>
      </el-footer>
    </el-container>
    
    <!-- 全局消息提示 -->
    <GlobalNotification />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  House, SetUp, TrendCharts, DataAnalysis, Monitor, Setting,
  User, Sunny, SwitchButton, ArrowDown, Connection 
} from '@element-plus/icons-vue'

import GlobalNotification from './components/GlobalNotification.vue'
import { useUserStore } from './store/user'
import { wsManager } from './api/client'

const router = useRouter()
const userStore = useUserStore()

// 响应式数据
const currentTime = ref('')
const wsConnected = ref(false)

// 计算属性
const userInfo = computed(() => userStore.userInfo)
const showNavigation = computed(() => {
  // 只在非登录/注册页面且用户已登录时显示导航
  const authPages = ['/login', '/register']
  return !authPages.includes(router.currentRoute.value.path) && userStore.isLoggedIn
})
const servicesStatus = computed(() => {
  // 这里可以根据实际的服务状态来计算
  return {
    online: 5,
    total: 5,
    type: 'success',
    text: '服务正常'
  }
})

// 时间更新
const updateTime = () => {
  currentTime.value = new Date().toLocaleString('zh-CN')
}

// 用户操作处理
const handleUserCommand = (command) => {
  switch (command) {
    case 'profile':
      router.push('/profile')
      break
    case 'theme':
      // 切换主题
      ElMessage.info('主题切换功能开发中...')
      break
    case 'logout':
      handleLogout()
      break
  }
}

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要退出登录吗？',
      '确认退出',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await userStore.logout()
    router.push('/login')
    ElMessage.success('已退出登录')
  } catch {
    // 用户取消退出
  }
}

// WebSocket连接管理
const initWebSocket = () => {
  wsManager.connect('vnpy_core', 'ws://localhost:8006/ws')
  
  wsManager.subscribe('vnpy_core', (data) => {
    console.log('收到WebSocket消息:', data)
    // 这里可以处理实时数据更新
  })
  
  // 模拟连接状态（实际应该从wsManager获取）
  wsConnected.value = true
}

// 生命周期
onMounted(() => {
  // 初始化时间显示
  updateTime()
  const timeInterval = setInterval(updateTime, 1000)
  
  // 初始化WebSocket连接
  initWebSocket()
  
  // 初始化用户信息
  userStore.initUserInfo()
  
  // 清理定时器
  onUnmounted(() => {
    clearInterval(timeInterval)
    wsManager.disconnect('vnpy_core')
  })
})
</script>

<style scoped>
.app-container {
  height: 100vh;
  background: #f5f7fa;
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: white;
  border-bottom: 1px solid #e4e7ed;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  padding: 0 24px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo {
  width: 32px;
  height: 32px;
}

.app-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.header-center {
  flex: 1;
  display: flex;
  justify-content: center;
}

.nav-menu {
  border-bottom: none;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.status-indicators {
  display: flex;
  align-items: center;
  gap: 8px;
}

.user-dropdown {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 8px;
  border-radius: 4px;
  transition: background-color 0.3s;
}

.user-dropdown:hover {
  background-color: #f5f7fa;
}

.username {
  font-size: 14px;
  color: #303133;
}

.app-main {
  padding: 24px;
  background: #f5f7fa;
  overflow-y: auto;
}

.app-main.full-height {
  padding: 0;
  height: 100vh;
}

.app-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: white;
  border-top: 1px solid #e4e7ed;
  padding: 0 24px;
  font-size: 12px;
  color: #909399;
}

.connection-status {
  display: flex;
  align-items: center;
  gap: 4px;
}

.connected {
  color: #67c23a;
}

.disconnected {
  color: #f56c6c;
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .app-header {
    flex-wrap: wrap;
    padding: 12px;
  }
  
  .header-center {
    order: 3;
    width: 100%;
    justify-content: flex-start;
  }
  
  .nav-menu {
    width: 100%;
  }
  
  .app-main {
    padding: 16px;
  }
}
</style>
