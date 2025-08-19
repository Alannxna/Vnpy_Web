/**
 * VnPy Web Frontend - 用户状态管理
 * 使用Pinia管理用户登录状态、用户信息等
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'

export const useUserStore = defineStore('user', () => {
  // 状态定义
  const userInfo = ref({
    id: null,
    username: '',
    email: '',
    avatar: '',
    role: '',
    permissions: [],
    lastLoginTime: null
  })
  
  const token = ref('')
  const isLoading = ref(false)

  // 计算属性
  const isLoggedIn = computed(() => !!token.value && !!userInfo.value.id)
  const isAdmin = computed(() => userInfo.value.role === 'admin')
  const hasPermission = computed(() => (permission) => {
    return userInfo.value.permissions.includes(permission)
  })

  // Actions
  const login = async (credentials) => {
    try {
      isLoading.value = true
      
      // 调用登录API
      const apiUrl = import.meta.env.VITE_USER_API_URL || 'http://localhost:8001'
      console.log('尝试登录到:', apiUrl)
      
      const response = await fetch(`${apiUrl}/api/v1/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(credentials)
      })

      console.log('登录响应状态:', response.status)
      
      if (!response.ok) {
        if (response.status === 404) {
          throw new Error('用户服务未启动，请检查后端服务')
        } else if (response.status === 401) {
          throw new Error('用户名或密码错误')
        } else {
          throw new Error(`登录失败 (${response.status})`)
        }
      }

      const data = await response.json()
      console.log('登录响应数据:', data)
      
      if (data.success) {
        token.value = data.data.token || `demo_token_${Date.now()}`
        userInfo.value = data.data.user || {
          id: data.data.user_id,
          username: data.data.username,
          email: data.data.email || `${data.data.username}@vnpy.com`,
          role: data.data.permission || 'trader',
          permissions: ['trading:read', 'data:read'],
          lastLoginTime: new Date().toISOString()
        }
        
        // 保存到localStorage
        localStorage.setItem('vnpy_token', token.value)
        localStorage.setItem('vnpy_user', JSON.stringify(userInfo.value))
        
        ElMessage.success('登录成功')
        return data
      } else {
        throw new Error(data.message || '登录失败')
      }
    } catch (error) {
      console.error('登录错误:', error)
      
      // 如果是网络错误，提供更友好的错误信息
      if (error.name === 'TypeError' && error.message.includes('fetch')) {
        ElMessage.error('无法连接到用户服务，请检查网络连接或后端服务状态')
      } else {
        ElMessage.error(error.message || '登录失败')
      }
      throw error
    } finally {
      isLoading.value = false
    }
  }

  const logout = async () => {
    try {
      isLoading.value = true
      
      // 调用退出API
      if (token.value) {
        const apiUrl = import.meta.env.VITE_USER_API_URL || 'http://localhost:8001'
        await fetch(`${apiUrl}/api/v1/auth/logout`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token.value}`,
            'Content-Type': 'application/json'
          }
        })
      }
    } catch (error) {
      console.error('退出登录错误:', error)
    } finally {
      // 清除本地状态
      clearUserData()
      isLoading.value = false
    }
  }

  const clearUserData = () => {
    token.value = ''
    userInfo.value = {
      id: null,
      username: '',
      email: '',
      avatar: '',
      role: '',
      permissions: [],
      lastLoginTime: null
    }
    
    // 清除localStorage
    localStorage.removeItem('vnpy_token')
    localStorage.removeItem('vnpy_user')
  }

  const initUserInfo = () => {
    // 从localStorage恢复用户信息
    const savedToken = localStorage.getItem('vnpy_token')
    const savedUser = localStorage.getItem('vnpy_user')
    
    if (savedToken && savedUser) {
      try {
        token.value = savedToken
        userInfo.value = JSON.parse(savedUser)
        console.log('用户信息已恢复:', userInfo.value.username)
      } catch (error) {
        console.error('恢复用户信息失败:', error)
        clearUserData()
      }
    } else {
      // 开发环境下不自动设置用户信息，需要真实登录
      console.log('用户未登录，需要进行身份认证')
    }
  }

  const verifyToken = async (tokenToVerify) => {
    try {
      const apiUrl = import.meta.env.VITE_USER_API_URL || 'http://localhost:8001'
      const response = await fetch(`${apiUrl}/api/v1/auth/me`, {
        headers: {
          'Authorization': `Bearer ${tokenToVerify}`
        }
      })

      if (response.ok) {
        const data = await response.json()
        if (data.success) {
          userInfo.value = data.data
          token.value = tokenToVerify
          return data
        }
      }
      
      throw new Error('Token验证失败')
    } catch (error) {
      console.error('Token验证错误:', error)
      clearUserData()
      throw error
    }
  }

  const register = async (userData) => {
    try {
      isLoading.value = true
      
      console.log('开始注册流程，用户数据:', userData)
      
      // 基本数据验证
      if (!userData.username || userData.username.length < 2) {
        throw new Error('用户名长度至少2个字符')
      }
      if (!userData.email || !/\S+@\S+\.\S+/.test(userData.email)) {
        throw new Error('请输入有效的邮箱地址')
      }
      if (!userData.password || userData.password.length < 6) {
        throw new Error('密码长度至少6个字符')
      }
      
      // 调用后端注册API
      const response = await fetch('http://localhost:8001/api/v1/auth/register', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          username: userData.username,
          email: userData.email,
          password: userData.password,
          phone: userData.phone || null
        })
      })
      
      const result = await response.json()
      
      if (!response.ok) {
        // 处理后端返回的错误
        if (result.detail) {
          if (result.detail.includes('已存在')) {
            throw new Error(`用户名或邮箱已被注册，请使用其他信息或前往登录页面`)
          }
          throw new Error(result.detail)
        }
        throw new Error('注册失败，请稍后重试')
      }
      
      console.log('用户注册成功:', result)
      ElMessage.success(`注册成功！用户 ${userData.username} 已创建`)
      
      return {
        success: true,
        message: result.message || '注册成功',
        data: result.data
      }
      
    } catch (error) {
      console.error('注册错误:', error)
      ElMessage.error(error.message || '注册失败')
      throw error
    } finally {
      isLoading.value = false
    }
  }

  const updateProfile = async (profileData) => {
    try {
      isLoading.value = true
      
      const apiUrl = import.meta.env.VITE_USER_API_URL || 'http://localhost:8001'
      const response = await fetch(`${apiUrl}/api/v1/user/profile`, {
        method: 'PUT',
        headers: {
          'Authorization': `Bearer ${token.value}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(profileData)
      })

      if (response.ok) {
        const data = await response.json()
        if (data.success) {
          userInfo.value = { ...userInfo.value, ...data.data }
          localStorage.setItem('vnpy_user', JSON.stringify(userInfo.value))
          ElMessage.success('个人资料更新成功')
        }
      }
    } catch (error) {
      console.error('更新资料错误:', error)
      ElMessage.error('更新资料失败')
    } finally {
      isLoading.value = false
    }
  }

  return {
    // 状态
    userInfo,
    token,
    isLoading,
    
    // 计算属性
    isLoggedIn,
    isAdmin,
    hasPermission,
    
    // 方法
    login,
    register,
    logout,
    clearUserData,
    initUserInfo,
    verifyToken,
    updateProfile
  }
})
