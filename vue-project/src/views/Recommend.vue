<template>
  <div class="recommend-page" :class="{ 'show-top-bar': showTopBar }">
    <div class="hero-section">
      <div class="hero-bg-glow"></div>
      <div class="hero-text">
        <h1>探索你的<span class="highlight">专属旅程</span></h1>
        <p>基于大数据与 AI，为你发现世间美景</p>
      </div>
      
      <div class="modern-tabs">
        <div class="tab-item" :class="{ active: activeTab === 'hot' }" @click="handleTabChange('hot')">
          🔥 热门榜单
        </div>
        <div class="tab-item" :class="{ active: activeTab === 'personalized' }" @click="handleTabChange('personalized')">
          ✨ 为您推荐
        </div>
        <div class="tab-item ai-tab" :class="{ active: activeTab === 'ai' }" @click="handleTabChange('ai')">
          🤖 AI 智能向导
        </div>
      </div>
    </div>

    <div v-if="loading" class="skeleton-screen">
      <div class="recommend-gallery">
        <div v-for="i in 8" :key="'skel-' + i" class="skeleton-card">
          <div class="shimmer"></div>
        </div>
      </div>
    </div>

    <div class="content-wrapper">
      
      <div class="tools-container">
        <transition name="fade" mode="out-in">
          <div class="filter-bar" v-if="activeTab === 'hot'">
            <el-select v-model="selectedCity" placeholder="切换城市探索" clearable @change="handleCityChange" class="custom-select" effect="light">
              <el-option label="全国推荐" value="" />
              <el-option v-for="city in cities" :key="city" :label="city" :value="city" />
            </el-select>
          </div>
          
          <div class="action-bar" v-else-if="activeTab === 'personalized' && isLoggedIn">
            <button class="refresh-btn" @click="handleRefresh" :disabled="refreshing" :class="{ 'is-loading': refreshing }">
              <el-icon class="spin-icon" v-if="refreshing"><Refresh /></el-icon>
              <el-icon v-else><Refresh /></el-icon>
              {{ refreshing ? '正在重新计算特征向量...' : '重新生成专属推荐' }}
            </button>
          </div>
        </transition>
      </div>

      <transition-group v-if="activeTab !== 'ai'" name="stagger" tag="div" class="recommend-gallery">
        
        <div v-if="activeTab === 'personalized' && !isLoggedIn" key="empty-login" class="empty-state glass-panel">
          <div class="empty-icon">🔐</div>
          <h3>开启您的个性化旅程</h3>
          <p>登录后，系统将分析您的浏览与收藏，生成独一无二的推荐地图。</p>
        </div>

        <div v-else-if="spots.length === 0" key="empty-data" class="empty-state glass-panel">
          <div class="empty-icon">🏜️</div>
          <h3>暂无灵感</h3>
          <p>{{ emptyDescription }}</p>
        </div>

        <div v-else v-for="(spot, index) in spots" :key="spot.poiId || index" class="magazine-card" @click="goToDetail(spot.poiId)" :style="{ animationDelay: `${index * 0.05}s` }">
          <img :src="spot.imageUrl || 'https://picsum.photos/600/800?random=' + index" :alt="spot.name" class="card-bg" />
          <div class="card-overlay glassmorphism">
            <div class="card-header">
              <span class="city-badge"><el-icon><Location /></el-icon> {{ spot.city }}</span>
              <span class="rank-badge" v-if="activeTab === 'hot'">TOP {{ index + 1 }}</span>
            </div>
            <div class="card-content">
              <h3 class="line-clamp-1">{{ spot.name }}</h3>
              <div class="meta-info">
                <div class="rating-box">⭐ {{ spot.rating || '4.5' }}</div>
                <span class="reviews">{{ spot.reviewCount || 0 }} 人探索过</span>
              </div>
            </div>
          </div>
        </div>
      </transition-group>

      <transition name="fade">
        <div v-if="activeTab === 'ai'" class="ai-module">
          <div class="ai-glass-card">
            <div class="ai-header">
              <div class="orb-container">
                <div class="glowing-orb"></div>
                <span class="ai-avatar">🤖</span>
              </div>
              <h2>AI 行程规划引擎</h2>
              <p>结合您的个人偏好与景点数据，秒级生成专属旅行方案</p>
            </div>

            <div class="chat-area">
              <div v-if="planResults.length === 0 && Object.keys(weatherData).length === 0" class="ai-prompt-start">
                <div class="ai-message bot">亲，告诉我这个周末你想带谁去哪里？😊</div>
              </div>

              <!-- 天气预报卡片 -->
              <div v-if="Object.keys(weatherData).length > 0" class="weather-section">
                <div v-for="(days, city) in weatherData" :key="city" class="weather-city-block">
                  <div class="weather-city-title">
                    <el-icon><Sunny /></el-icon> {{ city }} · 未来7天天气
                  </div>
                  <div class="weather-list">
                    <div v-for="day in days" :key="day.date" class="weather-item">
                      <div class="weather-week">{{ day.week }}</div>
                      <div class="weather-icon">{{ weatherIconMap[day.textDay] || '☀️' }}</div>
                      <div class="weather-temp">{{ day.tempMin }}° / {{ day.tempMax }}°</div>
                      <div class="weather-desc">{{ day.textDay }}</div>
                      <div class="weather-wind">{{ day.windDirDay }} {{ day.windScaleDay }}级</div>
                    </div>
                  </div>
                </div>
              </div>
              <div v-else-if="loadingWeather && planSpots.length > 0" class="weather-section">
                <div class="weather-loading">加载天气信息中...</div>
              </div>

              <div v-if="planSpots.length > 0" class="plan-results">
                <div class="summary-card" v-if="planSummary">
                  <div class="summary-title">✨ 出行总结</div>
                  <div class="summary-content">{{ planSummary }}</div>
                </div>
                <div v-for="(item, idx) in planSpots" :key="idx" class="plan-card" @click="goToSpot(item.poiId)">
                  <div class="plan-card-header">
                    <span class="plan-city">{{ item.city }}</span>
                    <span class="plan-name">{{ item.name }}</span>
                  </div>
                  <div class="plan-item">
                    <span class="plan-label">推荐理由</span>
                    <span class="plan-value">{{ item.reason }}</span>
                  </div>
                  <div class="plan-item">
                    <span class="plan-label">行程安排</span>
                    <span class="plan-value">{{ item.schedule }}</span>
                  </div>
                  <div class="plan-item">
                    <span class="plan-label">适合人群</span>
                    <span class="plan-value">{{ item.fitFor }}</span>
                  </div>
                  <div class="plan-item">
                    <span class="plan-label">小贴士</span>
                    <span class="plan-value">{{ item.tips }}</span>
                  </div>
                </div>
              </div>
            </div>

            <div class="input-row">
              <textarea
                v-model="planPreference"
                class="plan-input"
                placeholder="例如：带父母去西安，三天两夜，节奏慢一点..."
                rows="2"
                :disabled="isPlanning"
                @keydown.enter.exact.prevent="handlePlan"
              ></textarea>
              <button class="send-btn" @click="handlePlan" :disabled="isPlanning || !planPreference.trim()">
                <span v-if="isPlanning" class="loading-dot">⚡</span>
                <svg v-else viewBox="0 0 24 24" width="20" height="20" stroke="currentColor" stroke-width="2" fill="none"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>
              </button>
            </div>
          </div>
        </div>
      </transition>

    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { recommendAPI, tripAPI, weatherAPI } from '@/api'
