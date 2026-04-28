<template>
  <div class="home-container">
    <div class="hero-section">
      <el-carousel height="90vh" direction="horizontal" :interval="3000">
        <el-carousel-item v-for="(item, index) in heroImages" :key="index">
          <div class="carousel-item-wrapper" :style="{ backgroundImage: `url(${item.url})` }">
            <div class="overlay">
              <h1 class="hero-title">{{ item.title }}</h1>
              <p class="hero-subtitle">{{ item.subtitle }}</p>
              <div class="scroll-hint" @click="scrollToDashboard">
                <i class="el-icon-arrow-down"></i>
                <span>探索数据</span>
              </div>
            </div>
          </div>
        </el-carousel-item>
      </el-carousel>
    </div>

    <div id="dashboard" class="dashboard-section">
      <el-row :gutter="20" class="stats-row" id="stats-cards" style="scroll-margin-top: 80px;">
        <el-col :span="6" v-for="(card, index) in statsCards" :key="index">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon-box" :style="{ color: card.color, background: card.lightColor }">
                <i :class="card.icon"></i>
              </div>
              <div class="stat-info">
                <div class="stat-label">{{ card.label }}</div>
                <div class="stat-value">{{ card.value }}</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <el-row :gutter="20" class="main-charts-row">
        <el-col :span="16">
          <el-card shadow="never" class="chart-card map-card">
            <div slot="header" class="card-header">
              <span class="title">景点分布地图</span>
              <div class="controls">
                <el-select v-model="selectedCity" placeholder="选择城市" size="small" @change="handleCityChange" clearable>
                  <el-option v-for="city in cities" :key="city" :label="city" :value="city"></el-option>
                </el-select>
                
              </div>
            </div>
            <div ref="mapChartRef" class="map-container"></div>
          </el-card>
        </el-col>
        
        <el-col :span="8">
          <div class="right-column" ref="rightColumnRef">
            <el-card shadow="never" class="chart-card side-card">
              <div slot="header" class="card-header">
                <span class="title">热门景点排行</span>
                <div class="controls">
                  <el-select v-model="sortType" size="small" @change="initTopSpotsChart">
                    <el-option label="按评分" value="rating" />
                    <el-option label="按热度" value="count" />
                  </el-select>
                </div>
              </div>
              <div ref="topSpotsChartRef" class="side-chart-container"></div>
            </el-card>
            <el-card shadow="never" class="chart-card side-card">
              <div slot="header"><span>旅游印象词云</span></div>
              <div ref="wordCloudRef" class="side-chart-container"></div>
            </el-card>
          </div>
        </el-col>
      </el-row>

      <el-row :gutter="20" class="sub-charts-row">
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <div slot="header"><span>消费价格分布</span></div>
            <div ref="priceChartRef" class="sub-chart-container"></div>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <div slot="header"><span>游客评分分布</span></div>
            <div ref="ratingChartRef" class="sub-chart-container"></div>
          </el-card>
        </el-col>
      </el-row>
    </div>
    <el-drawer
      v-model="drawerVisible"
      direction="rtl"
      size="500px"
      :with-header="false"
    >
      <div v-if="currentSpot" class="spot-drawer-content">
        <div class="drawer-header" :style="{ backgroundImage: `url(${currentSpot.image})` }">
          <div class="header-overlay">
            <h2 class="spot-name">{{ currentSpot.name }}</h2>
            <div class="spot-meta">
              <span class="meta-item"><i class="el-icon-star-on" style="color: #fac858"></i> {{ currentSpot.rating || '暂无评分' }}</span>
              <span class="meta-item"><i class="el-icon-wallet"></i> ¥{{ currentSpot.price || '免费' }}</span>
              <span class="meta-item"><i class="el-icon-location-information"></i> {{ currentSpot.city }}</span>
            </div>
          </div>
        </div>

        <div class="drawer-body">
          <div class="introduction-box">
            <div class="box-title"><i class="el-icon-document"></i> 景点介绍</div>
            <p class="introduction-text">{{ currentSpot.introduction || '暂无介绍' }}</p>
          </div>

          <div class="opening-hours-box">
            <div class="box-title"><i class="el-icon-clock"></i> 开放时间</div>
            <p class="opening-hours-text">{{ currentSpot.openingHours || '暂无数据' }}</p>
          </div>

          <div class="action-buttons-section">
            <div class="section-title">跳转</div>
            <div class="buttons-box">
              <el-button type="primary" icon="el-icon-view" class="detail-btn" @click="goToSpotDetail">
                查看详细页
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script>
import * as echarts from 'echarts'
import 'echarts-wordcloud'
import axios from 'axios'

