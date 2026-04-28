import { reactive, readonly } from 'vue'

// 创建响应式状态
const state = reactive({
  token: localStorage.getItem('token') || null,
  user: JSON.parse(localStorage.getItem('user') || '{}'),
  isAuthenticated: !!localStorage.getItem('token')
})

// 创建只读状态副本防止外部修改
const readonlyState = readonly(state)

// 创建getters的副本（不是解构）
const getters = {
  isAdmin() {
    return state.user?.role === 'admin'
  },
  getUser() {
    return state.user
  },
  getToken() {
    return state.token
  },
  isLoggedIn() {
    return state.isAuthenticated
  }
}

// 创建actions的副本（不是解构）
const actions = {
  login(token, userData) {
    localStorage.setItem('token', token)
    localStorage.setItem('user', JSON.stringify(userData))
    state.token = token
    state.user = userData
    state.isAuthenticated = true
  },
  logout() {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    state.token = null
    state.user = {}
    state.isAuthenticated = false
  },
  updateUser(userData) {
    const currentUser = { ...state.user, ...userData }
    localStorage.setItem('user', JSON.stringify(currentUser))
    state.user = currentUser
  },
  checkAuth() {
    const token = localStorage.getItem('token')
    const user = JSON.parse(localStorage.getItem('user') || '{}')
    state.token = token
    state.user = user
    state.isAuthenticated = !!token
    return state.isAuthenticated
  },
  getAuthHeader() {
    return state.token ? { Authorization: `Bearer ${state.token}` } : {}
  }
}

// 导出store
export const useAuthStore = () => {
  return {
    state: readonlyState,
    isAdmin: getters.isAdmin,
    getUser: getters.getUser,
    getToken: getters.getToken,
    isLoggedIn: getters.isLoggedIn,
    login: actions.login,
    logout: actions.logout,
    updateUser: actions.updateUser,
    checkAuth: actions.checkAuth,
    getAuthHeader: actions.getAuthHeader
  }
}

// 默认导出
export default useAuthStore