import { ElMessage } from 'element-plus'
import { Location, Refresh, Sunny } from '@element-plus/icons-vue'

const router = useRouter()

// 滚动监听：页面顶部时显示深色条，让毛玻璃导航栏与英雄区无缝过渡
const showTopBar = ref(true)
let scrollHandler
onMounted(() => {
  scrollHandler = () => { showTopBar.value = window.scrollY < 70 }
  window.addEventListener('scroll', scrollHandler, { passive: true })
  scrollHandler()
})
onUnmounted(() => window.removeEventListener('scroll', scrollHandler))

// 天气图标映射
const weatherIconMap = {
  '晴': '☀️', '多云': '⛅', '阴': '☁️', '小雨': '🌦️',
  '中雨': '🌧️', '大雨': '🌧️', '雷阵雨': '⛈️', '暴雨': '🌊',
  '雪': '❄️', '小雪': '🌨️', '中雪': '❄️', '大雪': '❄️',
  '雾': '🌫️', '霾': '😶‍🌫️', '大风': '💨', '扬沙': '🏜️',
  '浮尘': '🏜️', '强对流': '🌪️', '晴间多云': '⛅',
}

const activeTab = ref('hot')
const selectedCity = ref('')
const loading = ref(false)
const refreshing = ref(false)
const spots = ref([])
const cities = ref(['北京', '上海', '杭州', '南京', '苏州', '成都', '重庆', '西安', '广州', '深圳'])
const planPreference = ref('')
const planResults = ref([])
const isPlanning = ref(false)
const weatherData = ref({})        // { "北京": [...days], "西安": [...] }
const loadingWeather = ref(false)

