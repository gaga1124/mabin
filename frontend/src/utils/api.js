import axios from 'axios'
import { useUserStore } from '@/stores/user'
import router from '@/router'
import { ElNotification } from 'element-plus'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 10000,
  withCredentials: true
})

// 标志位，防止多个 401 请求同时触发刷新
let isRefreshing = false
let refreshSubscribers = []

const subscribeTokenRefresh = (cb) => {
  refreshSubscribers.push(cb)
}

const onRefreshed = () => {
  refreshSubscribers.map(cb => cb())
  refreshSubscribers = []
}

// 响应拦截器
api.interceptors.response.use(
  response => response,
  async error => {
    const userStore = useUserStore()
    const originalRequest = error.config
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise((resolve) => {
          subscribeTokenRefresh(() => {
            resolve(api(originalRequest))
          })
        })
      }

      originalRequest._retry = true
      isRefreshing = true

      try {
        await axios.post(`${api.defaults.baseURL}/auth/refresh/`, {}, { withCredentials: true })
        isRefreshing = false
        onRefreshed()
        return api(originalRequest)
      } catch (refreshError) {
        isRefreshing = false
        userStore.logout()
        
        ElNotification({
          title: '会话已过期',
          message: '登录已超时，请重新登录',
          type: 'warning',
          duration: 3000
        })
        
        router.push('/login')
        return Promise.reject(refreshError)
      }
    }
    
    return Promise.reject(error)
  }
)

export default api
