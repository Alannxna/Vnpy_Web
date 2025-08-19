<template>
  <!-- 全局通知组件 - 这个组件主要用于管理全局消息 -->
  <div class="global-notification">
    <!-- 这里可以添加全局的消息通知逻辑 -->
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { ElNotification } from 'element-plus'
import { wsManager } from '../api/client'

// 监听WebSocket消息并显示通知
onMounted(() => {
  // 监听来自后端的通知消息
  wsManager.subscribe('vnpy_core', (data) => {
    if (data.type === 'notification') {
      showNotification(data)
    }
  })
})

const showNotification = (data) => {
  const typeMap = {
    'success': 'success',
    'warning': 'warning', 
    'error': 'error',
    'info': 'info'
  }

  ElNotification({
    title: data.title || '系统通知',
    message: data.message,
    type: typeMap[data.level] || 'info',
    duration: data.duration || 4500,
    position: 'top-right'
  })
}
</script>

<style scoped>
.global-notification {
  /* 全局通知组件样式 */
}
</style>