const isLoggedIn = computed(() => !!localStorage.getItem('token'))

const planSpots = computed(() => {
  const data = planResults.value
  if (!data) return []
  if (Array.isArray(data)) return data
  return data.spots || []
})

const planSummary = computed(() => {
  if (!planResults.value || Array.isArray(planResults.value)) return ''
  return planResults.value.summary || ''
})

const emptyDescription = computed(() => {
  if (activeTab.value === 'hot') return '暂无热门推荐数据，试试切换城市'
  return isLoggedIn.value ? '暂无推荐数据，请先去景点库收藏一些喜欢的景点吧' : '请先登录'
})

const loadHotSpots = async () => {
  loading.value = true
  try {
    const res = await recommendAPI.getHotSpots(selectedCity.value || null, 10)
    if (res.code === 200) spots.value = res.data || []
  } catch (e) {
    ElMessage.error('加载热门推荐失败')
  } finally {
    // 稍微延迟关闭 loading，让骨架屏动画展示得更优雅
    setTimeout(() => { loading.value = false }, 400)
  }
}

const loadPersonalized = async () => {
  if (!isLoggedIn.value) {
    spots.value = []
    return
  }
  loading.value = true
  try {
    const res = await recommendAPI.getPersonalized(null, 10)
    if (res.code === 200) spots.value = res.data || []
  } catch (e) {
    ElMessage.error('加载个性化推荐失败')
  } finally {
    setTimeout(() => { loading.value = false }, 400)
  }
}

const handleTabChange = (tab) => {
  if (activeTab.value === tab) return
  activeTab.value = tab
  if (tab === 'hot') loadHotSpots()
  else if (tab === 'personalized') loadPersonalized()
}

const handleCityChange = () => loadHotSpots()

const handleRefresh = async () => {
  refreshing.value = true
  try {
    await recommendAPI.refresh()
    ElMessage.success('推荐系统已重新计算您的喜好')
    setTimeout(() => {
      loadPersonalized()
      refreshing.value = false
    }, 1200)
  } catch (e) {
    ElMessage.error('刷新推荐失败')
    refreshing.value = false
  }
}

const fetchWeatherForCities = async (cities) => {
  loadingWeather.value = true
  const uniqueCities = [...new Set(cities.filter(Boolean))]
  const results = {}
  await Promise.all(uniqueCities.map(async (city) => {
    try {
      const res = await weatherAPI.getForecast(city)
      if (res.success) results[city] = res.data
    } catch (e) { /* 单个城市天气失败不影响整体 */ }
  }))
  weatherData.value = results
  loadingWeather.value = false
}

const handlePlan = async () => {
  if (!planPreference.value.trim() || isPlanning.value) return
  isPlanning.value = true
  planResults.value = []
  weatherData.value = {}
  try {
    const res = await tripAPI.planTrip(planPreference.value)
    if (res.code === 200 && res.data) {
      planResults.value = res.data
      ElMessage.success('规划完成！')
      // 兼容两种返回格式：带 summary 的对象或纯数组
      const spots = Array.isArray(res.data) ? res.data : (res.data.spots || [])
      const cities = spots.map(item => item.city)
      fetchWeatherForCities(cities)
    } else {
      ElMessage.error(res.message || '生成失败')
    }
  } catch (e) {
    ElMessage.error('AI 服务异常，请稍后重试')
  } finally {
    isPlanning.value = false
  }
}

