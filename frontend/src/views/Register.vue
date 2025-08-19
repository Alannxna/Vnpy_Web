<template>
  <div class="register-container">
    <div class="register-background">
      <div class="background-pattern"></div>
    </div>
    
    <div class="register-box">
              <div class="register-header">
          <img src="/favicon.svg" alt="VnPy" class="register-logo" />
        </div>
      
      <form class="register-form" @submit.prevent="handleRegister" ref="registerFormRef">
        <div class="form-group">
          <input
            v-model="registerForm.username"
            type="text"
            placeholder="用户名（2-20个字符）"
            class="form-input"
            required
          />
        </div>
        
        <div class="form-group">
          <input
            v-model="registerForm.email"
            type="email"
            placeholder="邮箱地址"
            class="form-input"
            required
          />
        </div>
        
        <div class="form-group">
          <input
            v-model="registerForm.password"
            type="password"
            placeholder="密码（至少6位）"
            class="form-input"
            required
          />
        </div>
        
        <div class="form-group">
          <input
            v-model="registerForm.confirmPassword"
            type="password"
            placeholder="确认密码"
            class="form-input"
            required
          />
        </div>
        
        <div class="form-group">
          <input
            v-model="registerForm.phone"
            type="tel"
            placeholder="手机号（可选）"
            class="form-input"
          />
        </div>
        
        <div class="agreement-section">
          <label class="checkbox-container">
            <input v-model="registerForm.agreement" type="checkbox" class="checkbox-input" name="agreement">
            <span class="checkbox-mark"></span>
            <span class="checkbox-label">
              我已阅读并同意 
              <button type="button" class="link-button" @click="showAgreement">《用户协议》</button>
              和
              <button type="button" class="link-button" @click="showPrivacyPolicy">《隐私政策》</button>
            </span>
          </label>
        </div>
        
        <button 
          type="submit"
          :disabled="loading"
          class="register-button"
        >
          <span v-if="loading" class="loading-spinner"></span>
          {{ loading ? '注册中...' : '立即注册' }}
        </button>
      </form>
      
              <div class="register-footer">
          <p class="login-link">
            已有账户？
            <button 
              type="button"
              class="link-button" 
              @click="$router.push('/login')"
            >
              立即登录
            </button>
          </p>
        </div>
    </div>
    

  </div>
  
  <!-- 用户协议对话框 -->
  <el-dialog
    v-model="agreementVisible"
    title="用户协议"
    width="60%"
    :before-close="handleCloseAgreement"
  >
    <div class="agreement-content">
      <h3>VnPy Web 量化交易系统用户协议</h3>
      <p><strong>最后更新：2024年</strong></p>
      
      <h4>1. 服务条款接受</h4>
      <p>欢迎使用VnPy Web量化交易系统。通过注册和使用本服务，您同意遵守本协议的所有条款。</p>
      
      <h4>2. 服务说明</h4>
      <p>VnPy Web是一个专业的量化交易平台，为用户提供策略开发、回测、实盘交易等服务。</p>
      
      <h4>3. 用户责任</h4>
      <ul>
        <li>提供真实、准确的注册信息</li>
        <li>妥善保管账户信息和密码</li>
        <li>遵守相关法律法规和交易规则</li>
        <li>承担交易风险和责任</li>
      </ul>
      
      <h4>4. 风险提示</h4>
      <p>量化交易存在市场风险，过往业绩不代表未来表现。请理性投资，做好风险管理。</p>
      
      <h4>5. 免责声明</h4>
      <p>本平台仅提供技术服务，不承担因市场波动、技术故障等造成的损失。</p>
    </div>
    
    <template #footer>
      <el-button @click="agreementVisible = false">关闭</el-button>
    </template>
  </el-dialog>
  
  <!-- 隐私政策对话框 -->
  <el-dialog
    v-model="privacyVisible"
    title="隐私政策"
    width="60%"
    :before-close="handleClosePrivacy"
  >
    <div class="privacy-content">
      <h3>VnPy Web 隐私政策</h3>
      <p><strong>最后更新：2024年</strong></p>
      
      <h4>1. 信息收集</h4>
      <p>我们收集您主动提供的注册信息、使用记录和交易数据。</p>
      
      <h4>2. 信息使用</h4>
      <ul>
        <li>提供和改善服务质量</li>
        <li>进行身份验证和安全保护</li>
        <li>发送重要通知和更新</li>
        <li>进行数据分析和风险控制</li>
      </ul>
      
      <h4>3. 信息保护</h4>
      <p>我们采用行业标准的安全措施保护您的个人信息，包括数据加密、访问控制等。</p>
      
      <h4>4. 信息共享</h4>
      <p>除法律要求外，我们不会向第三方分享您的个人信息。</p>
      
      <h4>5. 用户权利</h4>
      <p>您有权查看、修改、删除个人信息，以及撤回授权。</p>
    </div>
    
    <template #footer>
      <el-button @click="privacyVisible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { User, Lock, Message, Phone } from '@element-plus/icons-vue'
