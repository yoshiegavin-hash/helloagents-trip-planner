import axios from 'axios'
import type { TripFormData, TripPlanResponse } from '@/types'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8001'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 600000, // 10分钟超时（LLM+MCP调用较慢）
  headers: {
    'Content-Type': 'application/json'
  }
})

// ─── 用户身份管理 ───────────────────────────

/** 获取或创建持久用户ID（存储在 localStorage，跨会话保留） */
function getOrCreateUserId(): string {
  let userId = localStorage.getItem('userId')
  if (!userId) {
    userId = 'user_' + crypto.randomUUID()
    localStorage.setItem('userId', userId)
  }
  return userId
}

/** 获取或创建会话ID（存储在 sessionStorage，关闭浏览器丢失） */
function getOrCreateSessionId(): string {
  let sessionId = sessionStorage.getItem('sessionId')
  if (!sessionId) {
    sessionId = 'sess_' + crypto.randomUUID()
    sessionStorage.setItem('sessionId', sessionId)
  }
  return sessionId
}

// 请求拦截器：自动附加用户标识
apiClient.interceptors.request.use(
  (config) => {
    config.headers['X-User-Id'] = getOrCreateUserId()
    config.headers['X-Session-Id'] = getOrCreateSessionId()
    console.log('发送请求:', config.method?.toUpperCase(), config.url)
    return config
  },
  (error) => {
    console.error('请求错误:', error)
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    console.log('收到响应:', response.status, response.config.url)
    return response
  },
  (error) => {
    console.error('响应错误:', error.response?.status, error.message)
    return Promise.reject(error)
  }
)

/**
 * 生成旅行计划
 */
export async function generateTripPlan(formData: TripFormData): Promise<TripPlanResponse> {
  try {
    const response = await apiClient.post<TripPlanResponse>('/api/trip/plan', formData)
    return response.data
  } catch (error: any) {
    console.error('生成旅行计划失败:', error)
    throw new Error(error.response?.data?.detail || error.message || '生成旅行计划失败')
  }
}

/**
 * 健康检查
 */
export async function healthCheck(): Promise<any> {
  try {
    const response = await apiClient.get('/health')
    return response.data
  } catch (error: any) {
    console.error('健康检查失败:', error)
    throw new Error(error.message || '健康检查失败')
  }
}

export default apiClient
