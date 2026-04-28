<template>
  <div class="spot-detail-page">
    <div v-if="loading" class="loading">
      <el-skeleton :rows="6" animated />
    </div>

    <template v-else-if="spot">
      <div class="spot-hero-card">
        <div class="hero-image-wrapper">
          <img :src="spot.imageUrl || defaultImage" :alt="spot.name" @error="handleImageError" />
          <div class="image-actions">
            <el-tooltip content="返回上一页" placement="right">
              <el-button :icon="ArrowLeft" circle size="large" @click="$router.back()" />
            </el-tooltip>
          </div>
        </div>

        <div class="hero-info">
          <div>
            <div class="title-row">
              <h1>{{ spot.name }}</h1>
              <div class="main-actions">
                <el-button-group>
                  <el-button 
                    :type="isLiked ? 'primary' : 'default'" 
                    @click="toggleLike"
                    :title="isLiked ? '取消点赞' : '点赞'"
                  >
                    <el-icon><Pointer /></el-icon>
                    <span>{{ isLiked ? '已点赞' : '点赞' }}</span>
                  </el-button>
                  <el-button 
                    :type="isFavorited ? 'danger' : 'default'" 
                    @click="toggleFavorite"
                    :title="isFavorited ? '取消收藏' : '收藏'"
                  >
                    <el-icon><StarFilled v-if="isFavorited" /><Star v-else /></el-icon>
                    <span>{{ isFavorited ? '已收藏' : '收藏' }}</span>
                  </el-button>
                </el-button-group>
              </div>
            </div>

            <div class="tags-row">
              <el-tag v-if="spot.level" effect="dark">{{ spot.level }}</el-tag>
              <el-tag type="success" v-if="spot.isFree">免费开放</el-tag>
              <el-tag type="warning" v-else-if="spot.price">门票 ¥{{ spot.price }}</el-tag>
              <el-divider direction="vertical" />
              <span class="location-text">
                <el-icon><Location /></el-icon> {{ spot.province }}<span v-if="spot.city"> · {{ spot.city }}</span>
              </span>
            </div>
          </div>

          <div class="bottom-actions-container">
            <div class="external-links">
              <el-button v-if="spot.latitude && spot.longitude" type="primary" plain size="default" @click="openBaiduMap">
                <el-icon><MapLocation /></el-icon>查看地图
              </el-button>
              <el-button v-if="spot.poiId" type="success" plain size="default" @click="openCtrip">
                <el-icon><Link /></el-icon>携程预订
              </el-button>
            </div>
            
            <div class="analysis-action">
              <el-button type="warning" size="large" class="analysis-btn" @click="goToAnalysis">
                <el-icon><TrendCharts /></el-icon>生成专属深度分析报告
              </el-button>
            </div>
          </div>
        </div>
      </div>

      <el-card class="info-card">
        <template #header>
          <div class="card-header">
            <span>基本信息</span>
          </div>
        </template>
        <el-descriptions :column="3" border>
          <el-descriptions-item label="景点名称">{{ spot.name }}</el-descriptions-item>
          <el-descriptions-item label="所属省份">{{ spot.province }}</el-descriptions-item>
          <el-descriptions-item label="所属城市">{{ spot.city || '-' }}</el-descriptions-item>
          <el-descriptions-item label="景点级别">{{ spot.level || '-' }}</el-descriptions-item>
          <el-descriptions-item label="景区评分">
            <span v-if="spot.rating" style="color: #f5a623">
              <el-icon><Star /></el-icon> {{ spot.rating }}
            </span>
            <span v-else>-</span>
          </el-descriptions-item>
          <el-descriptions-item label="点评数量">{{ spot.reviewCount || 0 }}</el-descriptions-item>
          <el-descriptions-item label="门票价格">
            {{ spot.isFree ? '免费' : (spot.price ? '¥' + spot.price : '暂无') }}
          </el-descriptions-item>
          <el-descriptions-item label="开放时间">{{ spot.openingHours || '暂无信息' }}</el-descriptions-item>
          <el-descriptions-item label="景点类型">{{ spot.type || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <el-card class="intro-card" v-if="spot.introduction">
        <template #header>
          <div class="card-header">
            <span>景点介绍</span>
          </div>
        </template>
        <div class="introduction">
          {{ spot.introduction }}
        </div>
      </el-card>

      <el-card class="location-card" v-if="spot.latitude && spot.longitude">
        <template #header>
          <div class="card-header">
            <span>地理位置</span>
          </div>
        </template>
        <el-descriptions :column="2" border>
          <el-descriptions-item label="纬度">{{ spot.latitude }}</el-descriptions-item>
          <el-descriptions-item label="经度">{{ spot.longitude }}</el-descriptions-item>
          <el-descriptions-item label="所属区域">{{ spot.area || '-' }}</el-descriptions-item>
          <el-descriptions-item label="POI ID">{{ spot.poiId || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <el-card class="tags-card" v-if="spot.tags">
        <template #header>
          <div class="card-header">
            <span>特色标签</span>
          </div>
        </template>
        <div class="tag-list">
          <el-tag v-for="tag in parseTags(spot.tags)" :key="tag" type="info">
            {{ tag }}
          </el-tag>
        </div>
      </el-card>
    </template>

    <el-empty v-else-if="!loading && !spot" description="景点不存在" />
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Location, Star, Link, MapLocation, StarFilled, Pointer, TrendCharts } from '@element-plus/icons-vue'
import api, { favoriteAPI, historyAPI } from '@/api'

export default {
  name: 'SpotDetail',
  components: { ArrowLeft, Location, Star, Link, MapLocation, StarFilled, Pointer, TrendCharts },
  setup() {
    const route = useRoute()
    const router = useRouter()
    const loading = ref(true)
    const spot = ref(null)
    const defaultImage = 'https://picsum.photos/800/400?random=1'
    const isFavorited = ref(false)
    const isLiked = ref(false)

    const fetchSpotDetail = async () => {
      loading.value = true
      try {
        // 使用 poiId 查询景点
        const result = await api.get(`/scenic-spots/poi/${route.params.id}`)
        if (result.code === 200) {
          spot.value = result.data
          checkFavoriteStatus()
          // 添加历史记录
          addHistoryRecord()
        }
      } catch (error) {
        console.error('获取景点详情失败:', error)
      } finally {
        loading.value = false
      }
    }

    // 添加历史记录
    const addHistoryRecord = async () => {
      const user = getUser()
      if (!user.id) return // 未登录不记录
      try {
        await historyAPI.addHistory(route.params.id, 'view')
      } catch (error) {
        console.error('添加历史记录失败:', error)
      }
    }

    const getUser = () => {
      const userStr = localStorage.getItem('user') || '{}'
      const user = JSON.parse(userStr)
      // 支持 userId 或 id 两种字段名
      return {
        id: user.userId || user.id,
        username: user.username,
        role: user.role,
        avatar: user.avatar
      }
    }

    const checkFavoriteStatus = async () => {
      const user = getUser()
      if (!user.id) {
        // 未登录时检查localStorage
        const favorites = JSON.parse(localStorage.getItem('favorites') || '[]')
        isFavorited.value = favorites.includes(spot.value.poiId)
        return
      }
      // 登录用户检查后端
      try {
        const result = await favoriteAPI.checkFavorite(spot.value.poiId)
        isFavorited.value = result.data === true
      } catch (error) {
        console.error('检查收藏状态失败:', error)
      }
    }

    const toggleFavorite = async () => {
      const user = getUser()

      if (!user.id) {
        // 未登录，使用localStorage
        const favorites = JSON.parse(localStorage.getItem('favorites') || '[]')
        const index = favorites.indexOf(spot.value.poiId)
        if (index > -1) {
          favorites.splice(index, 1)
          isFavorited.value = false
          ElMessage.success('取消收藏成功')
        } else {
          favorites.push(spot.value.poiId)
          isFavorited.value = true
          ElMessage.success('收藏成功')
        }
        localStorage.setItem('favorites', JSON.stringify(favorites))
        return
      }

      // 登录用户，调用后端API
      try {
        console.log('调用后端API收藏，poiId:', spot.value.poiId)
        if (isFavorited.value) {
          await favoriteAPI.removeFavorite(spot.value.poiId)
          isFavorited.value = false
          ElMessage.success('取消收藏成功')
        } else {
          await favoriteAPI.addFavorite(spot.value.poiId)
          isFavorited.value = true
          ElMessage.success('收藏成功')
        }
      } catch (error) {
        console.error('操作失败:', error)
        // 显示具体错误信息
        const errorMsg = error.response?.data?.message || error.message || '操作失败，请稍后重试'
        ElMessage.error(errorMsg)
      }
    }

    const toggleLike = () => {
      isLiked.value = !isLiked.value
    }

    const handleImageError = (e) => {
      e.target.src = defaultImage
    }

    const parseTags = (tags) => {
      if (!tags) return []
      return tags.split(',').map(t => t.trim()).filter(t => t)
    }

    const goToAnalysis = () => {
      router.push({
        path: '/analysis',
        query: { spotId: spot.value.id, spotName: spot.value.name }
      })
    }

    const openBaiduMap = () => {
      const lat = spot.value.latitude
      const lng = spot.value.longitude
      const name = encodeURIComponent(spot.value.name)
      const url = `https://api.map.baidu.com/marker?location=${lat},${lng}&title=${name}&content=${name}&output=html&src=webapp.baidu.com`
      window.open(url, '_blank')
    }

    const openCtrip = () => {
      if (spot.value.poiId) {
        const cityPy = spot.value.city ? getCityPinyin(spot.value.city) : 'china'
        const url = `https://you.ctrip.com/sight/${cityPy}1/${spot.value.poiId}.html`
        window.open(url, '_blank')
      }
    }

    const getCityPinyin = (city) => {
      const cityMap = {
        '北京': 'beijing', '上海': 'shanghai', '广州': 'guangzhou', '深圳': 'shenzhen',
        '杭州': 'hangzhou', '成都': 'chengdu', '重庆': 'chongqing', '西安': 'xian',
        '南京': 'nanjing', '苏州': 'suzhou', '武汉': 'wuhan', '长沙': 'changsha',
        '天津': 'tianjin', '昆明': 'kunming', '青岛': 'qingdao', '大连': 'dalian',
        '厦门': 'xiamen', '珠海': 'zhuhai', '三亚': 'sanya', '海口': 'haikou',
        '乌鲁木齐': 'wulumuqi', '福州': 'fuzhou', '泉州': 'quanzhou', '宁波': 'ningbo',
        '温州': 'wenzhou', '无锡': 'wuxi', '常州': 'changzhou', '南通': 'nantong',
        '徐州': 'xuzhou', '扬州': 'yangzhou', '桂林': 'guilin', '丽江': 'lijiang',
        '大理': 'dali', '西双版纳': 'xishuangbanna', '黄山': 'huangshan', '泰山': 'taishan',
        '洛阳': 'luoyang', '开封': 'kaifeng', '少林寺': 'shaolinsi'
      }
      return cityMap[city] || 'china'
    }

    onMounted(() => {
      // 跳转到页面顶部
      window.scrollTo(0, 0)
      fetchSpotDetail()
    })

    return {
      ArrowLeft,
      Location,
      Star,
      Link,
      MapLocation,
      StarFilled,
      Pointer,
      TrendCharts,
      loading,
      spot,
      defaultImage,
      isFavorited,
      isLiked,
      handleImageError,
      parseTags,
      goToAnalysis,
      openBaiduMap,
      openCtrip,
      getCityPinyin,
      toggleFavorite,
      toggleLike
    }
  }
}
</script>

<style scoped>
.spot-detail-page {
  padding: 24px;
  min-height: calc(100vh - 64px);
  background-color: #f8fafc;
}

.loading {
  padding: 40px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
}

/* 现代化 Hero 卡片 */
.spot-hero-card {
  display: flex;
  background: white;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05);
  margin-bottom: 24px;
}

.hero-image-wrapper {
  width: 450px;
  height: 340px; /* 稍微增加高度以适应分层按钮 */
  flex-shrink: 0;
  position: relative;
  overflow: hidden;
}

.hero-image-wrapper img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.5s ease;
}

.hero-image-wrapper:hover img {
  transform: scale(1.05);
}

.image-actions {
  position: absolute;
  top: 16px;
  left: 16px;
  z-index: 10;
}

.hero-info {
  padding: 32px;
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.title-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 20px;
}

.title-row h1 {
  margin: 0;
  font-size: 32px;
  font-weight: 700;
  color: #1e293b;
  line-height: 1.2;
}

.tags-row {
  margin: 20px 0;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.location-text {
  color: #64748b;
  font-size: 15px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

/* 分层的底部操作区样式 */
.bottom-actions-container {
  display: flex;
  flex-direction: column;
  gap: 16px; /* 控制上下两层的间距 */
  margin-top: 20px;
}

.external-links {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.external-links .el-button {
  border-radius: 8px;
  font-weight: 500;
}

.analysis-action {
  width: 100%;
}

.analysis-btn {
  border-radius: 8px;
  font-weight: 600;
  letter-spacing: 0.5px;
  width: 100%; /* 或者设定一个固定最大宽度如 max-width: 300px; */
  max-width: 320px; /* 避免在超宽屏幕上拉伸过长，保持精致感 */
  box-shadow: 0 4px 14px 0 rgba(230, 162, 60, 0.3); /* 添加一点主题色的光晕发光效果 */
  transition: all 0.3s;
}

.analysis-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px 0 rgba(230, 162, 60, 0.4);
}

/* 底部卡片通用样式 */
.info-card, .intro-card, .location-card, .tags-card {
  margin-bottom: 24px;
  border-radius: 12px;
  border: none;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.02);
}

.card-header {
  font-weight: 600;
  font-size: 16px;
  color: #334155;
}

.introduction {
  color: #475569;
  line-height: 1.8;
  font-size: 15px;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

/* 响应式适配 */
@media (max-width: 992px) {
  .spot-hero-card {
    flex-direction: column;
  }
  .hero-image-wrapper {
    width: 100%;
    height: 280px;
  }
  .title-row {
    flex-direction: column;
    gap: 16px;
  }
  .hero-info {
    padding: 24px;
  }
  .analysis-btn {
    max-width: 100%; /* 手机端让分析按钮占满宽度 */
  }
}
</style>