import { useUserStore } from '../store/user'

const router = useRouter()
const userStore = useUserStore()

// 响应式数据
const registerFormRef = ref()
const loading = ref(false)
const agreementVisible = ref(false)
const privacyVisible = ref(false)

const registerForm = reactive({
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
  phone: '',
  agreement: false
})

// 表单验证规则
const validateConfirmPassword = (rule, value, callback) => {
  if (value !== registerForm.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const validatePhone = (rule, value, callback) => {
  if (value && !/^1[3-9]\d{9}$/.test(value)) {
    callback(new Error('请输入正确的手机号格式'))
  } else {
    callback()
  }
}

const registerRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 2, max: 20, message: '用户名长度在2-20个字符', trigger: 'blur' },
    { pattern: /^[a-zA-Z0-9_\u4e00-\u9fa5]+$/, message: '用户名只能包含字母、数字、下划线和中文', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱地址', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度在6-20个字符', trigger: 'blur' },
    { pattern: /^(?=.*[a-zA-Z])(?=.*\d).*$/, message: '密码必须包含字母和数字', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ],
  phone: [
    { validator: validatePhone, trigger: 'blur' }
  ],
  agreement: [
    { 
      validator: (rule, value, callback) => {
        if (!value) {
          callback(new Error('请阅读并同意用户协议'))
        } else {
          callback()
        }
      }, 
      trigger: 'change' 
    }
  ]
}

// 方法
const handleRegister = async () => {
  try {
    // 基本表单验证
    if (!registerForm.username || registerForm.username.length < 2) {
      ElMessage.error('请输入有效的用户名（2-20个字符）')
      return
    }
    if (!registerForm.email || !/\S+@\S+\.\S+/.test(registerForm.email)) {
      ElMessage.error('请输入有效的邮箱地址')
      return
    }
    if (!registerForm.password || registerForm.password.length < 6) {
      ElMessage.error('密码长度至少6位')
      return
    }
    if (registerForm.password !== registerForm.confirmPassword) {
      ElMessage.error('两次输入的密码不一致')
      return
    }
    if (!registerForm.agreement) {
      ElMessage.error('请阅读并同意用户协议')
      return
    }
    
    loading.value = true
    
    // 执行注册
    await userStore.register({
      username: registerForm.username,
      email: registerForm.email,
      password: registerForm.password,
      phone: registerForm.phone
    })
    
    ElMessage.success('注册成功！')
    
    // 显示成功提示并跳转到登录页
    try {
      await ElMessageBox.alert(
        '恭喜您成功注册VnPy账户！请使用您的用户名和密码登录。',
        '注册成功',
        {
          confirmButtonText: '去登录',
          type: 'success'
        }
      )
    } catch (dialogError) {
      // 用户关闭对话框，忽略错误
      console.log('用户关闭了成功对话框')
    }
    
    // 无论如何都跳转到登录页
    router.push('/login')
    
  } catch (error) {
    console.error('注册失败:', error)
    
    // 如果是用户已存在的错误，提供更好的用户体验
    if (error.message.includes('已被注册')) {
      ElMessageBox.confirm(
        error.message + '\n\n是否前往登录页面？',
        '用户已存在',
        {
          confirmButtonText: '去登录',
          cancelButtonText: '重新填写',
          type: 'warning',
        }
      ).then(() => {
        router.push('/login')
      }).catch(() => {
        // 用户选择重新填写，清空相关字段
        if (error.message.includes('用户名')) {
          registerForm.username = ''
        }
        if (error.message.includes('邮箱')) {
          registerForm.email = ''
        }
      })
    } else {
      ElMessage.error(error.message || '注册失败')
    }
  } finally {
    loading.value = false
  }
}

