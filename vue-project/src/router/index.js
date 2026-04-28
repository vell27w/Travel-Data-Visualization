import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Spots from '../views/Spots.vue'
import SpotDetail from '../views/SpotDetail.vue'
import Analysis from '../views/Analysis.vue'
import Login from '../views/Login.vue'
import Profile from '../views/Profile.vue'
import UserManagement from '../views/UserManagement.vue'
import SpotManagement from '../views/SpotManagement.vue'
import RecommendManage from '../views/admin/RecommendManage.vue'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: Home
  },
  {
    path: '/spots',
    name: 'Spots',
    component: Spots
  },
  {
    path: '/spots/:id',
    name: 'SpotDetail',
    component: SpotDetail
  },
  {
    path: '/analysis',
    name: 'Analysis',
    component: Analysis
  },
  {
    path: '/recommend',
    name: 'Recommend',
    component: () => import('../views/Recommend.vue')
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/profile',
    name: 'Profile',
    component: Profile,
    meta: { requiresAuth: true }
  },
  {
    path: '/admin/users',
    name: 'UserManagement',
    component: UserManagement,
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/admin/spots',
    name: 'SpotManagement',
    component: SpotManagement,
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/admin/recommend-manage',
    name: 'RecommendManage',
    component: RecommendManage,
    meta: { requiresAuth: true, requiresAdmin: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')

  // 检查是否需要认证
  if (to.meta.requiresAuth && !token) {
    next('/login')
    return
  }

  // 检查是否需要管理员权限
  if (to.meta.requiresAdmin) {
    try {
      const userStr = localStorage.getItem('user')
      if (!userStr) {
        // 没有用户信息，跳转到登录页
        next('/login')
        return
      }

      const user = JSON.parse(userStr)
      if (user.role !== 'admin') {
        // 不是管理员，跳转到首页并显示错误提示
        // 这里可以使用ElMessage提示，但守卫中不能直接使用组件
        // 可以跳转到首页，然后在首页组件中显示提示
        next('/')
        return
      }
    } catch (error) {
      console.error('解析用户信息失败:', error)
      next('/login')
      return
    }
  }

  // 已登录用户访问登录页，跳转到首页
  if (to.path === '/login' && token) {
    next('/')
    return
  }

  next()
})

export default router