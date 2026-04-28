<template>
  <div class="spots-page" :class="{ 'show-top-bar': showTopBar }">
    
    <div class="search-hero">
      <div class="hero-bg-glow"></div>
      <div class="hero-bg-pattern"></div>
      <div class="hero-content">
        <h1 class="page-title">探索目的地</h1>
        <p class="page-subtitle">收录全网精选景点，发现你的下一站旅程</p>
        
        <div class="search-bar-wrapper">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索景点名称、城市、或者你能想到的关键词..."
            clearable
            class="modern-search-input"
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          >
            <template #prefix>
              <el-icon class="search-icon"><Search /></el-icon>
            </template>
            <template #append>
              <button class="search-btn" @click="handleSearch">搜索</button>
            </template>
          </el-input>
        </div>
      </div>
    </div>

    <div v-if="loading" class="skeleton-screen">
      <div class="spots-grid">
        <div v-for="i in pageSize" :key="'skel-' + i" class="skeleton-spot-card">
          <div class="skel-image"></div>
          <div class="skel-content">
            <div class="skel-title"></div>
            <div class="skel-address"></div>
            <div class="skel-footer">
              <div class="skel-rating"></div>
              <div class="skel-price"></div>
            </div>
          </div>
          <div class="shimmer"></div>
        </div>
      </div>
    </div>

    <div class="content-wrapper">

      <div class="results-meta" v-if="!loading && total > 0">
        为您找到 <span class="highlight">{{ total }}</span> 个精彩目的地
      </div>

      <transition-group v-if="!loading" name="stagger" tag="div" class="spots-grid">
        <div
          v-for="(spot, index) in spotsList"
          :key="spot.id || index"
          class="spot-card"
          @click="goToDetail(spot.poiId)"
          :style="{ animationDelay: `${(index % 12) * 0.05}s` }"
        >
          <div class="spot-image">
            <img :src="spot.imageUrl || defaultImage" :alt="spot.name" @error="handleImageError" loading="lazy" />
            <div class="level-badge" v-if="spot.level">{{ spot.level }}</div>
            
            <div class="hover-overlay">
              <span>查看详情 <el-icon><ArrowRight /></el-icon></span>
            </div>
          </div>
          
          <div class="spot-info">
            <h3 class="spot-name">{{ spot.name }}</h3>
            <p class="spot-address">
              <el-icon class="location-icon"><Location /></el-icon>
              {{ spot.address || spot.province + ' ' + spot.city }}
            </p>
            
            <div class="spot-meta">
              <div class="rating-pill" v-if="spot.rating">
                <el-icon><StarFilled /></el-icon>
                <span>{{ spot.rating }}</span>
              </div>
              <div class="rating-pill empty" v-else>暂无评分</div>
              
              <div class="price-pill" :class="{ 'is-free': spot.isFree || !spot.price }">
                {{ spot.isFree ? '免费开放' : (spot.price ? '¥' + spot.price : '价格待定') }}
              </div>
            </div>
          </div>
        </div>
      </transition-group>

      <div class="empty-state" v-if="!loading && spotsList.length === 0">
        <div class="empty-icon">🔍</div>
        <h3>未能找到相关景点</h3>
        <p>换个搜索词试试，或者检查一下拼写是否正确</p>
        <button class="reset-btn" @click="() => { searchKeyword = ''; handleSearch(); }">查看全部景点</button>
      </div>

      <div class="pagination-wrapper" v-if="total > 0 && !loading">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[12, 24, 36, 48]"
          layout="total, sizes, prev, pager, next, jumper"
          :total="total"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
          background
        />
      </div>
      
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { Search, Location, StarFilled, ArrowRight } from '@element-plus/icons-vue'
import api from '@/api'