const showAgreement = () => {
  agreementVisible.value = true
}

const showPrivacyPolicy = () => {
  privacyVisible.value = true
}

const handleCloseAgreement = (done) => {
  done()
}

const handleClosePrivacy = (done) => {
  done()
}
</script>

<style scoped>
.register-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #2A0000 0%, #400000 50%, #300000 100%);
  position: relative;
  overflow: hidden;
}

.register-background {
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

.register-box {
  width: 420px;
  padding: 40px;
  background: #1a1a1a;
  border-radius: 12px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.5);
  position: relative;
  z-index: 1;
  max-height: 90vh;
  overflow-y: auto;
}

.register-header {
  text-align: center;
  margin-bottom: 32px;
}

.register-logo {
  width: 64px;
  height: 64px;
  margin-bottom: 16px;
}

.register-title {
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 600;
  color: #ffffff;
}

.register-subtitle {
  margin: 0;
  font-size: 14px;
  color: #909399;
}

.register-form {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.form-group {
  position: relative;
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

.agreement-section {
  margin: 8px 0;
}

.checkbox-container {
  display: flex;
  align-items: flex-start;
  cursor: pointer;
  user-select: none;
  gap: 8px;
}

.checkbox-input {
  display: none;
}

.checkbox-mark {
  width: 16px;
  height: 16px;
  border: 1px solid #666666;
  border-radius: 3px;
  position: relative;
  transition: all 0.2s ease;
  flex-shrink: 0;
  margin-top: 2px;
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
  font-size: 13px;
  line-height: 1.4;
}

.register-button {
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

.register-button:hover:not(:disabled) {
  background: #f0f0f0;
  transform: translateY(-1px);
}

.register-button:active {
  transform: translateY(0);
}

.register-button:disabled {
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

.register-footer {
  margin-top: 32px;
  text-align: center;
}

.login-link {
  font-size: 14px;
  color: #888888;
  margin: 0;
}

.link-button {
  background: none;
  border: none;
  color: #ffffff;
  font-size: inherit;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 2px;
  transition: color 0.2s ease;
  padding: 0;
}

.link-button:hover {
  color: #cccccc;
}





/* 对话框内容样式 */
.agreement-content,
.privacy-content {
  line-height: 1.6;
  color: #606266;
}

.agreement-content h3,
.privacy-content h3 {
  color: #303133;
  margin-bottom: 16px;
}

.agreement-content h4,
.privacy-content h4 {
  color: #409eff;
  margin: 20px 0 10px 0;
}

.agreement-content ul,
.privacy-content ul {
  padding-left: 20px;
}

.agreement-content li,
.privacy-content li {
  margin-bottom: 8px;
}

/* 响应式设计 */

@media (max-width: 480px) {
  .register-box {
    flex: 1;
    margin: 20px;
    padding: 24px;
    max-width: none;
  }
}

/* 动画效果 */
.register-box {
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
