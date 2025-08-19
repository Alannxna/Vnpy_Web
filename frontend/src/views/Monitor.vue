<template>
  <div class="monitor-container">
    <!-- 页面标题 -->
    <div class="page-header">
      <h1 class="page-title">
        <el-icon><Monitor /></el-icon>
        系统监控
      </h1>
      <p class="page-description">实时监控系统状态、服务健康度和性能指标</p>
    </div>

    <!-- 概览卡片 -->
    <div class="overview-cards">
      <el-row :gutter="20">
        <el-col :xs="24" :sm="12" :md="6">
          <el-card class="metric-card cpu-card">
            <div class="metric-content">
              <div class="metric-icon">
                <el-icon size="24"><Cpu /></el-icon>
              </div>
              <div class="metric-info">
                <div class="metric-value" :class="getCpuStatusClass()">
                  {{ systemMetrics.cpu_usage?.toFixed(1) || '0.0' }}%
                </div>
                <div class="metric-label">CPU使用率</div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :xs="24" :sm="12" :md="6">
          <el-card class="metric-card memory-card">
            <div class="metric-content">
              <div class="metric-icon">
                <el-icon size="24"><MemoryCard /></el-icon>
              </div>
              <div class="metric-info">
                <div class="metric-value" :class="getMemoryStatusClass()">
                  {{ systemMetrics.memory_usage?.toFixed(1) || '0.0' }}%
                </div>
                <div class="metric-label">内存使用率</div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :xs="24" :sm="12" :md="6">
          <el-card class="metric-card disk-card">
            <div class="metric-content">
              <div class="metric-icon">
                <el-icon size="24"><HardDisk /></el-icon>
              </div>
              <div class="metric-info">
                <div class="metric-value" :class="getDiskStatusClass()">
                  {{ systemMetrics.disk_usage?.toFixed(1) || '0.0' }}%
                </div>
                <div class="metric-label">磁盘使用率</div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :xs="24" :sm="12" :md="6">
          <el-card class="metric-card network-card">
            <div class="metric-content">
              <div class="metric-icon">
                <el-icon size="24"><Connection /></el-icon>
              </div>
              <div class="metric-info">
                <div class="metric-value">
                  {{ systemMetrics.active_connections || 0 }}
                </div>
                <div class="metric-label">活跃连接</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 主要内容区域 -->
    <el-row :gutter="20" class="main-content">
      <!-- 服务状态 -->
      <el-col :xs="24" :lg="12">
        <el-card class="content-card">
          <template #header>
            <div class="card-header">
              <h3>
                <el-icon><Service /></el-icon>
                服务状态
              </h3>
              <el-button 
                type="primary" 
                size="small" 
                @click="refreshServicesHealth"
                :loading="servicesLoading"
              >
                刷新
              </el-button>
            </div>
          </template>
          
          <div class="services-list">
            <div 
              v-for="service in servicesHealth" 
              :key="service.service_name"
              class="service-item"
            >
              <div class="service-info">
                <div class="service-name">{{ service.service_name }}</div>
                <div class="service-details">
                  <span class="response-time">
                    响应时间: {{ service.response_time?.toFixed(3) || '0.000' }}s
                  </span>
                  <span class="last-check">
                    最后检查: {{ formatTime(service.last_check) }}
                  </span>
                </div>
              </div>
              <el-tag 
                :type="getServiceStatusType(service)"
                :effect="service.healthy ? 'light' : 'dark'"
              >
                {{ service.healthy ? '正常' : '异常' }}
              </el-tag>
            </div>
            
            <div v-if="servicesHealth.length === 0" class="empty-state">
              <el-empty description="暂无服务数据" />
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 性能图表 -->
      <el-col :xs="24" :lg="12">
        <el-card class="content-card">
          <template #header>
            <div class="card-header">
              <h3>
                <el-icon><TrendCharts /></el-icon>
                性能趋势
              </h3>
              <el-select 
                v-model="chartTimeRange" 
                size="small" 
                style="width: 120px"
                @change="loadMetricsHistory"
              >
                <el-option label="1小时" value="1" />
                <el-option label="6小时" value="6" />
                <el-option label="24小时" value="24" />
              </el-select>
            </div>
          </template>
          
          <div class="chart-container">
            <div ref="performanceChart" class="performance-chart"></div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 告警规则和通知历史 -->
    <el-row :gutter="20" class="bottom-content">
      <!-- 告警规则 -->
      <el-col :xs="24" :lg="12">
        <el-card class="content-card">
          <template #header>
            <div class="card-header">
              <h3>
                <el-icon><Bell /></el-icon>
                告警规则
              </h3>
              <el-button 
                type="primary" 
                size="small" 
                @click="refreshAlertRules"
                :loading="alertRulesLoading"
              >
                刷新
              </el-button>
            </div>
          </template>
          
          <div class="alert-rules-list">
            <div 
              v-for="rule in alertRules" 
              :key="rule.rule_id"
              class="alert-rule-item"
            >
              <div class="rule-info">
                <div class="rule-name">{{ rule.name }}</div>
                <div class="rule-condition">{{ rule.condition }}</div>
              </div>
              <el-switch 
                v-model="rule.is_enabled"
                @change="updateAlertRule(rule)"
              />
            </div>
            
            <div v-if="alertRules.length === 0" class="empty-state">
              <el-empty description="暂无告警规则" />
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 系统统计 -->
      <el-col :xs="24" :lg="12">
        <el-card class="content-card">
          <template #header>
            <div class="card-header">
              <h3>
                <el-icon><DataAnalysis /></el-icon>
                系统统计
              </h3>
            </div>
          </template>
          
          <div class="stats-grid">
            <div class="stat-item">
              <div class="stat-label">系统运行时间</div>
              <div class="stat-value">{{ formatUptime(serviceStats.uptime_seconds) }}</div>
            </div>
            <div class="stat-item">
              <div class="stat-label">已发送告警</div>
              <div class="stat-value">{{ serviceStats.alerts_sent || 0 }}</div>
            </div>
            <div class="stat-item">
              <div class="stat-label">监控服务数</div>
              <div class="stat-value">{{ serviceStats.monitored_services || 0 }}</div>
            </div>
            <div class="stat-item">
              <div class="stat-label">健康服务数</div>
              <div class="stat-value">{{ serviceStats.healthy_services || 0 }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script>
import { ref, reactive, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { Monitor, Cpu, MemoryCard, HardDisk, Connection, Service, TrendCharts, Bell, DataAnalysis } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { monitorAPI } from '../api/services'

export default {
  name: 'Monitor',
  components: {
    Monitor,
    Cpu,
    MemoryCard,
    HardDisk,
    Connection,
    Service,
    TrendCharts,
    Bell,
    DataAnalysis
  },
  setup() {
    // 响应式数据
    const systemMetrics = reactive({
      cpu_usage: 0,
      memory_usage: 0,
      disk_usage: 0,
      active_connections: 0,
      timestamp: ''
    })
    
    const servicesHealth = ref([])
    const alertRules = ref([])
    const serviceStats = reactive({
      uptime_seconds: 0,
      alerts_sent: 0,
      monitored_services: 0,
      healthy_services: 0
    })
    
    const metricsHistory = ref([])
    const chartTimeRange = ref('1')
    
    // 加载状态
    const servicesLoading = ref(false)
    const alertRulesLoading = ref(false)
    
    // 图表实例
    const performanceChart = ref(null)
    let chartInstance = null
    
    // 自动刷新定时器
    let refreshTimer = null

    // 获取系统指标
    const loadSystemMetrics = async () => {
      try {
        const response = await monitorAPI.getSystemMetrics()
        if (response.success) {
          Object.assign(systemMetrics, response.data)
        }
      } catch (error) {
        console.error('获取系统指标失败:', error)
      }
    }

    // 获取服务健康状态
    const loadServicesHealth = async () => {
      try {
        const response = await monitorAPI.getServicesHealth()
        if (response.success && Array.isArray(response.data)) {
          servicesHealth.value = response.data
        }
      } catch (error) {
        console.error('获取服务健康状态失败:', error)
      }
    }

    // 刷新服务健康状态
    const refreshServicesHealth = async () => {
      servicesLoading.value = true
      try {
        await loadServicesHealth()
        ElMessage.success('服务状态刷新成功')
      } catch (error) {
        ElMessage.error('刷新服务状态失败')
      } finally {
        servicesLoading.value = false
      }
    }

    // 获取告警规则
    const loadAlertRules = async () => {
      try {
        const response = await monitorAPI.getAlertRules()
        if (response.success && Array.isArray(response.data)) {
          alertRules.value = response.data
        }
      } catch (error) {
        console.error('获取告警规则失败:', error)
      }
    }

    // 刷新告警规则
    const refreshAlertRules = async () => {
      alertRulesLoading.value = true
      try {
        await loadAlertRules()
        ElMessage.success('告警规则刷新成功')
      } catch (error) {
        ElMessage.error('刷新告警规则失败')
      } finally {
        alertRulesLoading.value = false
      }
    }

    // 更新告警规则
    const updateAlertRule = async (rule) => {
      try {
        // TODO: 调用API更新告警规则
        ElMessage.success(`告警规则 ${rule.name} 已${rule.is_enabled ? '启用' : '禁用'}`)
      } catch (error) {
        ElMessage.error('更新告警规则失败')
        // 回滚状态
        rule.is_enabled = !rule.is_enabled
      }
    }

    // 获取服务统计信息
    const loadServiceStats = async () => {
      try {
        const response = await monitorAPI.getServiceStats()
        if (response.success) {
          Object.assign(serviceStats, response.data)
        }
      } catch (error) {
        console.error('获取服务统计失败:', error)
      }
    }

    // 获取历史指标数据
    const loadMetricsHistory = async () => {
      try {
        const response = await monitorAPI.getMetricsHistory(parseInt(chartTimeRange.value))
        if (response.success && Array.isArray(response.data)) {
          metricsHistory.value = response.data
          updatePerformanceChart()
        }
      } catch (error) {
        console.error('获取历史指标失败:', error)
      }
    }

    // 更新性能图表
    const updatePerformanceChart = () => {
      if (!chartInstance) return
      
      const timestamps = metricsHistory.value.map(item => 
        new Date(item.timestamp).toLocaleTimeString()
      )
      
      const cpuData = metricsHistory.value.map(item => item.cpu_usage)
      const memoryData = metricsHistory.value.map(item => item.memory_usage)
      const diskData = metricsHistory.value.map(item => item.disk_usage)
      
      const option = {
        title: {
          text: '系统性能趋势',
          textStyle: {
            fontSize: 14,
            color: '#333'
          }
        },
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'cross'
          }
        },
        legend: {
          data: ['CPU使用率', '内存使用率', '磁盘使用率'],
          bottom: 0
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '15%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          boundaryGap: false,
          data: timestamps
        },
        yAxis: {
          type: 'value',
          max: 100,
          axisLabel: {
            formatter: '{value}%'
          }
        },
        series: [
          {
            name: 'CPU使用率',
            type: 'line',
            data: cpuData,
            smooth: true,
            itemStyle: {
              color: '#409eff'
            },
            areaStyle: {
              opacity: 0.1
            }
          },
          {
            name: '内存使用率',
            type: 'line',
            data: memoryData,
            smooth: true,
            itemStyle: {
              color: '#67c23a'
            },
            areaStyle: {
              opacity: 0.1
            }
          },
          {
            name: '磁盘使用率',
            type: 'line',
            data: diskData,
            smooth: true,
            itemStyle: {
              color: '#e6a23c'
            },
            areaStyle: {
              opacity: 0.1
            }
          }
        ]
      }
      
      chartInstance.setOption(option)
    }

    // 初始化性能图表
    const initPerformanceChart = async () => {
      await nextTick()
      if (performanceChart.value) {
        chartInstance = echarts.init(performanceChart.value)
        window.addEventListener('resize', () => {
          chartInstance?.resize()
        })
      }
    }

    // 状态样式类
    const getCpuStatusClass = () => {
      const usage = systemMetrics.cpu_usage
      if (usage > 80) return 'status-danger'
      if (usage > 60) return 'status-warning'
      return 'status-success'
    }

    const getMemoryStatusClass = () => {
      const usage = systemMetrics.memory_usage
      if (usage > 85) return 'status-danger'
      if (usage > 70) return 'status-warning'
      return 'status-success'
    }

    const getDiskStatusClass = () => {
      const usage = systemMetrics.disk_usage
      if (usage > 90) return 'status-danger'
      if (usage > 80) return 'status-warning'
      return 'status-success'
    }

    const getServiceStatusType = (service) => {
      if (service.healthy) return 'success'
      return 'danger'
    }

    // 工具函数
    const formatTime = (timeStr) => {
      if (!timeStr || timeStr === 'never') return '从未'
      return new Date(timeStr).toLocaleString()
    }

    const formatUptime = (seconds) => {
      if (!seconds) return '0秒'
      
      const days = Math.floor(seconds / 86400)
      const hours = Math.floor((seconds % 86400) / 3600)
      const minutes = Math.floor((seconds % 3600) / 60)
      
      if (days > 0) return `${days}天 ${hours}小时`
      if (hours > 0) return `${hours}小时 ${minutes}分钟`
      return `${minutes}分钟`
    }

    // 加载所有数据
    const loadAllData = async () => {
      await Promise.all([
        loadSystemMetrics(),
        loadServicesHealth(),
        loadAlertRules(),
        loadServiceStats(),
        loadMetricsHistory()
      ])
    }

    // 开始自动刷新
    const startAutoRefresh = () => {
      refreshTimer = setInterval(async () => {
        await loadSystemMetrics()
        await loadServicesHealth()
        await loadServiceStats()
      }, 30000) // 每30秒刷新一次
    }

    // 停止自动刷新
    const stopAutoRefresh = () => {
      if (refreshTimer) {
        clearInterval(refreshTimer)
        refreshTimer = null
      }
    }

    // 生命周期
    onMounted(async () => {
      await initPerformanceChart()
      await loadAllData()
      startAutoRefresh()
    })

    onUnmounted(() => {
      stopAutoRefresh()
      chartInstance?.dispose()
    })

    return {
      // 数据
      systemMetrics,
      servicesHealth,
      alertRules,
      serviceStats,
      chartTimeRange,
      
      // 加载状态
      servicesLoading,
      alertRulesLoading,
      
      // 图表
      performanceChart,
      
      // 方法
      refreshServicesHealth,
      refreshAlertRules,
      updateAlertRule,
      loadMetricsHistory,
      
      // 工具函数
      getCpuStatusClass,
      getMemoryStatusClass,
      getDiskStatusClass,
      getServiceStatusType,
      formatTime,
      formatUptime
    }
  }
}
</script>

