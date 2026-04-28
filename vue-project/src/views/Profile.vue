<template>
  <div class="profile-page">
    <div class="profile-container">
      <div class="user-card">
        <div class="user-profile-left">
          <div class="user-avatar">{{ user.username?.charAt(0).toUpperCase() }}</div>
          <div class="user-info">
            <h2>{{ user.username }}</h2>
            <span class="user-role">{{ user.role === 'admin' ? '管理员' : '普通用户' }}</span>
          </div>
        </div>
        <button class="logout-btn" @click="logout">
          <svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round" class="icon"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>
          退出登录
        </button>
      </div>

      <div class="tabs-container">
        <div class="tabs">
          <div class="tab" :class="{ active: activeTab === 'favorites' }" @click="activeTab = 'favorites'">
            <span class="tab-icon">⭐</span> 收藏 ({{ favorites.length }})
          </div>
          <div class="tab" :class="{ active: activeTab === 'history' }" @click="activeTab = 'history'">
            <span class="tab-icon">📜</span> 历史 ({{ history.length }})
          </div>
        </div>
      </div>

      <div class="list-content">
        <div v-if="activeTab === 'favorites'" class="spot-list">
          <div v-if="favorites.length === 0" class="empty-state">
            <div class="empty-icon">📁</div>
            <p>暂无收藏</p>
          </div>
          <div v-else v-for="spot in favorites" :key="spot.id" class="spot-item" @click="goToSpot(spot.poiId)">
            <div class="spot-info">
              <h3>{{ spot.name }}</h3>
              <div class="spot-tags">
                <span class="tag city-tag">{{ spot.city }}</span>
                <span class="tag rating-tag">⭐ {{ spot.rating }}</span>
                <span class="tag price-tag">¥{{ spot.price || '免费' }}</span>
              </div>
            </div>
            <button class="action-btn danger-btn" @click.stop="removeFavorite(spot.poiId)">取消收藏</button>
          </div>
        </div>

        <div v-if="activeTab === 'history'" class="spot-list">
          <div v-if="history.length > 0" class="clear-btn-wrapper">
            <button class="action-btn clear-history-btn" @click="clearHistory">
              <svg viewBox="0 0 24 24" width="14" height="14" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
              清空历史记录
            </button>
          </div>
          <div v-if="history.length === 0" class="empty-state">
            <div class="empty-icon">⏱️</div>
            <p>暂无历史记录</p>
          </div>
          <div v-else v-for="spot in history" :key="spot.id" class="spot-item" @click="goToSpot(spot.poiId)">
            <div class="spot-info">
              <h3>{{ spot.name }}</h3>
              <div class="spot-tags">
                <span class="tag city-tag">{{ spot.city }}</span>
                <span class="tag rating-tag">⭐ {{ spot.rating }}</span>
                <span class="tag price-tag">¥{{ spot.price || '免费' }}</span>
              </div>
            </div>
            <div class="arrow-icon">›</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import api, { historyAPI } from '@/api'

export default {
  name: 'Profile',
  data() {
    return {
      user: JSON.parse(localStorage.getItem('user') || '{}'),
      activeTab: 'favorites',
      favorites: [],
      history: []
    }
  },
  mounted() {
    this.fetchFavorites()
    this.fetchHistory()
  },
  methods: {
    getToken() {
      return localStorage.getItem('token')
    },
    async fetchFavorites() {
      try {
        const res = await api.get('/user/favorites')
        console.log('收藏API响应:', res)
        if (res.code === 200) {
          this.favorites = res.data || []
          console.log('收藏数据:', this.favorites)
        } else {
          console.error('API返回错误:', res)
        }
      } catch (e) {
        console.error('获取收藏失败', e)
      }
    },
    async fetchHistory() {
      try {
        const res = await api.get('/user/history?limit=50')
        if (res.code === 200) {
          this.history = res.data || []
        }
      } catch (e) {
        console.error('获取历史失败', e)
      }
    },
    async removeFavorite(poiId) {
      try {
        const res = await api.delete(`/user/favorites/${poiId}`)
        if (res.code === 200) {
          this.favorites = this.favorites.filter(f => f.poiId !== poiId)
        }
      } catch (e) {
        console.error('取消收藏失败', e)
      }
    },
    logout() {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      this.$router.push('/login')
    },
    async clearHistory() {
      if (!confirm('确定要清空所有历史记录吗？')) return
      try {
        const res = await historyAPI.clearHistory()
        if (res.code === 200) {
          this.history = []
        }
      } catch (e) {
        console.error('清空历史失败', e)
      }
    },
    goToSpot(poiId) {
      this.$router.push(`/spots/${poiId}`)
    }
  }
}
</script>

