<template>
  <div class="not-found-container">
    <div class="not-found-content">
      <div class="error-code">404</div>
      <div class="error-icon">🤔</div>
      <h1 class="error-title">页面未找到</h1>
      <p class="error-description">
        抱歉，您访问的页面不存在或已被移动。
      </p>
      
      <div class="error-actions">
        <el-button type="primary" @click="goHome">
          <el-icon><House /></el-icon>
          返回首页
        </el-button>
        <el-button @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回上页
        </el-button>
      </div>
      
      <div class="helpful-links">
        <p>您可以尝试以下操作：</p>
        <ul>
          <li><router-link to="/">回到主控台</router-link></li>
          <li><router-link to="/strategy">查看策略管理</router-link></li>
          <li><router-link to="/trading">访问交易监控</router-link></li>
          <li><router-link to="/system">检查系统状态</router-link></li>
        </ul>
      </div>
    </div>
    
    <div class="not-found-illustration">
      <div class="floating-shapes">
        <div class="shape shape-1">📊</div>
        <div class="shape shape-2">⚡</div>
        <div class="shape shape-3">🚀</div>
        <div class="shape shape-4">💼</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { House, ArrowLeft } from '@element-plus/icons-vue'

const router = useRouter()

const goHome = () => {
  router.push('/')
}

const goBack = () => {
  router.go(-1)
}
</script>

<style scoped>
.not-found-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 80vh;
  padding: 40px 20px;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  position: relative;
  overflow: hidden;
}

.not-found-content {
  text-align: center;
  max-width: 500px;
  z-index: 2;
  position: relative;
}

.error-code {
  font-size: 120px;
  font-weight: 800;
  color: #409eff;
  margin-bottom: 20px;
  text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
  animation: bounce 2s infinite;
}

.error-icon {
  font-size: 64px;
  margin-bottom: 20px;
  animation: shake 3s infinite;
}

.error-title {
  font-size: 32px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 16px;
}

.error-description {
  font-size: 16px;
  color: #606266;
  margin-bottom: 32px;
  line-height: 1.6;
}

.error-actions {
  display: flex;
  gap: 16px;
  justify-content: center;
  margin-bottom: 40px;
}

.helpful-links {
  text-align: left;
  background: white;
  padding: 24px;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.05);
}

.helpful-links p {
  margin: 0 0 16px 0;
  font-weight: 600;
  color: #303133;
}

.helpful-links ul {
  margin: 0;
  padding-left: 20px;
}

.helpful-links li {
  margin-bottom: 8px;
}

.helpful-links a {
  color: #409eff;
  text-decoration: none;
  transition: color 0.3s;
}

.helpful-links a:hover {
  color: #66b1ff;
  text-decoration: underline;
}

.not-found-illustration {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  pointer-events: none;
  z-index: 1;
}

.floating-shapes {
  position: absolute;
  width: 100%;
  height: 100%;
}

.shape {
  position: absolute;
  font-size: 24px;
  opacity: 0.1;
  animation: float 6s ease-in-out infinite;
}

.shape-1 {
  top: 20%;
  left: 10%;
  animation-delay: 0s;
}

.shape-2 {
  top: 60%;
  left: 80%;
  animation-delay: 1s;
}

.shape-3 {
  top: 30%;
  right: 15%;
  animation-delay: 2s;
}

.shape-4 {
  bottom: 20%;
  left: 20%;
  animation-delay: 3s;
}

/* 动画效果 */
@keyframes bounce {
  0%, 20%, 50%, 80%, 100% {
    transform: translateY(0);
  }
  40% {
    transform: translateY(-10px);
  }
  60% {
    transform: translateY(-5px);
  }
}

@keyframes shake {
  0%, 100% {
    transform: translateX(0);
  }
  25% {
    transform: translateX(-5px);
  }
  75% {
    transform: translateX(5px);
  }
}

@keyframes float {
  0%, 100% {
    transform: translateY(0) rotate(0deg);
  }
  50% {
    transform: translateY(-20px) rotate(180deg);
  }
}

/* 响应式设计 */
@media (max-width: 768px) {
  .error-code {
    font-size: 80px;
  }
  
  .error-title {
    font-size: 24px;
  }
  
  .error-description {
    font-size: 14px;
  }
  
  .error-actions {
    flex-direction: column;
    align-items: center;
  }
  
  .error-actions .el-button {
    width: 200px;
  }
}
</style>
