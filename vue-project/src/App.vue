<template>
  <div class="app-container">
    <header class="main-header">
      <div class="header-left">
        <div class="logo">
          <div class="logo-icon-wrapper">
            <span class="logo-icon">🗺️</span>
          </div>
          <span class="logo-text">旅游数据可视化系统</span>
        </div>
        
        <el-menu
          :default-active="$route.path"
          mode="horizontal"
          router
          :ellipsis="false"
          class="modern-nav-menu"
        >
          <el-menu-item index="/">首页看板</el-menu-item>
          <el-menu-item index="/spots">景点数据库</el-menu-item>
          <el-menu-item index="/analysis">深度分析</el-menu-item>
          <el-menu-item index="/recommend">智能推荐</el-menu-item>
          <el-sub-menu index="admin" v-if="isAdmin">
            <template #title>管理面板</template>
            <el-menu-item index="/admin/users">用户管理</el-menu-item>
            <el-menu-item index="/admin/spots">景点管理</el-menu-item>
            <el-menu-item index="/admin/recommend-manage">推荐管理</el-menu-item>
          </el-sub-menu>
        </el-menu>
      </div>

      <div class="header-right">
        <el-dropdown v-if="isLoggedIn" trigger="click" class="user-dropdown">
          <div class="user-info">
            <div class="avatar-ring">
              <el-avatar :size="34" class="avatar">
                {{ user?.username ? user.username.charAt(0).toUpperCase() : 'U' }}
              </el-avatar>
            </div>
            <span class="username">{{ user?.username || '用户' }}</span>
            <el-icon class="dropdown-icon"><ArrowDown /></el-icon>
          </div>
          <template #dropdown>
            <el-dropdown-menu class="modern-dropdown">
              <el-dropdown-item @click="$router.push('/profile')">个人中心</el-dropdown-item>
              <el-dropdown-item divided @click="logout" class="logout-item">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        
        <router-link v-else to="/login" class="login-btn">
          <span>登录 / 注册</span>
          <div class="btn-glow"></div>
        </router-link>
      </div>
    </header>

    <main class="content-wrapper">
      <router-view />
    </main>
  </div>
</template>

<script>
export default {
  name: 'App',
  data() {
    return {
      isLoggedIn: !!localStorage.getItem('token'),
      user: JSON.parse(localStorage.getItem('user') || '{}')
    }
  },
  methods: {
    logout() {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      this.isLoggedIn = false;
      this.$router.push('/login');
    }
  },
  computed: {
    isAdmin() {
      return this.user?.role === 'admin';
    }
  },
  watch: {
    '$route'() {
      this.isLoggedIn = !!localStorage.getItem('token');
      this.user = JSON.parse(localStorage.getItem('user') || '{}');
    }
  }
}
</script>

<style>
/* ================= 全局样式重置 ================= */
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  background-color: #f4f7fb; /* 更清爽的现代底色 */
  -webkit-font-smoothing: antialiased;
}

.content-wrapper {
  width: 100%;
  padding: 0;
  margin: 0;
  min-height: calc(100vh - 70px);
}

/* ================= 导航栏核心布局 ================= */
.main-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  /* 午夜毛玻璃效果 */
  background: rgba(15, 23, 42, 0.85);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  padding: 0 40px;
  height: 70px;
  position: sticky;
  top: 0;
  z-index: 1000;
  box-shadow: 0 4px 30px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 50px;
}

/* ================= Logo 区域 ================= */
.logo {
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  transition: transform 0.3s ease;
}

.logo:hover {
  transform: translateY(-1px);
}

.logo-icon-wrapper {
  background: rgba(255, 255, 255, 0.1);
  padding: 6px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.1);
}

.logo-icon {
  font-size: 20px;
}

.logo-text {
  font-size: 19px;
  font-weight: 800;
  letter-spacing: 1px;
  /* 科技感渐变文字 */
  background: linear-gradient(135deg, #38bdf8 0%, #a855f7 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

/* ================= Element Menu 深度重写 ================= */
.modern-nav-menu.el-menu {
  background: transparent !important;
  border-bottom: none !important;
  height: 70px;
}

.modern-nav-menu .el-menu-item,
.modern-nav-menu .el-sub-menu__title {
  height: 70px !important;
  line-height: 70px !important;
  color: #94a3b8 !important; /* 默认未选中颜色 */
  font-size: 15px;
  font-weight: 500;
  background: transparent !important;
  border-bottom: 2px solid transparent !important;
  transition: all 0.3s ease !important;
  padding: 0 20px !important;
}

/* Hover 状态 */
.modern-nav-menu .el-menu-item:hover,
.modern-nav-menu .el-sub-menu__title:hover {
  color: #fff !important;
  background: rgba(255, 255, 255, 0.03) !important;
}

/* Active 选中状态 (发光底边 + 倒影) */
.modern-nav-menu .el-menu-item.is-active {
  color: #38bdf8 !important;
  font-weight: 600;
  border-bottom: 2px solid #38bdf8 !important;
  background: linear-gradient(to top, rgba(56, 189, 248, 0.1) 0%, transparent 100%) !important;
}

/* 修复下拉菜单的箭头颜色 */
.modern-nav-menu .el-sub-menu__title i {
  color: inherit !important;
}

/* ================= 右侧用户区域 ================= */
.header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #e2e8f0;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 30px;
  transition: all 0.3s ease;
}

.user-info:hover {
  background: rgba(255, 255, 255, 0.05);
  color: #fff;
}

.avatar-ring {
  padding: 2px;
  border-radius: 50%;
  background: linear-gradient(135deg, #38bdf8, #a855f7);
  display: flex;
}

.avatar {
  border: 2px solid #0f172a;
  background-color: #1e293b;
  color: #fff;
  font-weight: bold;
}

.username {
  font-size: 14px;
  font-weight: 500;
}

/* 登录按钮的高级样式 */
.login-btn {
  position: relative;
  color: #fff;
  text-decoration: none;
  font-size: 14px;
  font-weight: 600;
  background: rgba(255, 255, 255, 0.1);
  padding: 8px 20px;
  border-radius: 20px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  overflow: hidden;
  transition: all 0.3s ease;
}

.login-btn:hover {
  background: rgba(255, 255, 255, 0.15);
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
}

/* ================= 下拉菜单全局补丁 ================= */
.logout-item {
  color: #ef4444 !important;
}
.logout-item:hover {
  background-color: #fef2f2 !important;
  color: #dc2626 !important;
}
</style>