const goToDetail = (poiId) => router.push(`/spots/${poiId}`)
const goToSpot = (poiId) => { if (poiId) router.push(`/spots/${poiId}`) }

onMounted(() => loadHotSpots())
</script>

<style scoped>
.recommend-page {
  min-height: calc(100vh - 64px);
  background-color: #f4f7fb;
  padding-bottom: 80px;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  position: relative;
}

/* 顶部区域与环境光 */
.hero-section {
  position: relative;
  background: #0f172a;
  padding: 80px 20px 60px;
  text-align: center;
  color: white;
  border-radius: 0 0 40px 40px;
  margin-bottom: 40px;
  overflow: hidden;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
}

.hero-bg-glow {
  position: absolute;
  top: -50%;
  left: 50%;
  transform: translateX(-50%);
  width: 800px;
  height: 400px;
  background: radial-gradient(circle, rgba(56, 189, 248, 0.15) 0%, rgba(99, 102, 241, 0.15) 40%, transparent 70%);
  filter: blur(40px);
  pointer-events: none;
}

.hero-text {
  position: relative;
  z-index: 1;
}

.hero-text h1 {
  font-size: 40px;
  font-weight: 800;
  margin: 0 0 12px 0;
  letter-spacing: 1px;
}

.hero-text .highlight {
  color: #38bdf8;
  background: linear-gradient(135deg, #38bdf8, #a855f7);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.hero-text p {
  color: #94a3b8;
  font-size: 16px;
  margin-bottom: 40px;
}

/* 现代胶囊 Tabs */
.modern-tabs {
  position: relative;
  z-index: 1;
  display: inline-flex;
  background: rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(12px);
  padding: 6px;
  border-radius: 50px;
  gap: 8px;
  border: 1px solid rgba(255, 255, 255, 0.05);
}

.tab-item {
  padding: 12px 32px;
  border-radius: 40px;
  font-size: 15px;
  font-weight: 600;
  color: #94a3b8;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.tab-item:hover { color: white; }

.tab-item.active {
  background: white;
  color: #0f172a;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

.tab-item.ai-tab.active {
  background: linear-gradient(135deg, #6366f1, #d946ef);
  color: white;
}

/* 主体内容区 */
.content-wrapper {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 20px;
}

/* 工具栏 */
.tools-container {
  height: 50px;
  margin-bottom: 30px;
  display: flex;
  justify-content: center;
}

:deep(.el-select .el-input__wrapper) {
  border-radius: 20px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.04);
  padding: 4px 16px;
}

.refresh-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 32px;
  background: white;
  border: none;
  border-radius: 30px;
  color: #1e293b;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);
  transition: all 0.3s ease;
}

.refresh-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(56, 189, 248, 0.15);
  color: #0ea5e9;
}

.refresh-btn.is-loading {
  background: #f1f5f9;
  color: #94a3b8;
  cursor: not-allowed;
}

.spin-icon { animation: rotation 1s linear infinite; }

/* 骨架屏容器 */
.skeleton-screen {
  background: #f4f7fb;
  padding: 40px 20px;
}

.skeleton-screen .recommend-gallery {
  max-width: 1400px;
  margin: 0 auto;
}

/* 深色条 — 页面顶部时固定在导航栏背后，让毛玻璃呈现与英雄区一致的 #0f172a；滚下去后自动消失，恢复毛玻璃效果 */
.recommend-page.show-top-bar::before {
  content: '';
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: 70px;
  background: #0f172a;
  z-index: 999;
  pointer-events: none;
}

/* 骨架屏 (Skeleton) */
.skeleton-card {
  height: 380px;
  border-radius: 24px;
  background: #e2e8f0;
  overflow: hidden;
  position: relative;
}

.shimmer {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.6), transparent);
  animation: shimmer 1.5s infinite;
}