export default {
  name: 'Home',
  data() {
    return {
      // 预设的高清旅游大图
      heroImages: [
        { url: 'https://images.unsplash.com/photo-1508804185872-d7badad00f7d?q=80&w=2070', title: '发现中国之美', subtitle: '基于大数据深度洞察全国 2000+ 热门旅游景点' },
        { url: 'https://images.unsplash.com/photo-1547981609-4b6bfe67ca0b?q=80&w=2070', title: '智能行程规划', subtitle: '结合情感分析与用户画像，打造沉浸式旅行体验' }
      ],
      spots: [],
      filteredSpots: [],
      selectedCity: '',
      cities: [],
      statsCards: [
        { label: '景点总数', value: '0', icon: 'el-icon-location-outline', color: '#409EFF', lightColor: '#ecf5ff' },
        { label: '平均评分', value: '0.0', icon: 'el-icon-star-off', color: '#F56C6C', lightColor: '#fef0f0' },
        { label: '门票均价', value: '¥0', icon: 'el-icon-wallet', color: '#67C23A', lightColor: '#f0f9eb' },
        { label: '评论总数', value: '0', icon: 'el-icon-chat-dot-round', color: '#E6A23C', lightColor: '#fdf6ec' }
      ],
      // 实际评论总数（从comments表真实计数）
      totalActualComments: 0,
      // 排序方式
      sortType: 'rating', // rating: 按评分, count: 按热度
      // 图表实例
      mapChart: null,
      topSpotsChart: null,
      wordCloudChart: null,
      priceChart: null,
      ratingChart: null,
      // 新增：抽屉控制变量
      drawerVisible: false,
      currentSpot: null
    }
  },
  mounted() {
    this.fetchData()
    this._alignObserver = new ResizeObserver(() => {
      this.alignRightColumn()
    })
    this._alignObserving = false
  },
  beforeDestroy() {
    this._alignObserver?.disconnect()
  },
  methods: {
    scrollToDashboard() {
      document.getElementById('stats-cards').scrollIntoView({ behavior: 'smooth' })
    },
    
    resetMap() {
      this.selectedCity = ''
      this.handleCityChange()
    },
    
    async fetchData() {
      try {
        // 使用 /all 接口获取所有景点数据
        const [spotsRes, commentCountRes] = await Promise.all([
          axios.get('/api/scenic-spots/all'),
          axios.get('/api/analysis/comment-count').catch(() => ({ data: { data: 0 } }))
        ])
        this.spots = spotsRes.data.data || []
        this.filteredSpots = this.spots
        this.cities = [...new Set(this.spots.map(s => s.city))]
        this.totalActualComments = commentCountRes.data.data || 0
        this.updateStats()

        this.$nextTick(() => {
          this.initCharts()
          this.$nextTick(() => this.alignRightColumn())
        })
      } catch (error) {
        console.error('获取景点数据失败:', error)
        this.useMockData()
      }
    },

    useMockData() {
      this.spots = [
        { name: '故宫博物院', city: '北京', province: '北京', rating: 4.9, price: 60, latitude: 39.9163, longitude: 116.3971, tags: '历史,文化,必去' },
        { name: '东方明珠', city: '上海', province: '上海', rating: 4.6, price: 199, latitude: 31.2396, longitude: 121.4997, tags: '现代,地标,夜景' },
        { name: '广州塔', city: '广州', province: '广东', rating: 4.5, price: 150, latitude: 23.1064, longitude: 113.3244, tags: '地标,高空' }
      ]
      this.filteredSpots = this.spots
      this.cities = [...new Set(this.spots.map(s => s.city))]
      this.updateStats()
      this.$nextTick(() => {
        this.initCharts()
        this.$nextTick(() => this.alignRightColumn())
      })
    },

    updateStats() {
      const data = this.filteredSpots
      this.statsCards[0].value = data.length.toLocaleString()
      if (data.length > 0) {
        const avgRating = data.reduce((s, i) => s + (parseFloat(i.rating) || 0), 0) / data.length
        const avgPrice = data.reduce((s, i) => s + (parseFloat(i.price) || 0), 0) / data.length
        this.statsCards[1].value = avgRating.toFixed(1)
        this.statsCards[2].value = '¥' + Math.round(avgPrice)

        // 使用实际评论总数（从comments表真实计数）
        this.statsCards[3].value = this.totalActualComments.toLocaleString()
      } else {
        this.statsCards[1].value = '0.0'
        this.statsCards[2].value = '¥0'
        this.statsCards[3].value = '0'
      }
    },

    initCharts() {
      // 保证 mapChart 实例存在
      if (!this.mapChart && this.$refs.mapChartRef) {
        this.mapChart = echarts.init(this.$refs.mapChartRef)
        // 绑定点击事件，实现下钻
        // 绑定点击事件，实现下钻与抽屉
        this.mapChart.on('click', (params) => {
          if (params.componentType === 'series') {
            // 情况 A：如果在全国地图，点击的是城市散点 -> 下钻城市
            if (!this.selectedCity) {
              const city = params.data?.city || params.data?.name
              if (city) {
                this.selectedCity = city
                this.handleCityChange()
              }
            } 
            // 情况 B：如果在城市地图，点击的是景点散点 -> 打开详情抽屉
            else {
              this.openSpotDrawer(params.data)
            }
          }

          // 点击 geo 区域（省份底图）
          if (params.componentType === 'geo' && !this.selectedCity) {
            const city = params.name
            this.selectedCity = city
            this.handleCityChange()
          }
        })
        window.addEventListener('resize', () => this.mapChart.resize())
      }

      // 如果有选中的城市，渲染城市地图，否则渲染全国地图
      if (this.selectedCity) {
        this.loadAndRenderMap(this.selectedCity, `${this.selectedCity}景点分布`)
      } else {
        this.loadAndRenderMap('china', '全国景点分布')
      }

      this.initTopSpotsChart()
      this.initWordCloud()
      this.initPriceChart()
      this.initRatingChart()
    },

    handleCityChange() {
      if (this.selectedCity) {
        this.filteredSpots = this.spots.filter(spot => spot.city === this.selectedCity)
      } else {
        this.filteredSpots = this.spots
      }
      this.updateStats()

      // 只更新地图和热门景点图表，不重新初始化词云
      this.loadAndRenderMap(this.selectedCity ? this.selectedCity : 'china',
                           this.selectedCity ? `${this.selectedCity}景点分布` : '全国景点分布')
      this.initTopSpotsChart()
      this.initPriceChart()
      this.initRatingChart()

      // 单独更新词云
      this.updateWordCloudByCity()
    },

    // 根据城市更新词云
    updateWordCloudByCity() {
      if (!this.$refs.wordCloudRef) return

      // 确保图表实例存在
      if (!this.wordCloudChart) {
        this.wordCloudChart = echarts.init(this.$refs.wordCloudRef)
        window.addEventListener('resize', () => this.wordCloudChart && this.wordCloudChart.resize())
      }

      if (this.selectedCity) {
        // 获取该城市的关键词 - 使用encodeURIComponent处理中文
        const cityParam = encodeURIComponent(this.selectedCity)
        console.log('=== 请求城市关键词:', this.selectedCity, '->', cityParam)
        axios.get(`/api/analysis/keywords/city/${cityParam}`)
          .then(res => {
            console.log('=== 城市关键词响应:', res.data)
            if (res.data && res.data.code === 200 && res.data.data) {
              const wordCloudData = res.data.data.slice(0, 100)
              console.log('=== 词云数据条数:', wordCloudData.length)
              this.renderWordCloudChart(this.wordCloudChart, wordCloudData)
            } else {
              console.log('=== 城市关键词返回空，回退到本地tags')
              this.renderWordCloudFromTags(this.wordCloudChart)
            }
          })
          .catch(err => {
            console.error('=== 获取城市关键词失败:', err)
            this.renderWordCloudFromTags(this.wordCloudChart)
          })
      } else {
        // 切换回全国时，获取整体关键词
        this.initWordCloud()
      }
    },

    // 新增：打开景点详情抽屉
    openSpotDrawer(spotData) {
      // 1. 从完整数据源中捞取这个景点的全部信息（因为地图散点 data 里只有简化的经纬度和评分）
      const fullSpotInfo = this.filteredSpots.find(s => s.name === spotData.name) || spotData;

      // 2. 提取标签，用于后续模拟 AI 分析
      const tagsStr = fullSpotInfo.tags || '风景,打卡';
      const firstTag = tagsStr.split(/[,，、]/)[0];

      // 3. 构造当前选中景点的数据对象
      this.currentSpot = {
        ...fullSpotInfo,
        // 映射图片URL字段：后端返回imageUrl，前端使用image
        image: fullSpotInfo.imageUrl || `https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?q=80&w=600&auto=format&fit=crop`,
        // 使用景点介绍，如果没有则生成默认介绍
        introduction: fullSpotInfo.introduction || `${fullSpotInfo.name}位于${fullSpotInfo.city}，是一个备受游客喜爱的景点。总体评分高达 ${fullSpotInfo.rating || 4.5} 分，以【${firstTag}】为特色，适合各类游客游览。`,
        // 确保开放时间字段正确
        openingHours: fullSpotInfo.openingHours || '暂无数据'
      };

      // 4. 唤起抽屉
      this.drawerVisible = true;
    },

    // 核心新增：动态加载 GeoJSON 并渲染地图
    async loadAndRenderMap(mapName, titleText) {
      if (!this.mapChart) return

      try {
        // 先检查 ECharts 是否已经注册过这个地图，避免重复请求
        if (!echarts.getMap(mapName)) {
          // 根据地图名称构建正确的URL路径
          // china.json 在根目录，城市地图在 city-map 目录下
          const mapUrl = mapName === 'china'
            ? `/china.json`
            : `/city-map/${mapName}.json`

          const res = await axios.get(mapUrl)
          echarts.registerMap(mapName, res.data)
        }

        // 准备数据：全国地图显示城市，城市地图显示景点
        let seriesData = []
        let tooltipFormatter = null
        let symbolSizeFunc = null

        if (mapName === 'china') {
          // 全国地图：按城市聚合数据
          const cityData = {}
          this.filteredSpots.forEach(spot => {
            const city = spot.city
            if (!city) return

            if (!cityData[city]) {
              cityData[city] = {
                name: city,
                count: 0,
                totalLng: 0,
                totalLat: 0,
                totalRating: 0
              }
            }
            cityData[city].count++
            cityData[city].totalLng += parseFloat(spot.longitude) || 0
            cityData[city].totalLat += parseFloat(spot.latitude) || 0
            cityData[city].totalRating += parseFloat(spot.rating) || 0
          })

          // 转换为散点数据
          seriesData = Object.values(cityData).map(city => ({
            name: city.name,
            city: city.name,
            value: [
              city.totalLng / city.count, // 平均经度
              city.totalLat / city.count, // 平均纬度
              city.count // 使用景点数量作为第三个值
            ],
            count: city.count,
            avgRating: city.totalRating / city.count
          }))

          tooltipFormatter = function(params) {
            return `<b>${params.data.name}</b><br/>
                    景点数量: ${params.data.count} 个<br/>
                    平均评分: ${params.data.avgRating?.toFixed(1) || 'N/A'} ⭐`
          }

          symbolSizeFunc = function(val) {
            // 根据景点数量决定点的大小，数量越多点越大
            const count = val[2]
            return Math.min(Math.max(count * 2, 8), 30)
          }

        } else {
          // 城市地图：显示景点散点
          seriesData = this.filteredSpots.map(spot => ({
            name: spot.name,
            value: [spot.longitude, spot.latitude, spot.rating || 0],
            rating: spot.rating,
            price: spot.price,
            city: spot.city
          }))

          tooltipFormatter = function(params) {
            return `<b>${params.data.name}</b><br/>
                    评分: ${params.data.rating || 'N/A'} ⭐<br/>
                    价格: ¥${params.data.price || '免费'}`
          }

          symbolSizeFunc = function(val) {
            // 根据评分决定点的大小，评分越高点越大，保底大小 6
            return Math.max((val[2] / 5) * 15, 6)
          }
        }

        const option = {
          backgroundColor: '#fff',
          title: {
            text: titleText,
            left: 'center',
            textStyle: { color: '#333' }
          },
          tooltip: {
            trigger: 'item',
            formatter: tooltipFormatter
          },
          visualMap: {
            min: 0,
            max: mapName === 'china'
              ? Math.max(...seriesData.map(d => d.value[2]), 1)
              : 5,
            left: 'left',
            bottom: '20',
            text: mapName === 'china' ? ['景点多', '景点少'] : ['高分', '低分'],
            calculable: true,
            inRange: {
              color: ['#e0f3f8', '#abd9e9', '#74add1', '#4575b4', '#313695']
            }
          },
          geo: {
            map: mapName,
            roam: true, // 允许鼠标缩放和平移
            zoom: 1.2,
            itemStyle: {
              areaColor: '#f0f2f5',
              borderColor: '#bacede',
              borderWidth: 1
            },
            emphasis: {
              itemStyle: {
                areaColor: '#d6e4f0'
              },
              label: { show: false }
            }
          },
          series: [{
            type: 'scatter',
            coordinateSystem: 'geo', // 从 bmap 改为 geo
            data: seriesData,
            symbolSize: symbolSizeFunc,
            itemStyle: {
              color: '#dd6b66',
              shadowBlur: 10,
              shadowColor: 'rgba(0, 0, 0, 0.2)'
            }
          }]
        }

        // true 表示不合并之前的配置，彻底重绘（防止下钻时残留数据）
        this.mapChart.setOption(option, true)

      } catch (error) {
        const mapUrl = mapName === 'china'
          ? `/china.json`
          : `/city-map/${mapName}.json`
        console.error(`无法加载地图文件: ${mapUrl}`, error)
        this.$message && this.$message.error(`缺少 ${mapName} 的地图数据文件，请检查 ${mapUrl} 是否存在`)
      }
    },

    // ======== 下面四个图表方法保持你原有的逻辑即可 ========
    initTopSpotsChart() {
      if (!this.$refs.topSpotsChartRef || this.filteredSpots.length === 0) return

      // 初始化或获取图表实例
      let chart = this.topSpotsChart
      if (!chart) {
        chart = echarts.init(this.$refs.topSpotsChartRef)
        this.topSpotsChart = chart
        window.addEventListener('resize', () => chart.resize())
      }

      // 根据排序方式排序取前10
      const topSpots = [...this.filteredSpots]
        .sort((a, b) => {
          if (this.sortType === 'rating') {
            return (parseFloat(b.rating) || 0) - (parseFloat(a.rating) || 0)
          } else {
            // 按热度（评论数）排序
            const countA = parseFloat(b.reviewCount) || 0
            const countB = parseFloat(a.reviewCount) || 0
            return countA - countB
          }
        })
        .slice(0, 10)
        .reverse()

      // 根据排序类型设置图表参数
      const isRatingSort = this.sortType === 'rating'
      const seriesName = isRatingSort ? '评分' : '热度'
      const seriesData = topSpots.map(spot =>
        isRatingSort ? (parseFloat(spot.rating) || 0) : (parseFloat(spot.reviewCount) || 0)
      )

      const option = {
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'shadow'
          },
          formatter: function(params) {
            if (!params || !params[0]) return ''
            const spot = topSpots[params[0].dataIndex]
            if (!spot) return ''
            const ratingInfo = `评分: ${spot.rating || 'N/A'}<br/>`
            const countInfo = `评论数: ${spot.reviewCount || '0'}<br/>`
            const priceInfo = `价格: ¥${spot.price || '免费'}<br/>`
            const cityInfo = `城市: ${spot.city}`

            return `<b>${spot.name}</b><br/>
                    ${isRatingSort ? ratingInfo : countInfo}
                    ${priceInfo}
                    ${cityInfo}`
          }
        },
        grid: {
          left: '1%',
          right: '6%',
          bottom: '0%',
          top: '10%',
          containLabel: true
        },
        xAxis: {
          type: 'value',
          show: false
        },
        yAxis: {
          type: 'category',
          data: topSpots.map(spot =>
            spot.name.length > 10 ? spot.name.substring(0, 10) + '...' : spot.name
          )
        },
        series: [{
          name: seriesName,
          type: 'bar',
          data: seriesData,
          itemStyle: {
            color: isRatingSort ? '#5470c6' : '#91cc75'
          },
          label: {
            show: true,
            position: 'right',
            formatter: function(params) {
              return isRatingSort ? `${params.value.toFixed(1)}` : `${params.value} 条`
            }
          }
        }]
      }

      chart.setOption(option, true)
    },
    initWordCloud() {
      if (!this.$refs.wordCloudRef) return

      // 初始化或获取图表实例
      let chart = this.wordCloudChart
      if (!chart) {
        chart = echarts.init(this.$refs.wordCloudRef)
        this.wordCloudChart = chart
        window.addEventListener('resize', () => chart.resize())
      }

      // 调用后端API获取真实评论关键词数据
      axios.get('/api/analysis/keywords')
        .then(res => {
          if (res.data && res.data.code === 200 && res.data.data) {
            // 使用后端返回的真实评论关键词
            const wordCloudData = res.data.data.slice(0, 100)
            this.renderWordCloudChart(chart, wordCloudData)
          } else {
            // 如果API失败，回退到本地tags
            this.renderWordCloudFromTags(chart)
          }
        })
        .catch(err => {
          console.error('获取关键词失败:', err)
          this.renderWordCloudFromTags(chart)
        })
    },

    // 使用本地tags渲染词云（备用方案）
    renderWordCloudFromTags(chart) {
      if (this.filteredSpots.length === 0) return

      const wordMap = {}
      this.filteredSpots.forEach(spot => {
        if (spot.tags && spot.tags.trim()) {
          spot.tags.split(/[,，、]/).forEach(tag => {
            const cleanedTag = tag.trim()
            if (cleanedTag && cleanedTag.length > 1) {
              wordMap[cleanedTag] = (wordMap[cleanedTag] || 0) + 1
            }
          })
        }
      })

      if (Object.keys(wordMap).length === 0) {
        const commonWords = ['公园', '景区', '景点', '旅游', '度假', '风景', '自然', '文化', '历史', '生态']
        this.filteredSpots.forEach(spot => {
          if (spot.name) {
            commonWords.forEach(word => {
              if (spot.name.includes(word)) {
                wordMap[word] = (wordMap[word] || 0) + 1
              }
            })
          }
        })
      }

      const wordCloudData = Object.entries(wordMap)
        .map(([name, value]) => ({ name, value }))
        .sort((a, b) => {
          if (b.value !== a.value) return b.value - a.value
          return a.name.localeCompare(b.name)
        })
        .slice(0, 100)

      this.renderWordCloudChart(chart, wordCloudData)
    },

    // 渲染词云图表
    renderWordCloudChart(chart, wordCloudData) {
      const option = {
        tooltip: {
          show: true,
          formatter: function(params) {
            if (!params || !params.data) return ''
            return `<b>${params.data.name}</b><br/>出现次数: ${params.data.value}`
          }
        },
        series: [{
          type: 'wordCloud',
          shape: 'circle',
          left: 'center',
          top: 'center',
          width: '100%',
          height: '100%',
          sizeRange: [12, 60],
          rotationRange: [0, 0],
          rotationStep: 45,
          gridSize: 8,
          randomSeed: 42,
          drawOutOfBound: false,
          layoutAnimation: false,
          textStyle: {
            fontFamily: 'sans-serif',
            fontWeight: 'bold',
            color: function(params) {
              const colors = [
                '#5470c6', '#91cc75', '#fac858',
                '#ee6666', '#73c0de', '#3ba272'
              ]
              let hash = 0
              for (let i = 0; i < params.name.length; i++) {
                hash += params.name.charCodeAt(i)
              }
              return colors[hash % colors.length]
            }
          },
          emphasis: {
            focus: 'self',
            textStyle: {
              shadowBlur: 10,
              shadowColor: '#333'
            }
          },
          data: wordCloudData
        }]
      }

      chart.setOption(option, true)
    },
    initPriceChart() {
      if (!this.$refs.priceChartRef || this.filteredSpots.length === 0) return

      // 初始化或获取图表实例
      let chart = this.priceChart
      if (!chart) {
        chart = echarts.init(this.$refs.priceChartRef)
        this.priceChart = chart
        window.addEventListener('resize', () => chart.resize())
      }

      // 提取价格数据
      const prices = this.filteredSpots
        .map(spot => parseFloat(spot.price) || 0)
        .filter(price => price >= 0)

      if (prices.length === 0) {
        chart.clear()
        return
      }

      // 价格分段（根据实际数据动态调整）
      const maxPrice = Math.max(...prices)
      let bins = []
      let binLabels = []

      if (maxPrice <= 100) {
        // 低价区间
        bins = [0, 20, 40, 60, 80, 100]
        binLabels = ['0-20', '20-40', '40-60', '60-80', '80-100']
      } else if (maxPrice <= 500) {
        // 中等价格
        bins = [0, 50, 100, 200, 300, 500]
        binLabels = ['0-50', '50-100', '100-200', '200-300', '300-500']
      } else {
        // 高价区间
        bins = [0, 100, 200, 500, 1000, 2000, 5000]
        binLabels = ['0-100', '100-200', '200-500', '500-1000', '1000-2000', '2000-5000']
      }

      // 计算每个区间的景点数量
      const histData = new Array(bins.length - 1).fill(0)
      let freeCount = 0

      prices.forEach(price => {
        if (price === 0) {
          freeCount++
          return
        }
        for (let i = 0; i < bins.length - 1; i++) {
          if (price >= bins[i] && price < bins[i+1]) {
            histData[i]++
            break
          }
        }
        if (price >= bins[bins.length - 1]) {
          histData[bins.length - 2]++
        }
      })

      // 如果有免费景点，添加到标签和数据
      let finalLabels = binLabels
      let finalData = histData
      if (freeCount > 0) {
        finalLabels = ['免费', ...binLabels]
        finalData = [freeCount, ...histData]
      }

      const option = {
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'shadow'
          },
          formatter: function(params) {
            const index = params[0].dataIndex
            const count = params[0].value
            const label = finalLabels[index]
            const percentage = ((count / prices.length) * 100).toFixed(1)
            return `<b>${label}元</b><br/>
                    景点数量: ${count}<br/>
                    占比: ${percentage}%`
          }
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '3%',
          top: '10%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: finalLabels,
          axisLabel: {
            rotate: 45
          }
        },
        yAxis: {
          type: 'value',
          name: '景点数量'
        },
        series: [{
          name: '价格分布',
          type: 'bar',
          data: finalData,
          itemStyle: {
            color: '#91cc75'
          },
          label: {
            show: true,
            position: 'top',
            formatter: function(params) {
              const percentage = ((params.value / prices.length) * 100).toFixed(1)
              return params.value > 0 ? `${params.value}\n(${percentage}%)` : ''
            }
          }
        }]
      }

      chart.setOption(option, true)
    },
    initRatingChart() {
      if (!this.$refs.ratingChartRef || this.filteredSpots.length === 0) return

      // 初始化或获取图表实例
      let chart = this.ratingChart
      if (!chart) {
        chart = echarts.init(this.$refs.ratingChartRef)
        this.ratingChart = chart
        window.addEventListener('resize', () => chart.resize())
      }

      // 提取评分数据
      const ratings = this.filteredSpots
        .map(spot => parseFloat(spot.rating) || 0)
        .filter(rating => rating >= 0 && rating <= 5)

      if (ratings.length === 0) {
        chart.clear()
        return
      }

      // 评分分段 (0-5分，每0.5分一个区间)
      const bins = []
      const binLabels = []
      for (let i = 0; i <= 10; i++) {
        const start = i * 0.5
        const end = (i + 1) * 0.5
        if (end <= 5.1) {
          bins.push(start)
          binLabels.push(`${start.toFixed(1)}-${end.toFixed(1)}`)
        }
      }

      // 计算每个区间的景点数量
      const histData = new Array(bins.length - 1).fill(0)
      ratings.forEach(rating => {
        for (let i = 0; i < bins.length - 1; i++) {
          if (rating >= bins[i] && rating < bins[i+1]) {
            histData[i]++
            break
          }
        }
        if (rating >= bins[bins.length - 1]) {
          histData[bins.length - 2]++
        }
      })

      // 计算平均评分
      const avgRating = ratings.reduce((sum, r) => sum + r, 0) / ratings.length

      const option = {
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'shadow'
          },
          formatter: function(params) {
            const index = params[0].dataIndex
            const count = params[0].value
            const label = binLabels[index]
            const percentage = ((count / ratings.length) * 100).toFixed(1)
            const range = label.split('-')
            const midRating = (parseFloat(range[0]) + parseFloat(range[1])) / 2
            return `<b>${label} 分</b><br/>
                    景点数量: ${count}<br/>
                    占比: ${percentage}%<br/>
                    区间中值: ${midRating.toFixed(1)} ⭐`
          }
        },
        grid: {
          left: '3%',
          right: '7%',
          bottom: '3%',
          top: '10%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: binLabels,
          axisLabel: {
            rotate: 45
          },
          name: '评分'
        },
        yAxis: {
          type: 'value',
          name: '景点数量'
        },
        series: [{
          name: '评分分布',
          type: 'bar',
          data: histData,
          itemStyle: {
            color: function(params) {
              // 根据评分高低渐变颜色
              const index = params.dataIndex
              const midRating = (bins[index] + bins[index + 1]) / 2
              // 从低分到高分：浅红 -> 浅绿
              const colors = [
                '#ffcccc', '#ff9999', '#ff6666', '#ff9966', '#ffcc66',
                '#ffff66', '#ccff66', '#99ff66', '#66ff66', '#33ff33'
              ]
              const colorIndex = Math.min(Math.floor(midRating), colors.length - 1)
              return colors[colorIndex]
            }
          },
          label: {
            show: true,
            position: 'top',
            formatter: function(params) {
              return params.value > 0 ? params.value : ''
            }
          }
        }],
        
      }

      chart.setOption(option, true)
    },

    // 跳转到景点详情页
    goToSpotDetail() {
      if (this.currentSpot && this.currentSpot.poiId) {
        this.$router.push(`/spots/${this.currentSpot.poiId}`)
      } else {
        this.$message.warning('无法获取景点信息')
      }
      this.drawerVisible = false
    },

    // 让右侧列高度匹配左侧地图卡片
    alignRightColumn() {
      const $rightCol = this.$refs.rightColumnRef
      if (!$rightCol) return
      const $mapCard = document.querySelector('.map-card')
      if (!$mapCard) return
      $rightCol.style.height = $mapCard.offsetHeight + 'px'
      // 对齐后触发右侧图表 resize，使 canvas 适应新尺寸
      requestAnimationFrame(() => {
        this.topSpotsChart?.resize()
        this.wordCloudChart?.resize()
      })
      // 首次对齐后开始监听地图卡片的高度变化
      if (this._alignObserver && !this._alignObserving) {
        this._alignObserver.observe($mapCard)
        this._alignObserving = true
      }
    }
  }
}
</script>