<style scoped>
/* 全局变量和基础设置 */
.profile-page {
  min-height: 100vh;
  background-color: #f8fafc; /* 非常淡的背景色，衬托卡片 */
  padding: 32px 20px;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

.profile-container {
  max-width: 800px;
  margin: 0 auto;
}

/* 用户卡片 */
.user-card {
  background: white;
  border-radius: 20px;
  padding: 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.03), 0 1px 3px rgba(0,0,0,0.02);
  margin-bottom: 32px;
  transition: transform 0.2s ease;
}

.user-profile-left {
  display: flex;
  align-items: center;
  gap: 20px;
}

.user-avatar {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: linear-gradient(135deg, #6366f1 0%, #a855f7 100%);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  font-weight: 600;
  box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3);
}

.user-info h2 {
  margin: 0 0 8px 0;
  font-size: 22px;
  font-weight: 700;
  color: #1e293b;
}

.user-role {
  font-size: 13px;
  font-weight: 500;
  color: #4f46e5;
  background: #e0e7ff;
  padding: 4px 12px;
  border-radius: 20px;
  letter-spacing: 0.5px;
}

.logout-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  background: #f1f5f9;
  border: none;
  border-radius: 12px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  color: #64748b;
  transition: all 0.2s ease;
}

.logout-btn:hover {
  background: #e2e8f0;
  color: #0f172a;
}

/* 现代分段式 Tabs */
.tabs-container {
  margin-bottom: 24px;
}

.tabs {
  display: inline-flex;
  background: #e2e8f0;
  padding: 4px;
  border-radius: 14px;
  gap: 4px;
}

.tab {
  padding: 10px 24px;
  border-radius: 10px;
  cursor: pointer;
  font-size: 15px;
  font-weight: 500;
  color: #64748b;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  gap: 6px;
}

.tab-icon {
  font-size: 16px;
}

.tab:hover:not(.active) {
  color: #334155;
}

.tab.active {
  background: white;
  color: #0f172a;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

/* 列表容器 */
.spot-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 单个列表项 */
.spot-item {
  background: white;
  border-radius: 16px;
  padding: 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.02);
  border: 1px solid #f1f5f9;
  cursor: pointer;
  transition: all 0.2s ease;
}

.spot-item:hover {
  transform: translateY(-3px);
  box-shadow: 0 10px 20px rgba(0, 0, 0, 0.06);
  border-color: #e2e8f0;
}

.spot-info h3 {
  margin: 0 0 12px 0;
  font-size: 17px;
  font-weight: 600;
  color: #1e293b;
}

/* 信息标签 (Badges) */
.spot-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tag {
  font-size: 12px;
  font-weight: 500;
  padding: 4px 10px;
  border-radius: 8px;
}

.city-tag {
  background: #f1f5f9;
  color: #475569;
}

.rating-tag {
  background: #fffbeb;
  color: #d97706;
}

.price-tag {
  background: #ecfdf5;
  color: #059669;
}

/* 箭头图标 (用于历史记录) */
.arrow-icon {
  color: #cbd5e1;
  font-size: 24px;
  font-weight: 300;
  padding-right: 8px;
}

/* 动作按钮 */
.action-btn {
  padding: 8px 16px;
  border: none;
  border-radius: 10px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.2s ease;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.danger-btn {
  background: #fef2f2;
  color: #ef4444;
}

.danger-btn:hover {
  background: #fee2e2;
  color: #dc2626;
}

/* 清空历史按钮特殊处理 */
.clear-btn-wrapper {
  margin-bottom: 8px;
  display: flex;
  justify-content: flex-end;
}

.clear-history-btn {
  background: transparent;
  color: #ef4444;
  padding: 8px 12px;
}

.clear-history-btn:hover {
  background: #fef2f2;
}

/* 空状态 */
.empty-state {
  text-align: center;
  padding: 60px 20px;
  background: white;
  border-radius: 16px;
  border: 2px dashed #e2e8f0;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
  opacity: 0.8;
}

.empty-state p {
  color: #64748b;
  font-size: 15px;
  margin: 0;
}

/* 响应式适配 */
@media (max-width: 600px) {
  .user-card {
    flex-direction: column;
    align-items: flex-start;
    gap: 20px;
  }
  
  .logout-btn {
    width: 100%;
    justify-content: center;
  }

  .spot-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .action-btn {
    width: 100%;
  }

  .arrow-icon {
    display: none;
  }
}
</style>