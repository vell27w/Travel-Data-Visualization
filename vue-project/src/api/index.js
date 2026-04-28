import axios from 'axios'
import { ElMessage } from 'element-plus'

// 创建axios实例
const api = axios.create({
  baseURL: '/api',
  timeout: 180000  // 联网搜索需要更长时间
})

// 请求拦截器 - 自动添加token
api.interceptors.request.use(
  config => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器 - 统一错误处理
api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    // 处理不同类型的错误
    if (error.response) {
      const status = error.response.status
      const data = error.response.data

      switch (status) {
        case 401:
          // 未登录或token过期
          ElMessage.error('登录已过期，请重新登录')
          localStorage.removeItem('token')
          localStorage.removeItem('user')
          window.location.href = '/login'
          break
        case 403:
          // 无权限
          ElMessage.error('无权限访问')
          break
        case 404:
          ElMessage.error('请求的资源不存在')
          break
        case 500:
          ElMessage.error('服务器错误，请稍后重试')
          break
        default:
          ElMessage.error(data?.message || '网络错误，请稍后重试')
      }
    } else {
      ElMessage.error('网络错误，请检查网络连接')
    }

    return Promise.reject(error)
  }
)

// 导出封装后的axios实例
export default api

// 认证相关API
export const authAPI = {
  login: (data) => api.post('/auth/login', data),
  register: (data) => api.post('/auth/register', data),
  getUserInfo: () => api.get('/user/info'),
  updateUserInfo: (data) => api.put('/user/info', data)
}

// 管理员用户API
export const userAPI = {
  getUsers: (params) => api.get('/admin/users', { params }),
  getUserDetail: (id) => api.get(`/admin/users/${id}`),
  updateUser: (id, data) => api.put(`/admin/users/${id}`, data),
  deleteUser: (id) => api.delete(`/admin/users/${id}`)
}

// 分析数据API
export const analysisAPI = {
  getSentiment: () => api.get('/analysis/sentiment'),
  getSentimentByPoi: (poiId) => api.get(`/analysis/sentiment/poi/${poiId}`),
  getSentimentByCity: (city) => api.get(`/analysis/sentiment/city/${city}`),
  getSpatial: () => api.get('/analysis/spatial'),
  getSpatialByProvince: (province) => api.get(`/analysis/spatial/province/${province}`),
  getTemporal: () => api.get('/analysis/temporal'),
  getTemporalByType: (timeType) => api.get(`/analysis/temporal/type/${timeType}`),
  getStats: () => api.get('/analysis/stats'),
  getStatsByType: (statsType) => api.get(`/analysis/stats/type/${statsType}`),
  getKeywords: () => api.get('/analysis/keywords'),
  getKeywordsByCity: (city) => api.get(`/analysis/keywords/city/${city}`),
  // 单景点深度分析API
  getSpotAnalysisAll: () => api.get('/analysis/spot/all'),
  getSpotAnalysisByPoi: (poiId) => api.get(`/analysis/spot/${poiId}`),
  getSpotAnalysisByCity: (city) => api.get(`/analysis/spot/city/${city}`),
  // 按需触发深度分析API（冷热分离架构）
  analyzeSpotOnDemand: (poiId) => api.get(`/analysis/spot/analyze/${poiId}`),
  // 触发深度分析（POST方法，需要传入评论列表）
  triggerDeepAnalysis: (poiId, data) => api.post(`/analysis/spot/analyze/${poiId}`, data),
  // 获取测试用评论数据
  getSpotComments: (poiId) => api.get(`/analysis/spot/comments/${poiId}`),
  // 获取景点基础数据（无需API调用）
  getSpotBasicStats: (poiId) => api.get(`/analysis/spot/basic/${poiId}`),
  // 清除景点分析缓存
  clearSpotAnalysisCache: (poiId) => api.delete(`/analysis/spot/cache/${poiId}`)
}

// 收藏API
export const favoriteAPI = {
  getFavorites: () => api.get('/user/favorites'),
  addFavorite: (poiId) => api.post(`/user/favorites/${poiId}`),
  removeFavorite: (poiId) => api.delete(`/user/favorites/${poiId}`),
  checkFavorite: (poiId) => api.get(`/user/favorites/check/${poiId}`)
}

// 历史记录API
export const historyAPI = {
  addHistory: (poiId, actionType = 'view') => api.post(`/user/history/${poiId}?actionType=${actionType}`),
  getHistory: (limit = 50) => api.get(`/user/history?limit=${limit}`),
  clearHistory: () => api.delete('/user/history')
}

// 推荐API
export const recommendAPI = {
  getHotSpots: (city, limit) => api.get('/recommend/hot', { params: { city, limit } }),
  getPersonalized: (userId, limit) => api.get('/recommend/personalized', { params: { userId, limit } }),
  refresh: () => api.post('/recommend/refresh'),
  getStatus: () => api.get('/recommend/status')
}

// 行程规划API
export const tripAPI = {
  planTrip: (preference) => api.post('/trip/plan', { preference })
}

// 天气API
export const weatherAPI = {
  getForecast: (city) => api.get('/weather/forecast', { params: { city } })
}