<style scoped>
/* 核心布局 */
.home-container {
  background-color: #f0f2f5;
}

/* Hero Section 样式 */
.hero-section {
  height: 100vh;
  position: relative;
  overflow: hidden;
}

.carousel-item-wrapper {
  height: 100%;
  background-size: cover;
  background-position: center;
}

.overlay {
  height: 100%;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  color: white;
  text-align: center;
}

.hero-title {
  font-size: 56px;
  font-weight: 800;
  letter-spacing: 4px;
  margin-bottom: 20px;
  text-shadow: 0 4px 10px rgba(0,0,0,0.3);
}

.hero-subtitle {
  font-size: 20px;
  opacity: 0.9;
  max-width: 600px;
}

.scroll-hint {
  position: absolute;
  bottom: 60px;
  cursor: pointer;
  animation: bounce 2s infinite;
  display: flex;
  flex-direction: column;
  align-items: center;
  font-size: 14px;
}

@keyframes bounce {
  0%, 20%, 50%, 80%, 100% {transform: translateY(0);}
  40% {transform: translateY(-10px);}
  60% {transform: translateY(-5px);}
}

/* Dashboard 样式 */
.dashboard-section {
  padding: 0 40px 60px;
  max-width: 1400px;
  margin: 0 auto;
}

/* 统计卡片悬浮效果 */
.stats-row {
  margin-top: 30px; /* 向上偏移，产生叠加感 */
  position: relative;
  z-index: 10;
  margin-bottom: 30px;
}

