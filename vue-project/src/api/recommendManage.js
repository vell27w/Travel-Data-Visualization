import api from './index'

export const recommendManageAPI = {
  // 获取权重配置
  getConfig: () => api.get('/admin/recommend/config'),

  // 更新权重配置
  updateConfig: (data) => api.put('/admin/recommend/config', data),

  // 获取景点列表
  getSpots: (params) => api.get('/admin/recommend/spots', { params }),

  // 更新景点状态
  updateSpotStatus: (poiId, status) => api.put(`/admin/recommend/spots/${poiId}/status`, { status }),

  // 获取模型状态
  getModelStatus: () => api.get('/admin/recommend/model/status'),

  // 触发模型训练
  triggerTrain: () => api.post('/admin/recommend/model/train')
}