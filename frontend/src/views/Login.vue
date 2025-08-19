<template>
    <div class="login-container">
      <div class="login-background">
        <div class="background-pattern"></div>
      </div>
      
      <div class="login-box">
        <div class="login-header">
          <img src="/favicon.svg" alt="VnPy" class="login-logo" />
        </div>
        
        <form class="login-form" @submit.prevent="handleLogin" ref="loginFormRef">
          <div class="form-group">
            <input
              v-model="loginForm.username"
              type="text"
              placeholder="用户名"
              class="form-input"
              name="username"
              required
            />
          </div>
          
          <div class="form-group password-group">
            <input
              v-model="loginForm.password"
              :type="showPassword ? 'text' : 'password'"
              placeholder="密码"
              class="form-input password-input"
              name="password"
              required
              @keyup.enter="handleLogin"
            />
            <button
              type="button"
              class="password-toggle"
              @click="togglePasswordVisibility"
              :title="showPassword ? '隐藏密码' : '显示密码'"
            >
              <svg v-if="showPassword" class="eye-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.878 9.878L6.05 6.05m3.828 3.828L12 12m0 0l3.88 3.88M12 12V8.2"></path>
              </svg>
              <svg v-else class="eye-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                <circle cx="12" cy="12" r="3"></circle>
              </svg>
            </button>
          </div>
          
          <div class="form-options">
            <label class="checkbox-container">
              <input v-model="loginForm.remember" type="checkbox" class="checkbox-input" name="remember">
              <span class="checkbox-mark"></span>
              <span class="checkbox-label">记住我</span>
            </label>
            <button type="button" class="forgot-link">忘记密码？</button>
          </div>
          
          <button 
            type="submit"
            :disabled="loading"
            class="login-button"
          >
            <span v-if="loading" class="loading-spinner"></span>
            {{ loading ? '登录中...' : '登录' }}
          </button>
          

        </form>
        
        <div class="login-footer">
          <p class="register-link">
            还没有账户？
            <button 
              type="button"
              class="link-button" 
              @click="handleRegisterClick"
            >
              立即注册
            </button>
          </p>
        </div>
      </div>
      

    </div>
  </template>
  
  <script setup>
  import { ref, reactive } from 'vue'
  import { useRouter, useRoute } from 'vue-router'
  import { ElMessage } from 'element-plus'
  import { User, Lock, InfoFilled } from '@element-plus/icons-vue'
  import { useUserStore } from '../store/user'
  
  const router = useRouter()
  const route = useRoute()
  const userStore = useUserStore()
  
  // 响应式数据
  const loginFormRef = ref()
  const loading = ref(false)
  const showPassword = ref(false)
  
  const loginForm = reactive({
    username: 'admin',
    password: '123456',
    remember: false
  })
  
  const loginRules = {
    username: [
      { required: true, message: '请输入用户名', trigger: 'blur' },
      { min: 2, max: 20, message: '用户名长度在2-20个字符', trigger: 'blur' }
    ],
    password: [
      { required: true, message: '请输入密码', trigger: 'blur' },
      { min: 6, max: 20, message: '密码长度在6-20个字符', trigger: 'blur' }
    ]
  }
  

  
  // 方法
  const handleLogin = async () => {
    // 简单的前端验证
    if (!loginForm.username.trim()) {
      ElMessage.error('请输入用户名')
      return
    }
    
    if (!loginForm.password.trim()) {
      ElMessage.error('请输入密码')
      return
    }
    
    if (loginForm.username.length < 2) {
      ElMessage.error('用户名长度至少2个字符')
      return
    }
    
    if (loginForm.password.length < 6) {
      ElMessage.error('密码长度至少6个字符')
      return
    }
    
    try {
      loading.value = true
      
      // 执行登录
      await userStore.login({
        username: loginForm.username,
        password: loginForm.password
      })
      
      // 保存记住我的状态
      if (loginForm.remember) {
        localStorage.setItem('vnpy_remember', 'true')
        localStorage.setItem('vnpy_username', loginForm.username)
      } else {
        localStorage.removeItem('vnpy_remember')
        localStorage.removeItem('vnpy_username')
      }
      
      ElMessage.success('登录成功！')
      
      // 跳转到目标页面或首页
      const redirect = route.query.redirect || '/'
      router.push(redirect)
      
    } catch (error) {
      console.error('登录失败:', error)
      // 错误信息已在store中处理，这里不需要重复提示
    } finally {
      loading.value = false
    }
  }
  

  
  // 页面加载时恢复记住的用户名
  if (localStorage.getItem('vnpy_remember') === 'true') {
    const savedUsername = localStorage.getItem('vnpy_username')
    if (savedUsername) {
      loginForm.username = savedUsername
      loginForm.remember = true
    }
  }
  
  // 注册按钮点击处理
  const handleRegisterClick = () => {
    router.push('/register')
  }
  
  // 切换密码可见性
  const togglePasswordVisibility = () => {
    showPassword.value = !showPassword.value
  }
  

  </script>
  
  <style scoped>
  .login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #2A0000 0%, #400000 50%, #300000 100%);
  position: relative;
  overflow: hidden;
}
  
  .login-background {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    opacity: 0.1;
  }
  
  .background-pattern {
    width: 100%;
    height: 100%;
    background: url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff' fill-opacity='0.1'%3E%3Ccircle cx='30' cy='30' r='2'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E") repeat;
  }
  
  .login-box {
  width: 400px;
  padding: 40px;
  background: #1a1a1a;
  border-radius: 12px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.5);
  position: relative;
  z-index: 1;
}
  
  .login-header {
    text-align: center;
    margin-bottom: 32px;
  }
  
  .login-logo {
    width: 64px;
    height: 64px;
    margin-bottom: 16px;
  }
  
  .login-title {
    margin: 0 0 8px 0;
    font-size: 24px;
    font-weight: 600;
    color: #ffffff;
  }
  
  .login-subtitle {
    margin: 0;
    font-size: 14px;
    color: #909399;
  }
  
  .login-form {
    width: 100%;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }
  
  .form-group {
    position: relative;
  }
  
  .password-group {
    position: relative;
    display: flex;
    align-items: center;
  }
  
  .form-input {
    width: 100%;
    height: 48px;
    padding: 12px 16px;
    background: #2a2a2a;
    border: 1px solid #404040;
    border-radius: 8px;
    color: #ffffff;
    font-size: 15px;
    transition: all 0.2s ease;
    box-sizing: border-box;
  }
  
  .form-input:focus {
    outline: none;
    border-color: #666666;
    background: #333333;
  }
  
  .form-input::placeholder {
    color: #888888;
  }
  
  .password-input {
    padding-right: 48px;
  }
  
  .password-toggle {
    position: absolute;
    right: 12px;
    top: 50%;
    transform: translateY(-50%);
    background: none;
    border: none;
    cursor: pointer;
    padding: 4px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 4px;
    transition: background-color 0.2s ease;
  }
  
  .password-toggle:hover {
    background-color: rgba(255, 255, 255, 0.1);
  }
  
  .eye-icon {
    width: 18px;
    height: 18px;
    color: #888888;
    transition: color 0.2s ease;
  }
  
  .password-toggle:hover .eye-icon {
    color: #cccccc;
  }
  
  .form-options {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin: -8px 0;
  }
  
  .checkbox-container {
    display: flex;
    align-items: center;
    cursor: pointer;
    user-select: none;
  }
  
  .checkbox-input {
    display: none;
  }
  
  .checkbox-mark {
    width: 16px;
    height: 16px;
    border: 1px solid #666666;
    border-radius: 3px;
    margin-right: 8px;
    position: relative;
    transition: all 0.2s ease;
  }
  
  .checkbox-input:checked + .checkbox-mark {
    background: #ffffff;
    border-color: #ffffff;
  }
  
  .checkbox-input:checked + .checkbox-mark::after {
    content: '';
    position: absolute;
    left: 4px;
    top: 1px;
    width: 6px;
    height: 10px;
    border: solid #1a1a1a;
    border-width: 0 2px 2px 0;
    transform: rotate(45deg);
  }
  
  .checkbox-label {
    color: #cccccc;
    font-size: 14px;
  }
  
  .forgot-link {
    background: none;
    border: none;
    color: #888888;
    font-size: 14px;
    cursor: pointer;
    transition: color 0.2s ease;
  }
  
  .forgot-link:hover {
    color: #cccccc;
  }
  
  .login-button {
    width: 100%;
    height: 48px;
    background: #ffffff;
    color: #1a1a1a;
    border: none;
    border-radius: 8px;
    font-size: 15px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.2s ease;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    margin-top: 8px;
  }
  
  .login-button:hover:not(:disabled) {
    background: #f0f0f0;
    transform: translateY(-1px);
  }
  
  .login-button:active {
    transform: translateY(0);
  }
  
  .login-button:disabled {
    opacity: 0.6;
    cursor: not-allowed;
    transform: none;
  }
  
  .loading-spinner {
    width: 16px;
    height: 16px;
    border: 2px solid #cccccc;
    border-top: 2px solid #1a1a1a;
    border-radius: 50%;
    animation: spin 1s linear infinite;
  }
  
  @keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }
  
  .login-footer {
    margin-top: 32px;
    text-align: center;
  }
  
  .register-link {
    font-size: 14px;
    color: #888888;
    margin: 0;
  }
  
  .link-button {
    background: none;
    border: none;
    color: #ffffff;
    font-size: 14px;
    cursor: pointer;
    text-decoration: underline;
    text-underline-offset: 2px;
    transition: color 0.2s ease;
  }
  
  .link-button:hover {
    color: #cccccc;
  }
  

  
  /* 响应式设计 */
  
  @media (max-width: 480px) {
    .login-box {
      flex: 1;
      margin: 20px;
      padding: 24px;
      max-width: none;
    }
    

  }
  
  /* 动画效果 */
  .login-box {
    animation: slideUp 0.5s ease-out;
  }
  
  @keyframes slideUp {
    from {
      transform: translateY(30px);
      opacity: 0;
    }
    to {
      transform: translateY(0);
      opacity: 1;
    }
  }
  

  </style>