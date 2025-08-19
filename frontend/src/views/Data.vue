<template>
  <div class="data-page">
    <div class="page-header">
      <h2>📊 数据分析</h2>
      <p>历史数据查询、技术指标计算和回测分析</p>
    </div>

    <el-row :gutter="20">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <h3>🚧 功能开发中</h3>
          </template>
          <div style="text-align: center; padding: 60px 0;">
            <div style="font-size: 64px; margin-bottom: 20px;">📈</div>
            <h3>数据分析功能正在开发中</h3>
            <p style="color: #909399; margin: 16px 0;">即将支持K线图表、技术指标、回测分析等功能</p>
            <el-button type="primary" @click="$router.push('/')">返回主控台</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
// 数据分析页面 - 开发中
</script>

<style scoped>
.data-page {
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
</style>