@keyframes shimmer {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}

/* 图库布局 */
.recommend-gallery {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 24px;
}

/* 玻璃卡片 */
.magazine-card {
  position: relative;
  height: 380px;
  border-radius: 24px;
  overflow: hidden;
  cursor: pointer;
  box-shadow: 0 10px 20px rgba(0,0,0,0.03);
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
  animation: fadeInUp 0.5s ease-out backwards;
}

.magazine-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 20px 40px rgba(0,0,0,0.12);
}

.card-bg {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.8s ease;
}

.magazine-card:hover .card-bg { transform: scale(1.08); }

.card-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 20px;
}

/* 拟物化毛玻璃效果 */
.glassmorphism {
  background: linear-gradient(to bottom, rgba(0,0,0,0.1) 0%, rgba(0,0,0,0) 30%, rgba(0,0,0,0.8) 100%);
}

.magazine-card:hover .glassmorphism {
  background: linear-gradient(to bottom, rgba(0,0,0,0.1) 0%, rgba(0,0,0,0) 30%, rgba(0,0,0,0.9) 100%);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.city-badge {
  background: rgba(255,255,255,0.15);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255,255,255,0.2);
  color: white;
  padding: 6px 14px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 500;
  display: flex;
  align-items: center;
  gap: 4px;
}

