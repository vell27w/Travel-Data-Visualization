import axios from 'axios'

/**
 * 管理员API服务
 */

/**
 * 用户管理API
 */
export const userAPI = {
  /**
   * 获取用户列表
   * @param {Object} params - 查询参数 { page, size }
   */
  getUsers(params) {
    return axios.get('/api/admin/users', { params })
      .then(res => res.data)
      .catch(error => {
        console.error('获取用户列表失败:', error)
        throw error
      })
  },

  /**
   * 获取用户详情
   * @param {Number} id - 用户ID
   */
  getUserDetail(id) {
    return axios.get(`/api/admin/users/${id}`)
      .then(res => res.data)
      .catch(error => {
        console.error('获取用户详情失败:', error)
        throw error
      })
  },

  /**
   * 更新用户信息
   * @param {Number} id - 用户ID
   * @param {Object} data - 用户数据 { email, role, avatar }
   */
  updateUser(id, data) {
    return axios.put(`/api/admin/users/${id}`, data)
      .then(res => res.data)
      .catch(error => {
        console.error('更新用户信息失败:', error)
        throw error
      })
  },

  /**
   * 删除用户
   * @param {Number} id - 用户ID
   */
  deleteUser(id) {
    return axios.delete(`/api/admin/users/${id}`)
      .then(res => res.data)
      .catch(error => {
        console.error('删除用户失败:', error)
        throw error
      })
  }
}

/**
 * 景点管理API
 */
export const spotAPI = {
  /**
   * 获取景点列表
   * @param {Object} params - 查询参数 { page, size, keyword }
   */
  getSpots(params) {
    return axios.get('/api/admin/spots', { params })
      .then(res => res.data)
      .catch(error => { throw error })
  },

  /**
   * 更新景点信息
   * @param {Number|String} id - 景点ID
   * @param {Object} data - 景点数据
   */
  updateSpot(id, data) {
    return axios.put(`/api/admin/spots/${id}`, data)
      .then(res => res.data)
      .catch(error => { throw error })
  },

  /**
   * 切换景点上架/下架状态
   * @param {Number|String} id - 景点ID
   * @param {String} status - 'active' | 'inactive'
   */
  toggleSpotStatus(id, status) {
    return axios.patch(`/api/admin/spots/${id}/status`, { status })
      .then(res => res.data)
      .catch(error => { throw error })
  }
}

/**
 * 系统管理API（预留）
 */
export const systemAPI = {
  // 这里可以添加系统管理相关API
  // 例如：获取系统统计、清理缓存、备份数据等
}

// 导出所有API
export default {
  user: userAPI,
  spot: spotAPI,
  system: systemAPI
}