export default {
  name: 'Spots',
  components: { Search, Location, StarFilled, ArrowRight },
  setup() {
    const router = useRouter()
    const loading = ref(false)
    const searchKeyword = ref('')
    const currentPage = ref(1)
    const pageSize = ref(12)
    const total = ref(0)
    const spotsList = ref([])
    const defaultImage = 'https://picsum.photos/400/300?random=1'

    // 滚动监听：页面顶部时显示深色条，让毛玻璃导航栏与英雄区无缝过渡
    const showTopBar = ref(true)
    let scrollHandler
    onMounted(() => {
      scrollHandler = () => { showTopBar.value = window.scrollY < 70 }
      window.addEventListener('scroll', scrollHandler, { passive: true })
      scrollHandler()
    })
    onUnmounted(() => window.removeEventListener('scroll', scrollHandler))

    const fetchSpots = async () => {
      loading.value = true
      try {
        const result = await api.get('/scenic-spots', {
          params: {
            page: currentPage.value,
            size: pageSize.value,
            keyword: searchKeyword.value
          }
        })
        if (result.code === 200) {
          spotsList.value = result.data.list || []
          total.value = result.data.total || 0
        }
      } catch (error) {
        console.error('获取景点列表失败:', error)
      } finally {
        // 微小延迟让骨架屏动画更平滑
        setTimeout(() => { loading.value = false }, 400)
      }
    }

    const handleSearch = () => {
      currentPage.value = 1
      fetchSpots()
    }

    const handleSizeChange = (size) => {
      pageSize.value = size
      currentPage.value = 1
      fetchSpots()
    }

    const handleCurrentChange = (page) => {
      currentPage.value = page
      // 切换分页时自动平滑滚动到顶部
      window.scrollTo({ top: 0, behavior: 'smooth' })
      fetchSpots()
    }

    const handleImageError = (e) => {
      e.target.src = defaultImage
    }

    const goToDetail = (id) => {
      router.push(`/spots/${id}`)
    }

    onMounted(() => {
      fetchSpots()
    })

    return {
      loading,
      showTopBar,
      searchKeyword,
      currentPage,
      pageSize,
      total,
      spotsList,
      defaultImage,
      handleSearch,
      handleSizeChange,
      handleCurrentChange,
      handleImageError,
      goToDetail
    }
  }
}
</script>

<style scoped>
.spots-page {
  min-height: calc(100vh - 70px);
  background-color: #f4f7fb;
  padding-bottom: 60px;
  position: relative;
}

/* 深色条 — 页面顶部时固定在导航栏背后，让毛玻璃呈现与英雄区一致的颜色；滚下去后自动消失 */
.spots-page.show-top-bar::before {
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

/* ================= 顶部探索区 ================= */
.search-hero {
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

/* 推荐页同款发光背景 */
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

.hero-bg-pattern {
  position: absolute;
  inset: 0;
  background-image: radial-gradient(rgba(255, 255, 255, 0.1) 1px, transparent 1px);
  background-size: 30px 30px;
  opacity: 0.2;
}

.hero-content {
  position: relative;
  z-index: 1;
  max-width: 800px;
  margin: 0 auto;
}

.page-title {
  font-size: 40px;
  font-weight: 800;
  margin: 0 0 12px;
  letter-spacing: 1px;
}

.page-subtitle {
  font-size: 16px;
  color: #94a3b8;
  margin-bottom: 40px;
}

/* ================= 现代搜索框 ================= */
.search-bar-wrapper {
  position: relative;
  max-width: 600px;
  margin: 0 auto;
  box-shadow: 0 20px 40px rgba(0,0,0,0.2);
  border-radius: 40px;
}

:deep(.modern-search-input .el-input__wrapper) {
  padding: 8px 24px;
  border-radius: 40px 0 0 40px;
  box-shadow: none !important;
  background: white;
  height: 56px;
  font-size: 16px;
}

:deep(.modern-search-input .el-input-group__append) {
  background: white;
  border: none;
  border-radius: 0 40px 40px 0;
  padding: 0 8px 0 0;
  box-shadow: none !important;
}

.search-icon {
  font-size: 20px;
  color: #94a3b8;
}

.search-btn {
  background: linear-gradient(135deg, #38bdf8, #6366f1);
  color: white;
  border: none;
  height: 44px;
  padding: 0 30px;
  border-radius: 30px;
  font-size: 15px;
  font-weight: bold;
  cursor: pointer;
  transition: all 0.3s ease;
  margin-right: 6px;
}

.search-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(56, 189, 248, 0.4);
}

/* ================= 主体内容区 ================= */
.content-wrapper {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 30px;
}

.results-meta {
  margin: 30px 0 20px;
  font-size: 15px;
  color: #64748b;
  font-weight: 500;
}

.results-meta .highlight {
  color: #38bdf8;
  font-weight: bold;
  font-size: 18px;
}

/* ================= 卡片网格 ================= */
.spots-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 24px;
}

.spot-card {
  background: white;
  border-radius: 16px;
  overflow: hidden;
  cursor: pointer;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.03);
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  border: 1px solid #f1f5f9;
  animation: fadeInUp 0.5s ease-out backwards;
}

.spot-card:hover {
  transform: translateY(-6px);
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.08);
  border-color: #e2e8f0;
}

/* 图片区域 */
.spot-image {
  position: relative;
  height: 200px;
  overflow: hidden;
}