.rank-badge {
  background: linear-gradient(135deg, #f59e0b, #ef4444);
  color: white;
  padding: 4px 10px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: bold;
  box-shadow: 0 4px 10px rgba(239, 68, 68, 0.3);
}

.card-content {
  color: white;
  transform: translateY(10px);
  transition: transform 0.3s ease;
}

.magazine-card:hover .card-content {
  transform: translateY(0);
}

.card-content h3 {
  font-size: 22px;
  font-weight: 700;
  margin: 0 0 12px 0;
  text-shadow: 0 2px 4px rgba(0,0,0,0.4);
}

.line-clamp-1 {
  display: -webkit-box;
  -webkit-line-clamp: 1;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.meta-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  opacity: 0.9;
}

.rating-box {
  background: rgba(255,255,255,0.2);
  backdrop-filter: blur(8px);
  padding: 4px 10px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: bold;
  color: #fcd34d;
}

.reviews { font-size: 13px; color: #cbd5e1; }

/* AI 界面预热版 */
.ai-module-placeholder {
  display: flex;
  justify-content: center;
  padding: 20px 0;
}

.ai-glass-card {
  background: rgba(255,255,255,0.7);
  backdrop-filter: blur(20px);
  border-radius: 32px;
  padding: 50px;
  width: 100%;
  max-width: 800px;
  margin: 0 auto;
  box-shadow: 0 20px 40px rgba(99, 102, 241, 0.05);
  border: 1px solid white;
}

.ai-header { text-align: center; margin-bottom: 40px; }

.orb-container {
  position: relative;
  width: 80px;
  height: 80px;
  margin: 0 auto 20px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.glowing-orb {
  position: absolute;
  inset: 0;
  background: conic-gradient(from 0deg, #6366f1, #a855f7, #ec4899, #6366f1);
  border-radius: 50%;
  animation: spin 4s linear infinite;
  filter: blur(10px);
  opacity: 0.6;
}

.ai-avatar { position: relative; font-size: 40px; z-index: 1; }

.ai-header h2 { font-size: 28px; color: #1e293b; margin-bottom: 12px; }
.ai-header p { color: #64748b; font-size: 15px; }

.chat-area {
  background: white;
  border-radius: 24px;
  padding: 20px;
  margin-bottom: 20px;
  min-height: 100px;
  box-shadow: 0 10px 30px rgba(0,0,0,0.03);
}

.ai-prompt-start {
  min-height: 60px;
  display: flex;
  align-items: center;
}

.ai-message.bot {
  background: #f8fafc;
  color: #334155;
  padding: 16px 20px;
  border-radius: 16px 16px 16px 4px;
  display: inline-block;
  font-size: 15px;
}

.plan-results {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.plan-card {
  background: #f8fafc;
  border-radius: 16px;
  padding: 16px 20px;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 1px solid #e2e8f0;
}

.plan-card:hover {
  background: #f1f5f9;
  transform: translateY(-2px);
  border-color: #6366f1;
}

.plan-card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.plan-city {
  background: linear-gradient(135deg, #6366f1, #a855f7);
  color: white;
  padding: 2px 10px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 600;
}

.plan-name {
  font-size: 16px;
  font-weight: 700;
  color: #1e293b;
}

.plan-item {
  display: flex;
  gap: 10px;
  margin-top: 8px;
  font-size: 14px;
  line-height: 1.5;
}

.plan-label {
  color: #94a3b8;
  font-weight: 500;
  min-width: 60px;
}

.plan-value {
  color: #334155;
  flex: 1;
}

.input-row {
  display: flex;
  gap: 12px;
  background: #f1f5f9;
  padding: 8px 8px 8px 20px;
  border-radius: 20px;
}

.plan-input {
  flex: 1;
  border: none;
  background: transparent;
  outline: none;
  font-size: 15px;
  color: #334155;
  resize: none;
  font-family: inherit;
  line-height: 1.5;
  padding-top: 4px;
}

.plan-input::placeholder { color: #94a3b8; }
.plan-input:disabled { opacity: 0.6; }

.send-btn {
  background: linear-gradient(135deg, #6366f1, #a855f7);
  border: none;
  width: 44px;
  height: 44px;
  border-radius: 16px;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s ease;
  flex-shrink: 0;
  align-self: flex-end;
}

.send-btn:hover:not(:disabled) {
  transform: scale(1.05);
  box-shadow: 0 4px 15px rgba(99, 102, 241, 0.4);
}

.send-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.loading-dot {
  animation: pulse 1s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

/* 动画定义 */
@keyframes rotation { 100% { transform: rotate(360deg); } }
@keyframes spin { 100% { transform: rotate(360deg); } }
@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(30px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Vue 过渡类 */
.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
.stagger-enter-active, .stagger-leave-active { transition: all 0.5s ease; }
.stagger-enter-from, .stagger-leave-to { opacity: 0; transform: translateY(30px); }
.stagger-leave-active { position: absolute; }

.glass-panel {
  background: rgba(255,255,255,0.7);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255,255,255,0.5);
}

/* 天气预报样式 */
.weather-section {
  margin-bottom: 20px;
}

.weather-city-block {
  background: linear-gradient(135deg, #1e3a5f, #2d5a87);
  border-radius: 16px;
  padding: 16px;
  color: white;
  margin-bottom: 12px;
}

.weather-city-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  color: #e0f2fe;
}

.weather-list {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding-bottom: 4px;
}

.weather-item {
  min-width: 80px;
  text-align: center;
  background: rgba(255,255,255,0.1);
  border-radius: 12px;
  padding: 10px 6px;
  flex-shrink: 0;
}

.weather-week {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 4px;
}

.weather-icon {
  font-size: 24px;
  margin: 4px 0;
}

.weather-temp {
  font-size: 14px;
  font-weight: 600;
}

.weather-desc {
  font-size: 11px;
  opacity: 0.8;
  margin-top: 2px;
}

.weather-wind {
  font-size: 10px;
  opacity: 0.6;
  margin-top: 2px;
}

.weather-loading {
  text-align: center;
  color: #64748b;
  padding: 12px;
  font-size: 14px;
}

.weather-section + .plan-results {
  margin-top: 0;
}

/* 出行总结卡片 */
.summary-card {
  background: linear-gradient(135deg, #eef2ff, #f0fdf4);
  border: 1px solid #c7d2fe;
  border-radius: 16px;
  padding: 20px 24px;
  margin-bottom: 16px;
}

.summary-title {
  font-size: 16px;
  font-weight: 700;
  color: #4338ca;
  margin-bottom: 10px;
}

.summary-content {
  font-size: 14px;
  line-height: 1.8;
  color: #374151;
  white-space: pre-wrap;
}
</style>