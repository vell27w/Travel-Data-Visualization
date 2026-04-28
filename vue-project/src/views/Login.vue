<template>
  <div class="auth-page">
    <div class="auth-background"></div>
    
    <div class="auth-card">
      <div class="auth-header">
        <div class="logo-circle">
          <i class="el-icon-data-line"></i>
        </div>
        <h1>旅游数据可视化系统</h1>
        <p class="subtitle">洞察数据之美，探索大好河山</p>
      </div>

      <div class="auth-tabs-wrapper">
        <div class="auth-tabs">
          <div class="auth-tab" :class="{ active: isLogin }" @click="isLogin = true">登录</div>
          <div class="auth-tab" :class="{ active: !isLogin }" @click="isLogin = false">注册</div>
          <div class="tab-slider" :style="{ transform: isLogin ? 'translateX(0)' : 'translateX(100%)' }"></div>
        </div>
      </div>

      <form @submit.prevent="submitForm" class="auth-form">
        <div class="form-item">
          <i class="el-icon-user input-icon"></i>
          <input v-model="form.username" type="text" placeholder="请输入用户名" required />
        </div>
        <div class="form-item">
          <i class="el-icon-lock input-icon"></i>
          <input v-model="form.password" type="password" placeholder="请输入密码" required />
        </div>
        <div class="form-item" v-if="!isLogin">
          <i class="el-icon-circle-check input-icon"></i>
          <input v-model="form.confirmPassword" type="password" placeholder="请再次确认密码" required />
        </div>

        <div class="error-message" v-if="error">
          <i class="el-icon-warning-outline"></i> {{ error }}
        </div>

        <button type="submit" class="submit-btn" :disabled="loading">
          <span v-if="loading"><i class="el-icon-loading"></i> 处理中...</span>
          <span v-else>{{ isLogin ? '立即登录' : '注册账号' }}</span>
        </button>
      </form>

      <div class="auth-footer">
        <span>演示账号: admin / admin123</span>
      </div>
    </div>
  </div>
</template>

<script>
// ========= 这里的逻辑完全保持你原来的代码，一字未改 =========
import axios from 'axios'

export default {
  name: 'Login',
  data() {
    return {
      isLogin: true,
      form: {
        username: '',
        password: '',
        confirmPassword: ''
      },
      error: '',
      loading: false
    }
  },
  methods: {
    async submitForm() {
      this.error = ''

      if (!this.isLogin && this.form.password !== this.form.confirmPassword) {
        this.error = '两次密码输入不一致'
        return
      }

      this.loading = true

      try {
        if (this.isLogin) {
          const res = await axios.post('/api/auth/login', {
            username: this.form.username,
            password: this.form.password
          })

          const data = res.data
          if (data.code === 200) {
            localStorage.setItem('token', data.data.token)
            localStorage.setItem('user', JSON.stringify({
              userId: data.data.userId,
              username: data.data.username,
              role: data.data.role,
              avatar: data.data.avatar
            }))
            this.$router.push('/')
          } else {
            this.error = data.message
          }
        } else {
          const res = await axios.post('/api/auth/register', {
            username: this.form.username,
            password: this.form.password
          })

          const data = res.data
          if (data.code === 200) {
            this.isLogin = true
            this.error = '注册成功，请登录'
          } else {
            this.error = data.message
          }
        }
      } catch (e) {
        this.error = '网络错误，请稍后重试'
      } finally {
        this.loading = false
      }
    }
  }
}
</script>

<style scoped>
/* 全局背景 */
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}

.auth-background {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  /* 使用高质量风景图作为背景 */
  background-image: url('@/assets/login-bg.jpg');
  background-size: cover;
  background-position: center;
  /* 加上暗色遮罩让表单更突出 */
  filter: brightness(0.7) contrast(1.1);
  transform: scale(1.05); /* 稍微放大防止边缘透底 */
  z-index: 1;
}

