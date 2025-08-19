<template>
  <div class="strategy-page">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>⚡ 策略管理</h2>
      <p>CTA策略创建、配置、启停和监控</p>
    </div>

    <!-- 控制面板 -->
    <el-card class="control-panel" shadow="hover">
      <template #header>
        <div class="panel-header">
          <h3>🎛️ 策略控制面板</h3>
          <div class="header-actions">
            <el-button type="primary" @click="refreshStrategies" :loading="loading">
              <el-icon><Refresh /></el-icon>
              刷新策略
            </el-button>
            <el-button type="success" @click="showCreateDialog = true">
              <el-icon><Plus /></el-icon>
              创建策略
            </el-button>
          </div>
        </div>
      </template>

      <!-- 批量操作按钮 -->
      <div class="batch-actions">
        <el-button-group>
          <el-button @click="initAllStrategies" :loading="batchLoading.init">
            🔧 初始化全部
          </el-button>
          <el-button @click="startAllStrategies" :loading="batchLoading.start" type="success">
            🚀 启动全部
          </el-button>
          <el-button @click="stopAllStrategies" :loading="batchLoading.stop" type="danger">
            🛑 停止全部
          </el-button>
        </el-button-group>
        
        <div class="strategy-stats">
          <el-tag type="info">总计: {{ strategies.length }}</el-tag>
          <el-tag type="success">运行中: {{ runningCount }}</el-tag>
          <el-tag type="warning">已停止: {{ stoppedCount }}</el-tag>
        </div>
      </div>
    </el-card>

    <!-- 策略列表 -->
    <el-card class="strategy-table-card" shadow="hover">
      <template #header>
        <h3>📋 策略列表</h3>
      </template>

      <el-table 
        :data="strategies" 
        v-loading="loading" 
        stripe 
        height="500"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        
        <el-table-column prop="strategy_name" label="策略名称" width="200">
          <template #default="{ row }">
            <el-tag :type="getStrategyTagType(row.status)">
              {{ row.strategy_name }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="class_name" label="策略类型" width="150" />

        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-badge 
              :value="getStatusText(row.status)" 
              :type="getStatusType(row.status)"
              is-dot
            />
          </template>
        </el-table-column>

        <el-table-column prop="vt_symbol" label="交易品种" width="120" />

        <el-table-column prop="pos" label="持仓" width="100">
          <template #default="{ row }">
            <span :class="{ 'pos-long': row.pos > 0, 'pos-short': row.pos < 0 }">
              {{ row.pos }}
            </span>
          </template>
        </el-table-column>

        <el-table-column prop="pnl" label="盈亏" width="120">
          <template #default="{ row }">
            <span :class="{ 'profit': row.pnl > 0, 'loss': row.pnl < 0 }">
              {{ formatMoney(row.pnl) }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="300">
          <template #default="{ row }">
            <el-button-group>
              <el-button 
                size="small" 
                @click="initStrategy(row)" 
                :disabled="row.status !== 'stopped'"
              >
                🔧 初始化
              </el-button>
              <el-button 
                size="small" 
                type="success" 
                @click="startStrategy(row)"
                :disabled="row.status !== 'initialized'"
              >
                🚀 启动
              </el-button>
              <el-button 
                size="small" 
                type="danger" 
                @click="stopStrategy(row)"
                :disabled="row.status === 'stopped'"
              >
                🛑 停止
              </el-button>
              <el-button 
                size="small" 
                type="primary" 
                @click="viewStrategy(row)"
              >
                📊 详情
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 创建策略对话框 -->
    <el-dialog v-model="showCreateDialog" title="创建新策略" width="600px">
      <el-form :model="newStrategy" label-width="120px">
        <el-form-item label="策略名称" required>
          <el-input v-model="newStrategy.strategy_name" placeholder="请输入策略名称" />
        </el-form-item>
        
        <el-form-item label="策略类型" required>
          <el-select v-model="newStrategy.class_name" placeholder="选择策略类型">
            <el-option 
              v-for="cls in strategyClasses" 
              :key="cls" 
              :label="cls" 
              :value="cls" 
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="交易品种" required>
          <el-input v-model="newStrategy.vt_symbol" placeholder="如: rb2310.SHFE" />
        </el-form-item>
        
        <el-form-item label="策略参数">
          <el-input 
            v-model="newStrategy.setting" 
            type="textarea" 
            :rows="4"
            placeholder="请输入JSON格式的参数配置"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="createStrategy">创建策略</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Plus } from '@element-plus/icons-vue'
import { api, wsManager } from '../api/client'

// 响应式数据
const loading = ref(false)
const strategies = ref([
  // 模拟数据
  {
    strategy_name: 'DualThrust_IF2312',
    class_name: 'DualThrustStrategy',
    status: 'trading',
    vt_symbol: 'IF2312.CFFEX',
    pos: 2,
    pnl: 1250.50
  },
  {
    strategy_name: 'BollBands_IH2312',
    class_name: 'BollingerBandsStrategy',
    status: 'stopped',
    vt_symbol: 'IH2312.CFFEX',
    pos: 0,
    pnl: -580.30
  },
  {
    strategy_name: 'MACross_IC2312',
    class_name: 'MACrossStrategy',
    status: 'initialized',
    vt_symbol: 'IC2312.CFFEX',
    pos: -1,
    pnl: 890.75
  }
])

const strategyClasses = ref([
  'DualThrustStrategy',
  'BollingerBandsStrategy',
  'MACrossStrategy',
  'RSIStrategy',
  'KDJStrategy'
])

const selectedStrategies = ref([])
const showCreateDialog = ref(false)

const batchLoading = reactive({
  init: false,
  start: false,
  stop: false
})

const newStrategy = reactive({
  strategy_name: '',
  class_name: '',
  vt_symbol: '',
  setting: '{}'
})

// 计算属性
const runningCount = computed(() => 
  strategies.value.filter(s => s.status === 'trading').length
)

const stoppedCount = computed(() => 
  strategies.value.filter(s => s.status === 'stopped').length
)

// 方法
const refreshStrategies = async () => {
  try {
    loading.value = true
    // const response = await api.get('/api/v1/strategies')
    // strategies.value = response.data || []
    
    // 模拟延迟
    await new Promise(resolve => setTimeout(resolve, 1000))
    ElMessage.success('策略列表刷新成功')
  } catch (error) {
    console.error('刷新策略失败:', error)
    ElMessage.error('刷新策略失败')
  } finally {
    loading.value = false
  }
}

const initStrategy = async (strategy) => {
  try {
    // await api.post(`/api/v1/strategies/${strategy.strategy_name}/init`)
    strategy.status = 'initialized'
    ElMessage.success(`策略 ${strategy.strategy_name} 初始化成功`)
  } catch (error) {
    ElMessage.error(`初始化失败: ${error.message}`)
  }
}

const startStrategy = async (strategy) => {
  try {
    // await api.post(`/api/v1/strategies/${strategy.strategy_name}/start`)
    strategy.status = 'trading'
    ElMessage.success(`策略 ${strategy.strategy_name} 启动成功`)
  } catch (error) {
    ElMessage.error(`启动失败: ${error.message}`)
  }
}

const stopStrategy = async (strategy) => {
  try {
    // await api.post(`/api/v1/strategies/${strategy.strategy_name}/stop`)
    strategy.status = 'stopped'
    ElMessage.success(`策略 ${strategy.strategy_name} 停止成功`)
  } catch (error) {
    ElMessage.error(`停止失败: ${error.message}`)
  }
}

const initAllStrategies = async () => {
  try {
    batchLoading.init = true
    // await api.post('/api/v1/strategies/init_all')
    strategies.value.forEach(s => {
      if (s.status === 'stopped') {
        s.status = 'initialized'
      }
    })
    ElMessage.success('所有策略初始化成功')
  } catch (error) {
    ElMessage.error(`批量初始化失败: ${error.message}`)
  } finally {
    batchLoading.init = false
  }
}

const startAllStrategies = async () => {
  try {
    batchLoading.start = true
    // await api.post('/api/v1/strategies/start_all')
    strategies.value.forEach(s => {
      if (s.status === 'initialized') {
        s.status = 'trading'
      }
    })
    ElMessage.success('所有策略启动成功')
  } catch (error) {
    ElMessage.error(`批量启动失败: ${error.message}`)
  } finally {
    batchLoading.start = false
  }
}

const stopAllStrategies = async () => {
  try {
    await ElMessageBox.confirm('确定要停止所有策略吗？', '确认操作', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    batchLoading.stop = true
    // await api.post('/api/v1/strategies/stop_all')
    strategies.value.forEach(s => {
      if (s.status === 'trading') {
        s.status = 'stopped'
      }
    })
    ElMessage.success('所有策略停止成功')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(`批量停止失败: ${error.message}`)
    }
  } finally {
    batchLoading.stop = false
  }
}

const createStrategy = async () => {
  try {
    const strategyData = {
      ...newStrategy,
      setting: JSON.parse(newStrategy.setting || '{}')
    }
    
    // await api.post('/api/v1/strategies', strategyData)
    
    // 模拟添加到列表
    strategies.value.push({
      ...strategyData,
      status: 'stopped',
      pos: 0,
      pnl: 0
    })
    
    ElMessage.success('策略创建成功')
    showCreateDialog.value = false
    
    // 重置表单
    Object.assign(newStrategy, {
      strategy_name: '',
      class_name: '',
      vt_symbol: '',
      setting: '{}'
    })
  } catch (error) {
    ElMessage.error(`创建策略失败: ${error.message}`)
  }
}

// 工具函数
const getStrategyTagType = (status) => {
  const typeMap = {
    'stopped': 'info',
    'initialized': 'warning', 
    'trading': 'success'
  }
  return typeMap[status] || 'info'
}

const getStatusText = (status) => {
  const textMap = {
    'stopped': '已停止',
    'initialized': '已初始化',
    'trading': '运行中'
  }
  return textMap[status] || status
}

const getStatusType = (status) => {
  const typeMap = {
    'stopped': 'info',
    'initialized': 'warning',
    'trading': 'success'
  }
  return typeMap[status] || 'info'
}

const formatMoney = (amount) => {
  return new Intl.NumberFormat('zh-CN', {
    style: 'currency',
    currency: 'CNY'
  }).format(amount)
}

const handleSelectionChange = (selection) => {
  selectedStrategies.value = selection
}

const viewStrategy = (strategy) => {
  ElMessage.info(`查看策略 ${strategy.strategy_name} 详情功能开发中...`)
}

// WebSocket连接
const setupWebSocket = () => {
  wsManager.subscribe('vnpy_core', (data) => {
    if (data.type === 'strategy_update') {
      const strategy = strategies.value.find(s => s.strategy_name === data.strategy_name)
      if (strategy) {
        Object.assign(strategy, data.data)
      }
    }
  })
}

// 生命周期
onMounted(async () => {
  await refreshStrategies()
  setupWebSocket()
})
</script>

<style scoped>
.strategy-page {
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

.control-panel {
  margin-bottom: 20px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.panel-header h3 {
  margin: 0;
  color: #303133;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.batch-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.strategy-stats {
  display: flex;
  gap: 8px;
}

.pos-long {
  color: #f56c6c;
  font-weight: bold;
}

.pos-short {
  color: #67c23a;
  font-weight: bold;
}

.profit {
  color: #f56c6c;
  font-weight: bold;
}

.loss {
  color: #67c23a;
  font-weight: bold;
}

.strategy-table-card {
  margin-top: 20px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .panel-header {
    flex-direction: column;
    gap: 16px;
  }
  
  .batch-actions {
    flex-direction: column;
    gap: 16px;
  }
  
  .header-actions {
    width: 100%;
    justify-content: center;
  }
}
</style>