.stat-card {
  border: none;
  border-radius: 12px;
  transition: transform 0.3s;
}

.stat-card:hover {
  transform: translateY(-5px);
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 20px;
}

.stat-icon-box {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 4px;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
}

/* 图表通用样式 */
.chart-card {
  border: none;
  border-radius: 12px;
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header .title {
  font-weight: bold;
  color: #2b3441;
}

.map-container {
  height: 592px;
}

.right-column {
  display: flex;
  flex-direction: column;
}

.right-column .chart-card:last-child {
  margin-bottom: 0;
}

.right-column .side-card {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.right-column .side-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 15px 20px;
  min-height: 0;
}

.right-column .side-chart-container {
  flex: 1;
  min-height: 200px;
  width: 100%;
}

.sub-chart-container {
  height: 300px;
}

/* 修改 Element Card 默认 Padding */
:deep(.el-card__header) {
  padding: 15px 20px;
  border-bottom: 1px solid #f0f2f5;
  font-size: 15px;
  font-weight: 600;
}

/* 轮播图指示器移到探索数据下方 */
:deep(.el-carousel__indicators) {
  bottom: 20px !important;
  top: auto !important;
}

/* 确保轮播图正确显示 */
:deep(.el-carousel) {
  width: 100%;
}

:deep(.el-carousel__container) {
  height: 100%;
}

:deep(.el-carousel__item) {
  width: 100%;
  height: 100%;
}

/* 抽屉重构样式 */
:deep(.el-drawer__body) {
  padding: 0;
  background-color: #f5f7fa;
}

.spot-drawer-content {
  height: 100%;
  display: flex;
  flex-direction: column;
}

/* 顶部背景图 */
.drawer-header {
  height: 240px;
  background-size: cover;
  background-position: center;
  position: relative;
}

.header-overlay {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 30px 20px 20px;
  background: linear-gradient(to top, rgba(0,0,0,0.85) 0%, rgba(0,0,0,0) 100%);
  color: white;
}

.spot-name {
  margin: 0 0 12px 0;
  font-size: 24px;
  font-weight: 600;
  text-shadow: 0 2px 4px rgba(0,0,0,0.5);
}

.spot-meta {
  display: flex;
  gap: 16px;
  font-size: 14px;
  opacity: 0.9;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* 主体内容 */
.drawer-body {
  padding: 24px;
  flex: 1;
  overflow-y: auto;
}

/* 景点介绍框 */
.introduction-box {
  background: white;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
  border-left: 4px solid #409EFF;
}

/* 开放时间框 */
.opening-hours-box {
  background: white;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 24px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
  border-left: 4px solid #67C23A;
}

.box-title {
  font-weight: bold;
  color: #2b3441;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 15px;
}

.box-title i {
  font-size: 18px;
}

.introduction-box .box-title i {
  color: #409EFF;
}

.opening-hours-box .box-title i {
  color: #67C23A;
}

.introduction-text, .opening-hours-text {
  font-size: 14px;
  color: #5c6370;
  line-height: 1.7;
  margin: 0;
  text-align: justify;
}

/* 互动按钮区 */
.action-buttons-section {
  margin-top: 24px;
}

.section-title {
  font-size: 15px;
  font-weight: bold;
  color: #2b3441;
  margin-bottom: 16px;
}

.buttons-box {
  display: flex;
  gap: 16px;
}

.favorite-btn, .like-btn, .detail-btn {
  flex: 1;
  height: 44px;
  font-size: 15px;
  border-radius: 8px;
  border: none;
  transition: all 0.3s;
}

.favorite-btn:hover, .like-btn:hover, .detail-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.favorite-btn {
  background: linear-gradient(135deg, #ffd740, #ffab00);
  color: white;
}

.favorite-btn:hover {
  background: linear-gradient(135deg, #ffc107, #ff9800);
}

.like-btn {
  background: linear-gradient(135deg, #69f0ae, #00c853);
  color: white;
}

.like-btn:hover {
  background: linear-gradient(135deg, #00e676, #00b248);
}

.detail-btn {
  background: linear-gradient(135deg, #409EFF, #337ecc);
  color: white;
  width: 100%;
}

.detail-btn:hover {
  background: linear-gradient(135deg, #66b3ff, #409EFF);
}
</style>