.spot-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.7s ease;
}

.spot-card:hover .spot-image img {
  transform: scale(1.05);
}

.level-badge {
  position: absolute;
  top: 12px;
  left: 12px;
  background: rgba(15, 23, 42, 0.7);
  backdrop-filter: blur(4px);
  color: #fcd34d;
  padding: 4px 12px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 700;
  border: 1px solid rgba(255,255,255,0.1);
}

/* 悬浮遮罩 */
.hover-overlay {
  position: absolute;
  inset: 0;
  background: rgba(15, 23, 42, 0.3);
  opacity: 0;
  transition: opacity 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
}

.spot-card:hover .hover-overlay {
  opacity: 1;
}

.hover-overlay span {
  background: white;
  color: #0f172a;
  padding: 8px 20px;
  border-radius: 20px;
  font-size: 14px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 6px;
  transform: translateY(10px);
  transition: transform 0.3s ease;
}

.spot-card:hover .hover-overlay span {
  transform: translateY(0);
}

/* 信息区域 */
.spot-info {
  padding: 20px;
}

.spot-name {
  margin: 0 0 10px;
  font-size: 18px;
  color: #1e293b;
  font-weight: 700;
  display: -webkit-box;
  -webkit-line-clamp: 1;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.spot-address {
  margin: 0 0 16px;
  font-size: 13px;
  color: #64748b;
  display: flex;
  align-items: center;
  gap: 4px;
}

.location-icon {
  color: #94a3b8;
}

/* 胶囊标签区 */
.spot-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1px solid #f1f5f9;
  padding-top: 16px;
}

.rating-pill {
  display: flex;
  align-items: center;
  gap: 4px;
  background: #fffbeb;
  color: #d97706;
  padding: 4px 10px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 700;
}

.rating-pill.empty {
  background: #f1f5f9;
  color: #94a3b8;
  font-weight: 500;
}

.price-pill {
  font-size: 16px;
  color: #ef4444;
  font-weight: 700;
}

.price-pill.is-free {
  color: #10b981;
  font-size: 14px;
}

/* ================= 骨架屏 ================= */
.skeleton-screen {
  background: #f4f7fb;
  padding: 40px 20px;
}

.skeleton-screen .spots-grid {
  max-width: 1400px;
  margin: 0 auto;
}

/* 契合景点卡片"上图下文"的专属骨架屏 */
.skeleton-spot-card {
  background: white;
  border-radius: 16px;
  overflow: hidden;
  position: relative;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.03);
  border: 1px solid #f1f5f9;
}

.skel-image {
  height: 200px;
  background: #e2e8f0;
}

.skel-content {
  padding: 20px;
}

.skel-title {
  height: 20px;
  background: #e2e8f0;
  border-radius: 4px;
  width: 70%;
  margin-bottom: 16px;
}

.skel-address {
  height: 14px;
  background: #e2e8f0;
  border-radius: 4px;
  width: 50%;
  margin-bottom: 24px;
}

.skel-footer {
  border-top: 1px solid #f1f5f9;
  padding-top: 16px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.skel-rating {
  height: 24px;
  width: 60px;
  background: #e2e8f0;
  border-radius: 8px;
}

.skel-price {
  height: 18px;
  width: 50px;
  background: #e2e8f0;
  border-radius: 4px;
}

/* 推荐页同款扫光动画 */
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

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

/* ================= 空状态与分页 ================= */
.empty-state {
  text-align: center;
  padding: 80px 20px;
  background: white;
  border-radius: 20px;
  border: 1px dashed #cbd5e1;
  margin-top: 20px;
}

.empty-icon { font-size: 48px; margin-bottom: 16px; }
.empty-state h3 { font-size: 20px; color: #1e293b; margin-bottom: 8px; }
.empty-state p { color: #64748b; margin-bottom: 24px; }

.reset-btn {
  background: #f1f5f9;
  color: #475569;
  border: none;
  padding: 10px 24px;
  border-radius: 20px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}
.reset-btn:hover { background: #e2e8f0; color: #1e293b; }

.pagination-wrapper {
  margin-top: 40px;
  display: flex;
  justify-content: center;
  padding: 20px 0;
}

:deep(.el-pagination.is-background .el-pager li:not(.is-disabled).is-active) {
  background-color: #38bdf8 !important;
}

/* 响应式 */
@media (max-width: 768px) {
  .spots-grid { grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); }
  .page-title { font-size: 28px; }
  .search-hero { padding: 40px 15px; }
}
</style>