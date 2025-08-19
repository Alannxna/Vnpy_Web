<template>
  <div class="system-page">
    <div class="page-header">
      <h2>🖥️ 系统监控</h2>
      <p>系统状态监控、服务健康检查和性能指标</p>
    </div>

    <el-row :gutter="20">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <h3>🚧 功能开发中</h3>
          </template>
          <div style="text-align: center; padding: 60px 0;">
            <div style="font-size: 64px; margin-bottom: 20px;">🔧</div>
            <h3>系统监控功能正在开发中</h3>
            <p style="color: #909399; margin: 16px 0;">即将支持服务状态、系统指标、告警通知等功能</p>
            <el-button type="primary" @click="$router.push('/')">返回主控台</el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
// 系统监控页面 - 开发中
</script>

<style scoped>
.system-page {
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
