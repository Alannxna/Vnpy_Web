<template>
  <div class="dashboard">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>📊 主控台</h2>
      <p>VnPy量化交易系统综合监控面板</p>
    </div>

    <!-- 系统状态卡片 -->
    <el-row :gutter="20" class="status-cards">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="status-card services" shadow="hover">
          <div class="status-content">
            <div class="status-icon">🚀</div>
            <div class="status-info">
              <div class="status-value">{{ systemStatus.services.online }}/{{ systemStatus.services.total }}</div>
              <div class="status-label">服务状态</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="status-card strategies" shadow="hover">
          <div class="status-content">
            <div class="status-icon">⚡</div>
            <div class="status-info">
              <div class="status-value">{{ systemStatus.strategies.running }}</div>
              <div class="status-label">运行策略</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="status-card orders" shadow="hover">
          <div class="status-content">
            <div class="status-icon">📋</div>
            <div class="status-info">
              <div class="status-value">{{ systemStatus.orders.active }}</div>
              <div class="status-label">活跃订单</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card class="status-card pnl" shadow="hover">
          <div class="status-content">
            <div class="status-icon">💰</div>
            <div class="status-info">
              <div class="status-value" :class="{ profit: systemStatus.pnl.total > 0, loss: systemStatus.pnl.total < 0 }">
                {{ formatMoney(systemStatus.pnl.total) }}
              </div>
              <div class="status-label">今日盈亏</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 快速操作面板 -->
    <el-row :gutter="20" class="quick-actions">
      <el-col :xs="24" :lg="16">
        <el-card class="action-card" shadow="hover">
          <template #header>
            <h3>🎛️ 快速操作</h3>
          </template>
          
          <div class="action-buttons">
            <el-button-group>
              <el-button type="primary" @click="$router.push('/strategy')">
                <el-icon><SetUp /></el-icon>
                策略管理
              </el-button>
              <el-button type="success" @click="startAllStrategies">
                <el-icon><VideoPlay /></el-icon>
                启动全部策略
              </el-button>
              <el-button type="danger" @click="stopAllStrategies">
                <el-icon><VideoPause /></el-icon>
                停止全部策略
              </el-button>
            </el-button-group>
            
            <el-button-group style="margin-left: 20px;">
              <el-button @click="$router.push('/trading')">
                <el-icon><TrendCharts /></el-icon>
                交易监控
              </el-button>
              <el-button @click="$router.push('/data')">
                <el-icon><DataAnalysis /></el-icon>
                数据分析
              </el-button>
              <el-button @click="$router.push('/system')">
                <el-icon><Monitor /></el-icon>
                系统监控
              </el-button>
            </el-button-group>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="8">
        <el-card class="notification-card" shadow="hover">
          <template #header>
            <h3>📢 系统通知</h3>
          </template>
          
          <div class="notifications">
            <div v-for="notification in notifications" :key="notification.id" class="notification-item">
              <el-icon :class="`notification-icon ${notification.type}`">
                <component :is="getNotificationIcon(notification.type)" />
              </el-icon>
              <div class="notification-content">
                <div class="notification-message">{{ notification.message }}</div>
                <div class="notification-time">{{ formatTime(notification.time) }}</div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 市场概览 -->
    <el-row :gutter="20" class="market-overview">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <h3>📈 市场概览</h3>
              <el-button size="small" @click="refreshMarketData">
                <el-icon><Refresh /></el-icon>
                刷新数据
              </el-button>
            </div>
          </template>
          
          <div v-loading="marketLoading" class="market-data">
            <div v-for="market in marketData" :key="market.symbol" class="market-item">
              <div class="market-symbol">{{ market.symbol }}</div>
              <div class="market-price" :class="{ up: market.change > 0, down: market.change < 0 }">
                {{ market.price }}
              </div>
              <div class="market-change" :class="{ up: market.change > 0, down: market.change < 0 }">
                {{ market.change > 0 ? '+' : '' }}{{ market.change.toFixed(2) }}
                ({{ market.changePercent > 0 ? '+' : '' }}{{ market.changePercent.toFixed(2) }}%)
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  SetUp, VideoPlay, VideoPause, TrendCharts, DataAnalysis, Monitor, 
  Refresh, InfoFilled, WarningFilled, SuccessFilled 
} from '@element-plus/icons-vue'
import { wsManager } from '../api/client.js'

// 响应式数据
const systemStatus = reactive({
  services: { online: 5, total: 5 },
  strategies: { running: 3, total: 8 },
  orders: { active: 12 },
  pnl: { total: 15680.50 }
})

const notifications = ref([
  {
    id: 1,
    type: 'success',
    message: '策略 DualThrust_IF2312 启动成功',
    time: new Date(Date.now() - 300000) // 5分钟前
  },
  {
    id: 2,
    type: 'warning',
    message: 'CTP网关连接不稳定',
    time: new Date(Date.now() - 600000) // 10分钟前
  },
  {
    id: 3,
    type: 'info',
    message: '系统自动备份完成',
    time: new Date(Date.now() - 1800000) // 30分钟前
  }
])