<style scoped>
.monitor-container {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: calc(100vh - 60px);
}

.page-header {
  margin-bottom: 24px;
  text-align: center;
}

.page-title {
  font-size: 28px;
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.page-description {
  color: #7f8c8d;
  font-size: 16px;
  margin: 0;
}

.overview-cards {
  margin-bottom: 24px;
}

.metric-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.metric-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
}

.metric-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.metric-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.cpu-card .metric-icon { background: linear-gradient(135deg, #667eea, #764ba2); }
.memory-card .metric-icon { background: linear-gradient(135deg, #f093fb, #f5576c); }
.disk-card .metric-icon { background: linear-gradient(135deg, #4facfe, #00f2fe); }
.network-card .metric-icon { background: linear-gradient(135deg, #43e97b, #38f9d7); }

.metric-info {
  flex: 1;
}

.metric-value {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 4px;
}

.metric-value.status-success { color: #67c23a; }
.metric-value.status-warning { color: #e6a23c; }
.metric-value.status-danger { color: #f56c6c; }

.metric-label {
  color: #909399;
  font-size: 14px;
}

.main-content,
.bottom-content {
  margin-bottom: 24px;
}

.content-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  height: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #2c3e50;
  display: flex;
  align-items: center;
  gap: 8px;
}

.services-list {
  max-height: 300px;
  overflow-y: auto;
}

.service-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.service-item:last-child {
  border-bottom: none;
}

.service-info {
  flex: 1;
}

.service-name {
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 4px;
}

.service-details {
  font-size: 12px;
  color: #909399;
  display: flex;
  gap: 16px;
}

.chart-container {
  height: 300px;
}

.performance-chart {
  width: 100%;
  height: 100%;
}

.alert-rules-list {
  max-height: 300px;
  overflow-y: auto;
}

.alert-rule-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.alert-rule-item:last-child {
  border-bottom: none;
}

.rule-info {
  flex: 1;
}

.rule-name {
  font-weight: 600;
  color: #2c3e50;
  margin-bottom: 4px;
}

.rule-condition {
  font-size: 12px;
  color: #909399;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.stat-item {
  text-align: center;
  padding: 16px;
  background: #f8f9fa;
  border-radius: 8px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 20px;
  font-weight: 600;
  color: #2c3e50;
}

.empty-state {
  padding: 40px 0;
  text-align: center;
}

@media (max-width: 768px) {
  .monitor-container {
    padding: 16px;
  }
  
  .page-title {
    font-size: 24px;
  }
  
  .metric-content {
    gap: 12px;
  }
  
  .metric-value {
    font-size: 20px;
  }
  
  .stats-grid {
    grid-template-columns: 1fr;
  }
}
</style>
