import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/utils/api'

export const useUserStore = defineStore('user', () => {
  const user = ref(null)
  // 通过检查 user 是否存在来判断是否已登录
  // 或者通过尝试获取用户信息来判断
  const isAuthenticated = ref(!!localStorage.getItem('isLoggedIn'))

  const login = async (username, password) => {
    try {
      const response = await api.post('/users/login/', { username, password })
      user.value = response.data.user
      isAuthenticated.value = true
      // 使用简单的标记代替敏感的 Token
      localStorage.setItem('isLoggedIn', 'true')
      return { success: true }
    } catch (error) {
      return { success: false, error: error.response?.data?.detail || '登录失败' }
    }
  }

  const logout = async () => {
    try {
      await api.post('/users/logout/')
    } catch (e) {
      console.error('Logout failed', e)
    } finally {
      user.value = null
      isAuthenticated.value = false
      localStorage.removeItem('isLoggedIn')
    }
  }

  const fetchUserInfo = async () => {
    try {
      const response = await api.get('/users/me/')
      user.value = response.data
      isAuthenticated.value = true
      localStorage.setItem('isLoggedIn', 'true')
      return { success: true }
    } catch (error) {
      isAuthenticated.value = false
      localStorage.removeItem('isLoggedIn')
      return { success: false, error: error.response?.data?.detail || '获取用户信息失败' }
    }
  }

  return {
    user,
    isAuthenticated,
    login,
    logout,
    fetchUserInfo
  }
})