const marketData = ref([
  { symbol: 'IF2312', price: 3856.2, change: 12.4, changePercent: 0.32 },
  { symbol: 'IH2312', price: 2567.8, change: -8.6, changePercent: -0.33 },
  { symbol: 'IC2312', price: 5234.1, change: 25.7, changePercent: 0.49 },
  { symbol: 'IM2312', price: 2189.3, change: 3.2, changePercent: 0.15 }
])

const marketLoading = ref(false)

// 方法
const formatMoney = (amount) => {
  return new Intl.NumberFormat('zh-CN', {
    style: 'currency',
    currency: 'CNY',
    minimumFractionDigits: 2
  }).format(amount)
}

const formatTime = (time) => {
  return new Intl.DateTimeFormat('zh-CN', {
    hour: '2-digit',
    minute: '2-digit'
  }).format(time)
}

const getNotificationIcon = (type) => {
  const iconMap = {
    success: SuccessFilled,
    warning: WarningFilled,
    info: InfoFilled
  }
  return iconMap[type] || InfoFilled
}

const startAllStrategies = async () => {
  try {
    await ElMessageBox.confirm('确定要启动所有策略吗？', '确认操作', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    // 这里调用API启动所有策略
    ElMessage.success('正在启动所有策略...')
  } catch {
    // 用户取消操作
  }
}

const stopAllStrategies = async () => {
  try {
    await ElMessageBox.confirm('确定要停止所有策略吗？', '确认操作', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    // 这里调用API停止所有策略
    ElMessage.success('正在停止所有策略...')
  } catch {
    // 用户取消操作
  }
}

const refreshMarketData = async () => {
  marketLoading.value = true
  
  try {
    // 模拟API调用
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    // 模拟更新市场数据
    marketData.value.forEach(item => {
      const randomChange = (Math.random() - 0.5) * 20
      item.change = randomChange
      item.changePercent = (randomChange / item.price) * 100
    })
    
    ElMessage.success('市场数据已更新')
  } catch (error) {
    ElMessage.error('更新市场数据失败')
  } finally {
    marketLoading.value = false
  }
}

// WebSocket连接和实时数据更新
const setupWebSocket = () => {
  wsManager.connect('vnpy_core', 'ws://localhost:8006/ws')
  
  wsManager.subscribe('vnpy_core', (data) => {
    switch (data.type) {
      case 'strategy_update':
        // 更新策略状态
        console.log('策略状态更新:', data)
        break
        
      case 'market_data':
        // 更新市场数据
        const market = marketData.value.find(m => m.symbol === data.symbol)
        if (market) {
          market.price = data.price
          market.change = data.change
          market.changePercent = data.changePercent
        }
        break
        
      case 'notification':
        // 新增通知
        notifications.value.unshift({
          id: Date.now(),
          type: data.level,
          message: data.message,
          time: new Date()
        })
        
        // 最多保留10条通知
        if (notifications.value.length > 10) {
          notifications.value = notifications.value.slice(0, 10)
        }
        break
    }
  })
}

// 生命周期
onMounted(() => {
  setupWebSocket()
  
  // 定时刷新系统状态
  const statusInterval = setInterval(() => {
    // 这里可以调用API获取最新系统状态
  }, 30000) // 30秒更新一次
  
  onUnmounted(() => {
    clearInterval(statusInterval)
    wsManager.disconnect('vnpy_core')
  })
})
</script>

<style scoped>
.dashboard {
  padding: 0;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 24px;
  font-weight: 600;
}

.page-header p {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.status-cards {
  margin-bottom: 24px;
}

.status-card {
  transition: transform 0.2s;
  cursor: pointer;
}

.status-card:hover {
  transform: translateY(-2px);
}

.status-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.status-icon {
  font-size: 32px;
  width: 48px;
  text-align: center;
}

.status-info {
  flex: 1;
}

.status-value {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.status-value.profit {
  color: #67c23a;
}

.status-value.loss {
  color: #f56c6c;
}

.status-label {
  font-size: 12px;
  color: #909399;
}

.quick-actions {
  margin-bottom: 24px;
}

.action-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}

.notifications {
  max-height: 200px;
  overflow-y: auto;
}

.notification-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid #f0f2f5;
}

.notification-item:last-child {
  border-bottom: none;
}

.notification-icon {
  margin-top: 2px;
}

.notification-icon.success {
  color: #67c23a;
}

.notification-icon.warning {
  color: #e6a23c;
}

.notification-icon.info {
  color: #409eff;
}

.notification-content {
  flex: 1;
}

.notification-message {
  font-size: 13px;
  color: #303133;
  margin-bottom: 2px;
}

.notification-time {
  font-size: 12px;
  color: #c0c4cc;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.market-data {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
}

.market-item {
  padding: 16px;
  background: #f9fafc;
  border-radius: 4px;
  text-align: center;
}

.market-symbol {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.market-price {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 4px;
}

.market-change {
  font-size: 12px;
}

.market-price.up,
.market-change.up {
  color: #f56c6c;
}

.market-price.down,
.market-change.down {
  color: #67c23a;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .action-buttons {
    flex-direction: column;
  }
  
  .market-data {
    grid-template-columns: 1fr 1fr;
  }
}
</style>