/* 毛玻璃登录卡片 */
.auth-card {
  position: relative;
  z-index: 2;
  /* 降低白色浓度到 0.25，让背后的风景透出来 */
  background: rgba(255, 255, 255, 0.18);
  /* 加大模糊半径，让透过来的背景柔和 */
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  /* 加上高光边框，模拟玻璃边缘（非常关键） */
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-right: 1px solid rgba(255, 255, 255, 0.2);
  border-bottom: 1px solid rgba(255, 255, 255, 0.2);
  
  border-radius: 24px;
  padding: 40px 48px;
  width: 420px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
  transition: all 0.3s ease; 
}

/* 头部样式 */
.auth-header {
  text-align: center;
  margin-bottom: 32px;
}

.logo-circle {
  width: 60px;
  height: 60px;
  background: linear-gradient(135deg, #409EFF 0%, #3a7bd5 100%);
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 16px;
  box-shadow: 0 8px 16px rgba(64, 158, 255, 0.3);
  transform: rotate(-10deg);
}

.logo-circle i {
  font-size: 32px;
  color: white;
  transform: rotate(10deg);
}

.auth-header h1 {
  font-size: 24px;
  font-weight: 700;
  color: #111827; /* 加深标题颜色 */
  margin: 0 0 8px;
  letter-spacing: 1px;
}

.subtitle {
  font-size: 14px;
  color: rgba(0, 0, 0, 0.6);
  margin: 0;
}

/* 胶囊式 Tab 切换 */
.auth-tabs-wrapper {
  background: rgba(255, 255, 255, 0.3);
  border-radius: 12px;
  padding: 4px;
  margin-bottom: 30px;
  /* 内阴影增加凹陷的立体感 */
  box-shadow: inset 0 1px 2px rgba(255, 255, 255, 0.5);
}

.auth-tabs {
  display: flex;
  position: relative;
}

.auth-tab {
  flex: 1;
  text-align: center;
  padding: 10px 0;
  font-size: 15px;
  font-weight: 600;
  color: #6b7280;
  cursor: pointer;
  position: relative;
  z-index: 2;
  transition: color 0.3s;
}

.auth-tab.active {
  color: #1f2937;
}

.tab-slider {
  position: absolute;
  top: 0;
  left: 0;
  width: 50%;
  height: 100%;
  background: white;
  border-radius: 10px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  z-index: 1;
}

/* 表单输入区 */
.auth-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.form-item {
  position: relative;
  display: flex;
  align-items: center;
}

.input-icon {
  position: absolute;
  left: 16px;
  color: #9ca3af;
  font-size: 18px;
  z-index: 2;
  transition: color 0.3s;
}

.form-item input {
  width: 100%;
  padding: 14px 16px 14px 44px;
  /* 替换掉原本的灰色 #f9fafb，改为半透明白 */
  background: rgba(255, 255, 255, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.6);
  border-radius: 12px;
  font-size: 15px;
  color: #1f2937;
  transition: all 0.3s;
}

.form-item input::placeholder {
  color: rgba(0, 0, 0, 0.45);
}

.form-item input:focus {
  outline: none;
  /* 聚焦时稍微变白一点，让用户看清输入内容 */
  background: rgba(255, 255, 255, 0.75);
  border-color: #409EFF;
  box-shadow: 0 0 0 4px rgba(64, 158, 255, 0.1);
}

.form-item input:focus + .input-icon,
.form-item input:not(:placeholder-shown) + .input-icon {
  color: #409EFF;
}

/* 错误提示 */
.error-message {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #ef4444;
  background: #fef2f2;
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 13px;
  margin-top: -4px;
}

/* 提交按钮 */
.submit-btn {
  width: 100%;
  padding: 14px;
  background: #5b8ff9;
  color: white;
  border: none;
  border-radius: 12px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
  margin-top: 8px;
}

.submit-btn:hover:not(:disabled) {
  background: #4c7de0;
  transform: translateY(-1px);
  box-shadow: 0 6px 16px rgba(64, 158, 255, 0.4);
}

.submit-btn:disabled {
  background: #93c5fd;
  cursor: not-allowed;
  box-shadow: none;
}

/* 底部提示 */
.auth-footer {
  margin-top: 24px;
  text-align: center;
  font-size: 13px;
  color: #9ca3af;
  padding-top: 20px;
  border-top: 1px solid #f3f4f6;
}
</style>