<template>
  <div class="analysis-page">
    <!-- 景点选择器 -->
    <div class="spot-selector">
      <el-select
        v-model="selectedSpotId"
        placeholder="搜索景点名称..."
        filterable
        :filter-method="handleFilter"
        @change="handleSpotChange"
        style="width: 300px"
      >
        <el-option
          v-for="spot in filteredSpots"
          :key="spot.id"
          :label="spot.name"
          :value="spot.id"
        />
      </el-select>
      <span class="current-spot" v-if="currentSpotName">
        当前分析：{{ currentSpotName }}
      </span>
      <!-- 生成深度分析按钮 -->
      <el-button
        v-if="selectedSpotId && basicData"
        type="primary"
        @click="handleGenerateAnalysis"
        :loading="isAnalyzing"
        style="margin-left: auto;"
      >
        {{ hasDeepData ? '重新生成深度分析' : '生成深度分析' }}
      </el-button>
      <el-button
        v-if="hasDeepData && selectedSpotId && basicData"
        type="danger"
        plain
        @click="handleClearCache"
        :loading="isClearingCache"
        style="margin-left: 10px;"
      >
        清除缓存并重新分析
      </el-button>
      <el-tag v-if="isAnalyzing" type="warning" style="margin-left: auto;">
        AI 分析中...
      </el-tag>
    </div>

    <!-- 分析内容 -->
    <div class="analysis-content" v-if="selectedSpotId && basicData">
      <!-- 统计卡片 -->
      <el-row :gutter="20" class="stats-row">
        <el-col :span="6">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon-box" style="color: #409EFF; background: rgba(64, 158, 255, 0.1);">
                <i class="el-icon-chat-line-round"></i>
              </div>
              <div class="stat-info">
                <div class="stat-label">评论总数</div>
                <div class="stat-value">{{ basicData.totalComments || 0 }}</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon-box" style="color: #67C23A; background: rgba(103, 194, 58, 0.1);">
                <i class="el-icon-star-on"></i>
              </div>
              <div class="stat-info">
                <div class="stat-label">平均评分</div>
                <div class="stat-value">{{ basicData.avgRating != null ? basicData.avgRating.toFixed(1) : '-' }}</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon-box" style="color: #E6A23C; background: rgba(230, 162, 60, 0.1);">
                <i class="el-icon-sunny"></i>
              </div>
              <div class="stat-info">
                <div class="stat-label">情感得分</div>
                <div class="stat-value">{{ basicData.avgSentiment != null ? basicData.avgSentiment.toFixed(2) : '-' }}</div>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-content">
              <div class="stat-icon-box" style="color: #F56C6C; background: rgba(245, 108, 108, 0.1);">
                <i class="el-icon-s-good"></i>
              </div>
              <div class="stat-info">
                <div class="stat-label">正面评价</div>
                <div class="stat-value">{{ basicData.positiveRatio ? basicData.positiveRatio.toFixed(1) + '%' : '-' }}</div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 图表区域 -->
      <el-row :gutter="20" class="charts-row">
        <!-- 评分分布 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <div slot="header"><span>评分分布</span></div>
            <div ref="ratingChartRef" class="chart-container"></div>
          </el-card>
        </el-col>
        <!-- 情感分布 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <div slot="header"><span>情感分析分布</span></div>
            <div ref="sentimentChartRef" class="chart-container"></div>
          </el-card>
        </el-col>
      </el-row>

      <el-row :gutter="20" class="charts-row">
        <!-- 评论热力图 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <div class="chart-header">
                <span>评论热力图</span>
                <el-tooltip content="颜色越深表示评论越多，按年-月分布" placement="top">
                  <i class="el-icon-info legend-info"></i>
                </el-tooltip>
              </div>
            </template>
            <div ref="heatmapChartRef" class="chart-container"></div>
          </el-card>
        </el-col>
        <!-- 月度分布 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <div class="chart-header">
                <span>评论月份分布</span>
                <el-select
                  v-model="selectedYear"
                  placeholder="选择年份"
                  clearable
                  size="small"
                  style="width: 100px; margin-left: auto;"
                  @change="handleYearChange"
                >
                  <el-option label="全部年份" value="" />
                  <el-option
                    v-for="year in availableYears"
                    :key="year"
                    :label="year + '年'"
                    :value="year"
                  />
                </el-select>
              </div>
            </template>
            <div ref="monthChartRef" class="chart-container"></div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 关键词词云 -->
      <el-row :gutter="20" class="keywords-row">
        <el-col :span="24">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <div class="chart-header">
                <span>关键词云图</span>
                <el-tooltip content="词汇按出现频次展示，颜色表示情感极性" placement="top">
                  <i class="el-icon-info legend-info"></i>
                </el-tooltip>
              </div>
            </template>
            <div ref="wordcloudChartRef" class="chart-container-wordcloud"></div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 维度评分雷达图 + 用户画像 -->
      <el-row :gutter="20" class="charts-row">
        <!-- 维度评分雷达图 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <div class="chart-header">
                <span>多维度评分</span>
                <el-tooltip content="基于评论内容提取的维度评分（1-5分）" placement="top">
                  <i class="el-icon-info legend-info"></i>
                </el-tooltip>
              </div>
            </template>
            <div ref="radarChartRef" data-chart-type="radar" class="chart-container"></div>
          </el-card>
        </el-col>
        <!-- 用户画像 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <div class="chart-header">
                <span>用户画像</span>
                <el-tooltip content="根据评论内容推断的用户类型" placement="top">
                  <i class="el-icon-info legend-info"></i>
                </el-tooltip>
              </div>
            </template>
            <div ref="personaChartRef" data-chart-type="persona" class="chart-container"></div>
          </el-card>
        </el-col>
      </el-row>

      <!-- 评分情感趋势 + 问题摘要 -->
      <el-row :gutter="20" class="charts-row">
        <!-- 评分情感趋势 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <div class="chart-header">
                <span>评分与情感趋势</span>
                <el-tooltip content="评分(1-5)和情感得分(0-1)随年份的变化趋势" placement="top">
                  <i class="el-icon-info legend-info"></i>
                </el-tooltip>
              </div>
            </template>
            <div ref="trendChartRef" class="chart-container"></div>
          </el-card>
        </el-col>
        <!-- 问题摘要 -->
        <el-col :span="12">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <div class="chart-header">
                <span>问题摘要</span>
                <el-tooltip content="基于负面评论提取的核心问题" placement="top">
                  <i class="el-icon-info legend-info"></i>
                </el-tooltip>
              </div>
            </template>
            <div class="complaint-content" v-if="parsedCoreComplaints && parsedCoreComplaints.length">
              <div v-for="(complaint, index) in parsedCoreComplaints" :key="index" class="complaint-item">
                <i class="el-icon-warning" style="color: #F56C6C; margin-right: 8px;"></i>
                {{ complaint }}
              </div>
            </div>
            <el-empty v-else :description="hasDeepData ? '分析结果：暂无突出问题反馈' : '请点击生成深度分析'" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>

      <!-- 代表性评论 -->
      <el-row :gutter="20" class="charts-row">
        <el-col :span="24">
          <el-card shadow="never" class="chart-card">
            <template #header>
              <div class="chart-header">
                <span>代表性评论</span>
                <el-tooltip content="从评论中提取的代表性引用" placement="top">
                  <i class="el-icon-info legend-info"></i>
                </el-tooltip>
              </div>
            </template>
            <div class="quote-content" v-if="parsedHighlightQuotes && parsedHighlightQuotes.length">
              <div v-for="(quote, index) in parsedHighlightQuotes" :key="index" class="quote-item">
                <i class="el-icon-chat-line-round" style="color: #409EFF; margin-right: 8px;"></i>
                "{{ quote }}"
              </div>
            </div>
            <el-empty v-else :description="hasDeepData ? '分析结果：暂无代表性评论提取' : '请点击生成深度分析'" :image-size="60" />
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 空状态 -->
    <el-empty v-else description="请选择一个景点查看深度分析" />
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted, nextTick, watch, computed } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import 'echarts-wordcloud'
import api, { analysisAPI } from '@/api'

export default {
  name: 'Analysis',
  setup() {
    const route = useRoute()
    const spots = ref([])
    const filteredSpots = ref([])
    const selectedSpotId = ref(null)
    const currentSpotName = ref('')
    const basicData = ref(null)     // 基础数据（立即加载）
    const deepData = ref(null)      // 深度数据（点击按钮加载）
    const hasDeepData = ref(false)  // 是否有深度数据

    const ratingChartRef = ref(null)
    const sentimentChartRef = ref(null)
    const yearChartRef = ref(null)
    const monthChartRef = ref(null)
    const wordcloudChartRef = ref(null)
    const radarChartRef = ref(null)
    const personaChartRef = ref(null)
    const heatmapChartRef = ref(null)
    const trendChartRef = ref(null)

    const selectedYear = ref('')
    const availableYears = ref([])
    const isAnalyzing = ref(false)
    const isClearingCache = ref(false)

    // 图表实例引用
    const ratingChartInstance = ref(null)
    const sentimentChartInstance = ref(null)
    const yearChartInstance = ref(null)
    const monthChartInstance = ref(null)
    const wordcloudChartInstance = ref(null)
    const radarChartInstance = ref(null)
    const personaChartInstance = ref(null)
    const heatmapChartInstance = ref(null)
    const trendChartInstance = ref(null)

    // 解析JSON字段的computed属性
    const parsedCoreComplaints = computed(() => {
      if (!deepData.value) {
        console.log('parsedCoreComplaints: deepData为空')
        return []
      }
      if (!deepData.value.coreComplaints) {
        console.log('parsedCoreComplaints: coreComplaints字段不存在或为空', deepData.value.coreComplaints)
        return []
      }
      console.log('parsedCoreComplaints: 开始解析', {
        rawValue: deepData.value.coreComplaints,
        type: typeof deepData.value.coreComplaints
      })
      try {
        const parsed = typeof deepData.value.coreComplaints === 'string'
          ? JSON.parse(deepData.value.coreComplaints)
          : deepData.value.coreComplaints
        console.log('parsedCoreComplaints: 解析结果', {
          parsed,
          isArray: Array.isArray(parsed),
          length: Array.isArray(parsed) ? parsed.length : 'not array'
        })
        return Array.isArray(parsed) ? parsed : []
      } catch (e) {
        console.error('解析coreComplaints失败:', e, '原始值:', deepData.value.coreComplaints)
        return []
      }
    })

    const parsedHighlightQuotes = computed(() => {
      if (!deepData.value) {
        console.log('parsedHighlightQuotes: deepData为空')
        return []
      }
      if (!deepData.value.highlightQuotes) {
        console.log('parsedHighlightQuotes: highlightQuotes字段不存在或为空', deepData.value.highlightQuotes)
        return []
      }
      console.log('parsedHighlightQuotes: 开始解析', {
        rawValue: deepData.value.highlightQuotes,
        type: typeof deepData.value.highlightQuotes
      })
      try {
        const parsed = typeof deepData.value.highlightQuotes === 'string'
          ? JSON.parse(deepData.value.highlightQuotes)
          : deepData.value.highlightQuotes
        console.log('parsedHighlightQuotes: 解析结果', {
          parsed,
          isArray: Array.isArray(parsed),
          length: Array.isArray(parsed) ? parsed.length : 'not array'
        })
        return Array.isArray(parsed) ? parsed : []
      } catch (e) {
        console.error('解析highlightQuotes失败:', e, '原始值:', deepData.value.highlightQuotes)
        return []
      }
    })

    const parsedPositiveKeywords = computed(() => {
      if (!deepData.value || !deepData.value.positiveKeywords) return []
      try {
        const parsed = typeof deepData.value.positiveKeywords === 'string'
          ? JSON.parse(deepData.value.positiveKeywords)
          : deepData.value.positiveKeywords
        return Array.isArray(parsed) ? parsed : []
      } catch (e) {
        return []
      }
    })

    const parsedNegativeKeywords = computed(() => {
      if (!deepData.value || !deepData.value.negativeKeywords) return []
      try {
        const parsed = typeof deepData.value.negativeKeywords === 'string'
          ? JSON.parse(deepData.value.negativeKeywords)
          : deepData.value.negativeKeywords
        return Array.isArray(parsed) ? parsed : []
      } catch (e) {
        return []
      }
    })

    const fetchSpots = async () => {
      try {
        const res = await api.get('/scenic-spots/all')
        spots.value = res.data || []
        filteredSpots.value = spots.value

        // 检查URL参数
        if (route.query.spotId) {
          selectedSpotId.value = parseInt(route.query.spotId)
          currentSpotName.value = route.query.spotName || ''
        }
      } catch (error) {
        console.error('获取景点列表失败:', error)
      }
    }

    const fetchSpotAnalysis = async (poiId) => {
      try {
        // 1. 先获取基础数据（无需API调用，立即返回）
        const basicRes = await analysisAPI.getSpotBasicStats(poiId)
        console.log('基础数据API响应:', {
          code: basicRes.code,
          message: basicRes.message,
          hasData: !!basicRes.data,
          dataKeys: basicRes.data ? Object.keys(basicRes.data) : null,
          avgRating: basicRes.data?.avgRating,
          avgSentiment: basicRes.data?.avgSentiment,
          totalComments: basicRes.data?.totalComments
        })
        if (basicRes.code === 200 && basicRes.data) {
          basicData.value = basicRes.data
          console.log('基础数据加载成功:', {
            avgRating: basicData.value.avgRating,
            avgSentiment: basicData.value.avgSentiment,
            totalComments: basicData.value.totalComments,
            name: basicData.value.name,
            city: basicData.value.city
          })
          await nextTick()
          initBasicCharts()
        } else {
          basicData.value = null
          console.log('基础数据加载失败或为空')
        }

        // 2. 检查是否有深度分析缓存（如果有实际的深度数据）
        const deepRes = await analysisAPI.analyzeSpotOnDemand(poiId)
        if (deepRes.code === 200 && deepRes.data) {
          // 检查是否有实际的深度数据（关键词、维度评分等）
          const data = deepRes.data

          // 安全解析JSON字段的辅助函数
          const safeParseJSON = (jsonStr, fallback = null) => {
            if (!jsonStr) return fallback
            if (typeof jsonStr !== 'string') return jsonStr
            try {
              return JSON.parse(jsonStr)
            } catch (e) {
              console.error('JSON解析失败:', e, '原始字符串:', jsonStr)
              return fallback
            }
          }

          // 解析可能为JSON字符串的字段
          const posKws = safeParseJSON(data?.positiveKeywords, [])
          const negKws = safeParseJSON(data?.negativeKeywords, [])
          const aspectScores = safeParseJSON(data?.aspectScores, null)
          const userPersonas = safeParseJSON(data?.userPersonas, null)
          const coreComplaints = safeParseJSON(data?.coreComplaints, null)
          const highlightQuotes = safeParseJSON(data?.highlightQuotes, null)

          // 严格检查：必须有深度分析字段（aspectScores、userPersonas、coreComplaints、highlightQuotes）之一有实际数据
          const hasActualDeepData = (
            (aspectScores && typeof aspectScores === 'object' && Object.keys(aspectScores).length > 0) ||
            (Array.isArray(userPersonas) && userPersonas.length > 0) ||
            (Array.isArray(coreComplaints) && coreComplaints.length > 0) ||
            (Array.isArray(highlightQuotes) && highlightQuotes.length > 0)
          )
          // 关键词单独处理，用于词云图
          const hasKeywords = (Array.isArray(posKws) && posKws.length > 0) || (Array.isArray(negKws) && negKws.length > 0)

          console.log('fetchSpotAnalysis: 缓存检查结果', {
            hasActualDeepData,
            hasKeywords,
            aspectScoresKeys: aspectScores && typeof aspectScores === 'object' ? Object.keys(aspectScores) : null,
            aspectScoresRaw: data?.aspectScores,
            userPersonas,
            userPersonasRaw: data?.userPersonas,
            posKwsLength: Array.isArray(posKws) ? posKws.length : 0,
            negKwsLength: Array.isArray(negKws) ? negKws.length : 0,
            coreComplaints,
            highlightQuotes,
            coreComplaintsRaw: data?.coreComplaints,
            highlightQuotesRaw: data?.highlightQuotes,
            coreComplaintsType: typeof data?.coreComplaints,
            highlightQuotesType: typeof data?.highlightQuotes
          })
          if (hasActualDeepData) {
            deepData.value = data
            hasDeepData.value = true
            console.log('使用缓存深度数据')
            // 等待 DOM 渲染后初始化深度图表
            await nextTick()
            setTimeout(() => initDeepCharts(), 100)
          } else {
            // 有缓存但没有深度数据
            deepData.value = null
            hasDeepData.value = false
            console.log('有缓存但无实际深度数据')
          }
        } else {
          // 无深度缓存
          deepData.value = null
          hasDeepData.value = false
        }
      } catch (error) {
        console.error('获取景点分析数据失败:', error)
        basicData.value = null
        deepData.value = null
        hasDeepData.value = false
      }
    }

    const handleFilter = (value) => {
      if (!value) {
        filteredSpots.value = spots.value
      } else {
        filteredSpots.value = spots.value.filter(spot =>
          spot.name.toLowerCase().includes(value.toLowerCase())
        )
      }
    }

    const handleSpotChange = async (spotId) => {
      const spot = spots.value.find(s => s.id === spotId)
      currentSpotName.value = spot ? spot.name : ''
      selectedYear.value = ''
      if (spot?.poiId) {
        await fetchSpotAnalysis(spot.poiId)
      }
    }

    const handleYearChange = () => {
      initMonthChart()
    }

    // 清除缓存并重新分析
    const handleClearCache = async () => {
      if (!selectedSpotId.value || !confirm('确定要清除缓存并重新分析吗？这会删除已有的分析结果并重新调用AI分析。')) {
        return
      }

      const spot = spots.value.find(s => s.id === selectedSpotId.value)
      if (!spot?.poiId) return

      isClearingCache.value = true

      try {
        // 1. 清除缓存
        console.log('开始清除缓存，poiId:', spot.poiId)
        const clearRes = await analysisAPI.clearSpotAnalysisCache(spot.poiId)

        if (clearRes.code === 200 || clearRes.code === 404) {
          // 清除成功或无需清除（404表示没有缓存）
          ElMessage.success(clearRes.message || '缓存已清除')

          // 2. 重置深度数据状态
          deepData.value = null
          hasDeepData.value = false

          // 3. 等待一小段时间后触发重新分析
          setTimeout(() => {
            handleGenerateAnalysis()
          }, 500)
        } else {
          ElMessage.error(clearRes.message || '清除缓存失败')
        }
      } catch (error) {
        console.error('清除缓存失败:', error)
        ElMessage.error('清除缓存失败：' + (error.message || '未知错误'))
      } finally {
        isClearingCache.value = false
      }
    }

    // 生成深度分析
    const handleGenerateAnalysis = async () => {
      if (!selectedSpotId.value) return

      const spot = spots.value.find(s => s.id === selectedSpotId.value)
      if (!spot?.poiId) return

      isAnalyzing.value = true

      try {
        // 1. 先检查是否有缓存的深度分析数据
        const cachedRes = await analysisAPI.analyzeSpotOnDemand(spot.poiId)

        if (cachedRes.code === 200 && cachedRes.data) {
          // 检查是否有实际的深度数据
          const data = cachedRes.data

          // 安全解析JSON字段的辅助函数
          const safeParseJSON = (jsonStr, fallback = null) => {
            if (!jsonStr) return fallback
            if (typeof jsonStr !== 'string') return jsonStr
            try {
              return JSON.parse(jsonStr)
            } catch (e) {
              console.error('JSON解析失败:', e, '原始字符串:', jsonStr)
              return fallback
            }
          }

          // 解析可能为JSON字符串的字段
          const posKws = safeParseJSON(data?.positiveKeywords, [])
          const negKws = safeParseJSON(data?.negativeKeywords, [])
          const aspectScores = safeParseJSON(data?.aspectScores, null)
          const userPersonas = safeParseJSON(data?.userPersonas, null)
          const coreComplaints = safeParseJSON(data?.coreComplaints, null)
          const highlightQuotes = safeParseJSON(data?.highlightQuotes, null)

          // 严格检查：必须有深度分析字段（aspectScores、userPersonas、coreComplaints、highlightQuotes）之一有实际数据
          const hasActualDeepData = (
            (aspectScores && typeof aspectScores === 'object' && Object.keys(aspectScores).length > 0) ||
            (Array.isArray(userPersonas) && userPersonas.length > 0) ||
            (Array.isArray(coreComplaints) && coreComplaints.length > 0) ||
            (Array.isArray(highlightQuotes) && highlightQuotes.length > 0)
          )
          // 关键词单独处理，用于词云图
          const hasKeywords = (Array.isArray(posKws) && posKws.length > 0) || (Array.isArray(negKws) && negKws.length > 0)

          console.log('handleGenerateAnalysis缓存检查结果', {
            hasActualDeepData,
            hasKeywords,
            aspectScoresKeys: aspectScores && typeof aspectScores === 'object' ? Object.keys(aspectScores) : null,
            aspectScoresRaw: data?.aspectScores,
            userPersonas,
            userPersonasRaw: data?.userPersonas,
            posKwsLength: Array.isArray(posKws) ? posKws.length : 0,
            negKwsLength: Array.isArray(negKws) ? negKws.length : 0,
            coreComplaints,
            highlightQuotes
          })

          if (hasActualDeepData) {
            // 使用缓存数据
            deepData.value = data
            hasDeepData.value = true
            console.log('使用缓存深度数据，跳过API调用')
            await nextTick()
            // 额外等待，确保Element Plus组件完全渲染
            setTimeout(() => {
              initDeepCharts()
              ElMessage.success('深度分析加载完成')
            }, 100)
            isAnalyzing.value = false
            return
          }
        }

        // 2. 如果没有缓存，调用API生成新的深度分析
        const commentsRes = await analysisAPI.getSpotComments(spot.poiId)

        if (commentsRes.code !== 200 || !commentsRes.data) {
          ElMessage.error('获取评论数据失败')
          return
        }

        const comments = commentsRes.data.slice(0, 5) // 取前5条评论，减少API处理时间
        console.log('准备发送给深度分析的评论:', {
          count: comments.length,
          totalAvailable: commentsRes.data.length,
          firstCommentLength: comments[0]?.length || 0
        })

        // 2. 调用深度分析API
        const analysisRes = await analysisAPI.triggerDeepAnalysis(spot.poiId, {
          spotName: spot.name,
          city: spot.city,
          comments: comments
        })

        if (analysisRes.code === 200 && analysisRes.data) {
          deepData.value = analysisRes.data
          hasDeepData.value = true
          console.log('深度分析成功，设置hasDeepData=true, deepData:', analysisRes.data)
          await nextTick()
          // 额外等待，确保Element Plus组件完全渲染
          setTimeout(() => {
            initDeepCharts()
            ElMessage.success('深度分析完成')
          }, 100)
        } else {
          ElMessage.error(analysisRes.message || '分析失败')
        }
      } catch (error) {
        console.error('生成分析失败:', error)
        ElMessage.error('分析失败: ' + (error.message || '未知错误'))
      } finally {
        isAnalyzing.value = false
      }
    }

    const initBasicCharts = () => {
      initRatingChart()
      initSentimentChart()
      initHeatmapChart()
      initMonthChart()
      initTrendChart()
    }

    const initDeepCharts = () => {
      console.log('initDeepCharts called, checking DOM refs:', {
        wordcloudRef: !!wordcloudChartRef.value,
        radarRef: !!radarChartRef.value,
        personaRef: !!personaChartRef.value
      })

      // 使用requestAnimationFrame确保DOM已渲染
      const initWithRetry = (retryCount = 0) => {
        if (retryCount > 30) {  // 增加到30次，因为Vue/Element Plus可能需要更多时间渲染
          console.error('图表DOM初始化失败，重试次数过多', {
            radarRef: radarChartRef.value,
            personaRef: personaChartRef.value,
            wordcloudRef: wordcloudChartRef.value,
            retryCount
          })

          // 尝试通过querySelector手动查找DOM元素
          console.log('尝试手动查找图表DOM元素...')
          const radarDom = document.querySelector('.chart-container[data-chart-type="radar"]') ||
                          document.querySelector('[data-chart-type="radar"]') ||
                          document.querySelector('[ref="radarChartRef"]') ||
                          document.querySelector('.chart-card:nth-of-type(5) .chart-container') ||
                          document.querySelector('.analysis-content .charts-row:nth-of-type(4) .chart-container')
          const personaDom = document.querySelector('.chart-container[data-chart-type="persona"]') ||
                           document.querySelector('[data-chart-type="persona"]') ||
                           document.querySelector('[ref="personaChartRef"]') ||
                           document.querySelector('.chart-card:nth-of-type(6) .chart-container') ||
                           document.querySelector('.analysis-content .charts-row:nth-of-type(4) .chart-container:nth-of-type(2)')

          console.log('手动查找结果:', {
            radarDomFound: !!radarDom,
            personaDomFound: !!personaDom,
            radarDom,
            personaDom
          })

          if (radarDom && personaDom) {
            console.log('通过querySelector找到DOM元素，尝试手动绑定refs')
            radarChartRef.value = radarDom
            personaChartRef.value = personaDom
            initWordcloudChart()
            initRadarChart()
            initPersonaChart()
          } else {
            console.error('无法找到图表DOM元素，请检查模板结构')
            // 诊断：打印所有.chart-container元素
            const allChartContainers = document.querySelectorAll('.chart-container')
            console.log('页面中所有.chart-container元素:', allChartContainers.length)
            allChartContainers.forEach((el, idx) => {
              console.log(`  ${idx}:`, {
                tagName: el.tagName,
                className: el.className,
                id: el.id,
                ref: el.getAttribute('ref'),
                'data-chart-type': el.getAttribute('data-chart-type'),
                parentClass: el.parentElement?.className,
                visible: el.offsetParent !== null,
                dimensions: { width: el.offsetWidth, height: el.offsetHeight }
              })
            })
            // 检查分析内容区域是否可见
            const analysisContent = document.querySelector('.analysis-content')
            console.log('分析内容区域:', {
              exists: !!analysisContent,
              visible: analysisContent?.offsetParent !== null,
              children: analysisContent?.children?.length
            })
          }
          return
        }

        const wordcloudDom = wordcloudChartRef.value
        const radarDom = radarChartRef.value
        const personaDom = personaChartRef.value

        if (!radarDom || !personaDom) {
          console.log(`等待图表DOM渲染... 尝试次数: ${retryCount + 1}`, {
            radarDom: !!radarDom,
            personaDom: !!personaDom,
            wordcloudDom: !!wordcloudDom,
            hasDeepData: hasDeepData.value,
            hasBasicData: !!basicData.value,
            selectedSpotId: selectedSpotId.value
          })
          requestAnimationFrame(() => initWithRetry(retryCount + 1))
          return
        }

        console.log('所有图表DOM已就绪，开始初始化', {
          radarDomType: radarDom?.constructor?.name,
          personaDomType: personaDom?.constructor?.name,
          wordcloudDomType: wordcloudDom?.constructor?.name
        })
        initWordcloudChart()
        initRadarChart()
        initPersonaChart()
      }

      initWithRetry()
    }

    const initCharts = () => {
      initBasicCharts()
      initDeepCharts()
    }

    const initRatingChart = () => {
      const chartDom = ratingChartRef.value
      if (!chartDom) return

      // 销毁已有图表实例
      if (ratingChartInstance.value) {
        ratingChartInstance.value.dispose()
        ratingChartInstance.value = null
      }

      const c = echarts.init(chartDom)
      ratingChartInstance.value = c

      const data = basicData.value
      if (!data) return

      const ratingData = [
        { name: '5星', value: data.rating5Count || 0 },
        { name: '4星', value: data.rating4Count || 0 },
        { name: '3星', value: data.rating3Count || 0 },
        { name: '2星', value: data.rating2Count || 0 },
        { name: '1星', value: data.rating1Count || 0 },
      ]

      const total = ratingData.reduce((sum, d) => sum + d.value, 0)
      const avgRating = data.avgRating || 0

      // 点击交互：点击柱体显示该星级详情
      c.on('click', (params) => {
        if (params.componentType === 'series') {
          const item = ratingData[params.dataIndex]
          const pct = total > 0 ? ((item.value / total) * 100).toFixed(1) : 0
          ElMessage.info({
            message: `${item.name}：${item.value} 条评论，占比 ${pct}%`,
            duration: 2000
          })
        }
      })

      // 颜色：1星(暖红) → 5星(冷蓝)
      const barColors = ['#F56C6C', '#E6A23C', '#f0c040', '#67C23A', '#409EFF']

      c.setOption({
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          formatter: (params) => {
            const p = params[0]
            const item = ratingData[p.dataIndex]
            const pct = total > 0 ? ((item.value / total) * 100).toFixed(1) : 0
            let cumSum = 0
            for (let i = 0; i <= p.dataIndex; i++) cumSum += ratingData[i].value
            const cumPct = total > 0 ? ((cumSum / total) * 100).toFixed(1) : 0
            return `<b>${item.name}</b><br/>
                    评论数: ${item.value}<br/>
                    占比: ${pct}%<br/>
                    累计占比: ${cumPct}%<br/>
                    <hr style="margin: 4px 0"/>
                    平均评分: <b style="color:#E6A23C">${avgRating.toFixed(2)}</b>`
          }
        },
        grid: { top: 30, bottom: 30, left: 50, right: 20 },
        xAxis: { type: 'category', data: ratingData.map(d => d.name) },
        yAxis: { type: 'value', name: '评论数' },
        series: [{
          data: ratingData.map((d, i) => ({
            value: d.value,
            itemStyle: { color: barColors[i], borderRadius: [4, 4, 0, 0] }
          })),
          type: 'bar',
          barWidth: '55%',
          label: {
            show: true,
            position: 'top',
            formatter: (params) => {
              const pct = total > 0 ? ((params.value / total) * 100).toFixed(1) : 0
              return `${params.value}\n(${pct}%)`
            },
            fontSize: 11,
            fontWeight: 'bold',
            lineHeight: 16
          },
          animationDuration: 800,
          animationEasing: 'elasticOut'
        }]
      })
    }

    const initSentimentChart = () => {
      const chartDom = sentimentChartRef.value
      if (!chartDom) return

      // 销毁已有图表实例
      if (sentimentChartInstance.value) {
        sentimentChartInstance.value.dispose()
        sentimentChartInstance.value = null
      }

      const c = echarts.init(chartDom)
      sentimentChartInstance.value = c

      const data = basicData.value

      if (!data) return

      const sentimentData = [
        { name: '正面', value: parseFloat(data.positiveRatio) || 0 },
        { name: '中性', value: parseFloat(data.neutralRatio) || 0 },
        { name: '负面', value: parseFloat(data.negativeRatio) || 0 },
      ]

      c.setOption({
        tooltip: { trigger: 'item' },
        legend: { bottom: '0%' },
        series: [{
          type: 'pie',
          radius: ['40%', '70%'],
          data: sentimentData,
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowOffsetX: 0,
              shadowColor: 'rgba(0, 0, 0, 0.5)'
            }
          }
        }]
      })
    }


    const initMonthChart = () => {
      const chartDom = monthChartRef.value
      if (!chartDom) return

      // 销毁已有图表实例
      if (monthChartInstance.value) {
        monthChartInstance.value.dispose()
        monthChartInstance.value = null
      }

      const c = echarts.init(chartDom)
      monthChartInstance.value = c

      const data = basicData.value

      if (!data?.monthlyDistribution) {
        c.setOption({
          title: { text: '暂无月份数据', left: 'center', top: 'center' }
        })
        return
      }

      try {
        const allMonthlyData = JSON.parse(data.monthlyDistribution)

        // 从数据中提取可用年份
        const yearsSet = new Set()
        allMonthlyData.forEach(item => {
          if (item.year) yearsSet.add(item.year)
        })
        availableYears.value = Array.from(yearsSet).sort().reverse()

        // 根据选中的年份筛选数据
        let filteredData = allMonthlyData
        if (selectedYear.value) {
          filteredData = allMonthlyData.filter(item => item.year === parseInt(selectedYear.value))
        }

        // 按月份排序
        filteredData.sort((a, b) => a.month - b.month)

        const chartData = filteredData.map(item => ({
          name: item.month + '月',
          value: item.count || 0
        }))

        c.setOption({
          tooltip: {
            trigger: 'axis',
            formatter: (params) => {
              const p = params[0]
              let info = p.name + '<br/>评论数: ' + p.value
              const month = parseInt(p.name)
              const origItem = filteredData.find(item => item.month === month)
              const avgS = origItem ? (origItem.avg_sentiment || origItem.avgSentiment) : null
              if (avgS !== null && avgS !== undefined) {
                info += '<br/>情感得分: ' + avgS.toFixed(2)
              }
              return info
            }
          },
          legend: { top: 0, right: 0 },
          grid: { top: 40, bottom: 30, left: 50, right: 50 },
          xAxis: {
            type: 'category',
            data: chartData.map(d => d.name),
            boundaryGap: false
          },
          yAxis: { type: 'value', name: '评论数' },
          series: [
            {
              name: '评论数',
              data: chartData.map(d => d.value),
              type: 'line',
              smooth: true,
              symbol: 'circle',
              symbolSize: 8,
              color: '#67C23A',
              areaStyle: {
                color: {
                  type: 'linear',
                  x: 0, y: 0, x2: 0, y2: 1,
                  colorStops: [
                    { offset: 0, color: 'rgba(103, 194, 58, 0.3)' },
                    { offset: 1, color: 'rgba(103, 194, 58, 0.05)' }
                  ]
                }
              }
            }
          ]
        })
      } catch (e) {
        c.setOption({
          title: { text: '数据解析失败', left: 'center', top: 'center' }
        })
      }
    }

    // 评论热力图初始化
    const initHeatmapChart = () => {
      const chartDom = heatmapChartRef.value
      if (!chartDom) return

      if (heatmapChartInstance.value) {
        heatmapChartInstance.value.dispose()
        heatmapChartInstance.value = null
      }

      const c = echarts.init(chartDom)
      heatmapChartInstance.value = c

      const data = basicData.value
      if (!data?.monthlyDistribution) {
        c.setOption({
          title: { text: '暂无月份数据', left: 'center', top: 'center' }
        })
        return
      }

      try {
        const monthlyData = JSON.parse(data.monthlyDistribution)

        // 提取年份并按升序排列
        const yearSet = new Set()
        monthlyData.forEach(item => yearSet.add(item.year))
        const years = Array.from(yearSet).sort()
        const reversedYears = [...years].reverse()

        // 构建热力图数据: [monthIndex, reversedYearIndex, count]
        const heatmapData = monthlyData.map(item => {
          const originalYearIdx = years.indexOf(item.year)
          const reversedYearIdx = years.length - 1 - originalYearIdx
          return {
            value: [item.month - 1, reversedYearIdx, item.count || 0],
            avgSentiment: item.avg_sentiment || item.avgSentiment || 0
          }
        })

        const maxCount = Math.max(...heatmapData.map(d => d.value[2]), 1)

        c.setOption({
          tooltip: {
            position: 'top',
            formatter: (params) => {
              const d = params.data
              const month = d.value[0] + 1
              const yearIdx = d.value[1]
              const year = reversedYears[yearIdx]
              return `${year}年 ${month}月<br/>
                      评论数: <b>${d.value[2]}</b> 条<br/>
                      情感得分: ${d.avgSentiment.toFixed(3)}`
            }
          },
          grid: { top: 10, bottom: 30, left: 50, right: 80 },
          xAxis: {
            type: 'category',
            data: ['1月', '2月', '3月', '4月', '5月', '6月',
                   '7月', '8月', '9月', '10月', '11月', '12月'],
            splitArea: { show: true }
          },
          yAxis: {
            type: 'category',
            data: reversedYears.map(y => `${y}年`),
            splitArea: { show: true }
          },
          visualMap: {
            min: 0,
            max: maxCount,
            calculable: true,
            orient: 'vertical',
            right: 10,
            top: 'center',
            inRange: {
              color: ['#e6f7ff', '#91d5ff', '#40a9ff', '#1677ff', '#003eb3']
            },
            text: ['多', '少']
          },
          series: [{
            type: 'heatmap',
            data: heatmapData.map(d => ({
              value: d.value,
              avgSentiment: d.avgSentiment
            })),
            label: {
              show: heatmapData.length <= 24,
              formatter: (params) => params.value[2]
            },
            emphasis: {
              itemStyle: {
                shadowBlur: 10,
                shadowColor: 'rgba(0, 0, 0, 0.5)'
              }
            }
          }]
        })
      } catch (e) {
        console.error('热力图数据解析失败:', e)
        c.setOption({
          title: { text: '数据解析失败', left: 'center', top: 'center' }
        })
      }
    }

    // 词云图表初始化
    const initWordcloudChart = () => {
      const chartDom = wordcloudChartRef.value
      if (!chartDom) return

      // 销毁已有图表实例
      if (wordcloudChartInstance.value) {
        wordcloudChartInstance.value.dispose()
        wordcloudChartInstance.value = null
      }

      const c = echarts.init(chartDom)
      wordcloudChartInstance.value = c

      const data = deepData.value

      // 检查是否有关键词数据
      const posKws = parsedPositiveKeywords.value || []
      const negKws = parsedNegativeKeywords.value || []
      if (!posKws.length && !negKws.length) {
        c.setOption({
          title: { text: '暂无关键词数据，请点击"生成深度分析"', left: 'center', top: 'center' }
        })
        return
      }

      try {
        // 使用parsed computed属性获取解析后的关键词
        if (!posKws.length && !negKws.length) {
          c.setOption({
            title: { text: '暂无关键词数据，请点击"生成深度分析"', left: 'center', top: 'center' }
          })
          return
        }

        // 构建词云数据，正面用绿色，负面用红色
        const wordList = []

        // 正面关键词，权重从高到低
        posKws.forEach((kw, index) => {
          wordList.push({
            name: kw,
            value: 100 - index * 5, // 越靠前权重越高
            sentiment: 'positive'
          })
        })

        // 负面关键词，权重从高到低
        negKws.forEach((kw, index) => {
          wordList.push({
            name: kw,
            value: 100 - index * 5,
            sentiment: 'negative'
          })
        })

        // 排序并限制数量
        wordList.sort((a, b) => b.value - a.value)
        const finalWords = wordList.slice(0, 50)

        c.setOption({
          tooltip: {
            show: true,
            formatter: (params) => {
              const sentiment = params.data.sentiment === 'positive' ? '正面' : '负面'
              return `${params.name}<br/>情感: ${sentiment}<br/>权重: ${params.value}`
            }
          },
          series: [{
            type: 'wordCloud',
            shape: 'circle',
            left: 'center',
            top: 'center',
            width: '90%',
            height: '90%',
            right: null,
            bottom: null,
            sizeRange: [14, 48],
            rotationRange: [-45, 90],
            rotationStep: 45,
            gridSize: 8,
            drawOutOfBound: false,
            layoutAnimation: true,
            textStyle: {
              fontFamily: 'Microsoft YaHei, sans-serif',
              fontWeight: 'bold',
              color: (params) => {
                // 根据情感极性返回颜色
                if (params.data.sentiment === 'positive') {
                  // 正面: 绿色系，深浅随权重变化
                  const alpha = 0.5 + (params.value / 200)
                  return `rgba(103, 194, 58, ${Math.min(alpha, 1)})`
                } else {
                  // 负面: 红色系，深浅随权重变化
                  const alpha = 0.5 + (params.value / 200)
                  return `rgba(245, 108, 108, ${Math.min(alpha, 1)})`
                }
              }
            },
            emphasis: {
              focus: 'self',
              textStyle: {
                textShadow: '0 0 5px rgba(0,0,0,0.3)'
              }
            },
            data: finalWords
          }]
        })
      } catch (e) {
        console.error('词云数据解析失败:', e)
        c.setOption({
          title: { text: '数据解析失败', left: 'center', top: 'center' }
        })
      }
    }

    // 初始化雷达图（维度评分）
    const initRadarChart = () => {
      console.log('initRadarChart called, deepData:', deepData.value)
      const chartDom = radarChartRef.value
      if (!chartDom) {
        console.log('雷达图DOM未找到')
        return
      }

      // 销毁已有图表实例
      if (radarChartInstance.value) {
        radarChartInstance.value.dispose()
        radarChartInstance.value = null
      }

      const c = echarts.init(chartDom)
      radarChartInstance.value = c

      const data = deepData.value
      console.log('雷达图数据检查:', {
        hasDeepData: hasDeepData.value,
        hasAspectScores: !!data?.aspectScores,
        aspectScores: data?.aspectScores,
        aspectScoresType: typeof data?.aspectScores
      })

      if (!data?.aspectScores) {
        console.log('雷达图: aspectScores字段不存在或为空:', data?.aspectScores)
        c.setOption({
          title: { text: hasDeepData ? '分析结果：暂无维度评分数据' : '请点击生成深度分析', left: 'center', top: 'center' }
        })
        return
      }

      try {
        const aspectScores = typeof data.aspectScores === 'string'
          ? JSON.parse(data.aspectScores)
          : data.aspectScores

        if (!aspectScores || typeof aspectScores !== 'object' || Object.keys(aspectScores).length === 0) {
          c.setOption({
            title: { text: '分析结果：暂无维度评分数据', left: 'center', top: 'center' }
          })
          return
        }

        // 维度名称映射
        const nameMap = {
          scenery: '风景',
          service: '服务',
          price: '价格',
          transportation: '交通',
          safety: '安全',
          cleanliness: '卫生',
          entertainment: '娱乐',
          facilities: '设施',
          // 实际出现的维度（从日志中提取）
          atmosphere: '氛围',
          culture_history: '文化历史',
          accessibility: '可达性',
          crowd: '拥挤度',
          patriotic_feeling: '爱国情感',
          architecture: '建筑',
          // 复合维度
          'transportation/accessibility': '交通可达性',
          'transportation_accessibility': '交通可达性',
          'atmosphere/environment': '氛围环境'
        }

        const indicators = Object.entries(aspectScores).map(([key, value]) => ({
          name: nameMap[key] || key,
          max: 5,
          value: value
        }))

        c.setOption({
          tooltip: {
            trigger: 'item',
            formatter: '{b}: {c}分'
          },
          radar: {
            indicator: indicators,
            shape: 'polygon',
            splitNumber: 5,
            axisName: {
              color: '#666',
              fontSize: 12
            },
            splitArea: {
              areaStyle: {
                color: ['rgba(64, 158, 255, 0.1)', 'rgba(64, 158, 255, 0.2)',
                  'rgba(64, 158, 255, 0.3)', 'rgba(64, 158, 255, 0.4)',
                  'rgba(64, 158, 255, 0.5)']
              }
            }
          },
          series: [{
            type: 'radar',
            data: [{
              value: indicators.map(i => i.value),
              name: '维度评分',
              areaStyle: {
                color: 'rgba(64, 158, 255, 0.3)'
              },
              lineStyle: {
                color: '#409EFF',
                width: 2
              },
              itemStyle: {
                color: '#409EFF'
              }
            }]
          }]
        })
      } catch (e) {
        console.error('雷达图数据解析失败:', e)
        c.setOption({
          title: { text: '数据解析失败', left: 'center', top: 'center' }
        })
      }
    }

    // 初始化用户画像饼图
    const initPersonaChart = () => {
      console.log('initPersonaChart called, deepData:', deepData.value)
      const chartDom = personaChartRef.value
      if (!chartDom) {
        console.log('用户画像DOM未找到')
        return
      }

      // 销毁已有图表实例
      if (personaChartInstance.value) {
        personaChartInstance.value.dispose()
        personaChartInstance.value = null
      }

      const c = echarts.init(chartDom)
      personaChartInstance.value = c

      const data = deepData.value
      console.log('用户画像数据检查:', {
        hasDeepData: hasDeepData.value,
        hasUserPersonas: !!data?.userPersonas,
        userPersonas: data?.userPersonas,
        userPersonasType: typeof data?.userPersonas
      })

      if (!data || !data.userPersonas) {
        console.log('用户画像: userPersonas字段不存在或为空:', data?.userPersonas)
        c.setOption({
          title: { text: hasDeepData ? '分析结果：暂无用户画像数据' : '请点击生成深度分析', left: 'center', top: 'center' }
        })
        return
      }

      try {
        const personas = typeof data.userPersonas === 'string'
          ? JSON.parse(data.userPersonas)
          : data.userPersonas

        if (!personas || !Array.isArray(personas) || !personas.length) {
          c.setOption({
            title: { text: '分析结果：暂无用户画像数据', left: 'center', top: 'center' }
          })
          return
        }

        // 转换为饼图数据
        const pieData = personas.map(([name, count]) => ({
          name,
          value: count
        }))

        const colors = ['#409EFF', '#67C23A', '#E6A23C', '#F56C6C', '#909399', '#C0C4CC']

        c.setOption({
          tooltip: {
            trigger: 'item',
            formatter: '{b}: {c}人 ({d}%)'
          },
          legend: {
            orient: 'vertical',
            left: 'left',
            top: 'center'
          },
          series: [{
            type: 'pie',
            radius: ['40%', '70%'],
            center: ['60%', '50%'],
            avoidLabelOverlap: false,
            label: {
              show: true,
              formatter: '{b}: {c}'
            },
            emphasis: {
              label: {
                show: true,
                fontSize: 14,
                fontWeight: 'bold'
              }
            },
            data: pieData,
            itemStyle: {
              color: (params) => colors[params.dataIndex % colors.length]
            }
          }]
        })
      } catch (e) {
        console.error('用户画像数据解析失败:', e)
        c.setOption({
          title: { text: '数据解析失败', left: 'center', top: 'center' }
        })
      }
    }

    // 评分与情感趋势图初始化
    const initTrendChart = () => {
      const chartDom = trendChartRef.value
      if (!chartDom) return

      if (trendChartInstance.value) {
        trendChartInstance.value.dispose()
        trendChartInstance.value = null
      }

      const c = echarts.init(chartDom)
      trendChartInstance.value = c

      const data = basicData.value
      if (!data?.yearlyDistribution) {
        c.setOption({
          title: { text: '暂无年度趋势数据', left: 'center', top: 'center' }
        })
        return
      }

      try {
        const yearlyData = JSON.parse(data.yearlyDistribution)
        yearlyData.sort((a, b) => a.year - b.year)

        if (yearlyData.length < 2) {
          // 不足 2 年时显示文字提示而非空白趋势图
          c.setOption({
            title: { text: '数据不足 2 年，暂无法展示趋势', left: 'center', top: 'center' }
          })
          return
        }

        const years = yearlyData.map(item => `${item.year}年`)
        const ratings = yearlyData.map(item => item.avg_rating || item.avgRating || 0)
        const sentiments = yearlyData.map(item => item.avg_sentiment || item.avgSentiment || 0)

        c.setOption({
          tooltip: {
            trigger: 'axis',
            formatter: (params) => {
              const p = params[0]
              const idx = p.dataIndex
              const yr = yearlyData[idx]
              const avgR = yr.avg_rating || yr.avgRating
              const avgS = yr.avg_sentiment || yr.avgSentiment
              return `<b>${yr.year}年</b><br/>
                      平均评分: ${avgR ? avgR.toFixed(2) : '-'}<br/>
                      情感得分: ${avgS ? avgS.toFixed(3) : '-'}<br/>
                      评论数: ${yr.count || 0}`
            }
          },
          legend: {
            data: ['平均评分', '情感得分'],
            top: 0,
            right: 10
          },
          grid: { top: 35, bottom: 30, left: 50, right: 60 },
          xAxis: {
            type: 'category',
            data: years,
            boundaryGap: false
          },
          yAxis: [
            { type: 'value', name: '评分', min: 0, max: 5, position: 'left' },
            { type: 'value', name: '情感得分', min: 0, max: 1, position: 'right' }
          ],
          series: [
            {
              name: '平均评分',
              type: 'line',
              data: ratings,
              color: '#409EFF',
              symbol: 'diamond',
              symbolSize: 10,
              smooth: true,
              label: {
                show: true,
                position: 'top',
                formatter: (p) => p.value.toFixed(1)
              }
            },
            {
              name: '情感得分',
              type: 'line',
              yAxisIndex: 1,
              data: sentiments,
              color: '#67C23A',
              symbol: 'circle',
              symbolSize: 10,
              smooth: true,
              label: {
                show: true,
                position: 'bottom',
                formatter: (p) => p.value.toFixed(2)
              }
            }
          ]
        })
      } catch (e) {
        console.error('趋势图数据解析失败:', e)
        c.setOption({
          title: { text: '数据解析失败', left: 'center', top: 'center' }
        })
      }
    }

    // 调试watch：监听数据变化
    watch(parsedHighlightQuotes, (newVal, oldVal) => {
      console.log('parsedHighlightQuotes变化:', {
        oldLength: oldVal?.length || 0,
        newLength: newVal?.length || 0,
        newVal
      })
    })

    watch(parsedCoreComplaints, (newVal, oldVal) => {
      console.log('parsedCoreComplaints变化:', {
        oldLength: oldVal?.length || 0,
        newLength: newVal?.length || 0,
        newVal
      })
    })

    watch(hasDeepData, (newVal, oldVal) => {
      console.log('hasDeepData变化:', { oldVal, newVal })
    })

    onMounted(async () => {
      await fetchSpots()
      // 如果URL参数指定了景点，加载该景点；否则默认加载第一个（热门最高评分）
      if (selectedSpotId.value) {
        const spot = spots.value.find(s => s.id === selectedSpotId.value)
        if (spot?.poiId) {
          await fetchSpotAnalysis(spot.poiId)
        }
      } else if (spots.value.length > 0) {
        // 按评分降序排列，选第一个热门景点作为默认展示
        const sorted = [...spots.value].sort((a, b) => (b.rating || 0) - (a.rating || 0))
        const defaultSpot = sorted[0]
        selectedSpotId.value = defaultSpot.id
        currentSpotName.value = defaultSpot.name
        if (defaultSpot?.poiId) {
          await fetchSpotAnalysis(defaultSpot.poiId)
        }
      }
    })

    onUnmounted(() => {
      // 清理所有图表实例
      const chartInstances = [
        ratingChartInstance,
        sentimentChartInstance,
        yearChartInstance,
        monthChartInstance,
        wordcloudChartInstance,
        radarChartInstance,
        personaChartInstance,
        heatmapChartInstance,
        trendChartInstance
      ]

      chartInstances.forEach(instance => {
        if (instance.value) {
          instance.value.dispose()
          instance.value = null
        }
      })
    })

    return {
      spots,
      filteredSpots,
      selectedSpotId,
      currentSpotName,
      basicData,
      deepData,
      hasDeepData,
      parsedCoreComplaints,
      parsedHighlightQuotes,
      parsedPositiveKeywords,
      parsedNegativeKeywords,
      ratingChartRef,
      sentimentChartRef,
      yearChartRef,
      heatmapChartRef,
      monthChartRef,
      trendChartRef,
      wordcloudChartRef,
      selectedYear,
      availableYears,
      handleSpotChange,
      handleFilter,
      handleYearChange,
      handleGenerateAnalysis,
      handleClearCache,
      isAnalyzing,
      isClearingCache
    }
  }
}
</script>

<style scoped>
.analysis-page {
  padding: 20px;
  min-height: calc(100vh - 64px);
  background-color: #f5f7fa;
}

.spot-selector {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 20px;
  padding: 15px 20px;
  background: white;
  border-radius: 8px;
}

.current-spot {
  color: #409EFF;
  font-weight: 500;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  border-radius: 12px;
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 15px;
}

.stat-icon-box {
  width: 50px;
  height: 50px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.stat-info {
  flex: 1;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 5px;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.charts-row {
  margin-bottom: 20px;
}

.chart-container {
  width: 100%;
  height: 280px;
}

.chart-card {
  border-radius: 12px;
}

.keywords-row {
  margin-bottom: 20px;
}

.chart-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.legend-info {
  color: #909399;
  font-size: 14px;
  cursor: help;
}

.chart-container-wordcloud {
  width: 100%;
  height: 320px;
}

.no-data {
  color: #909399;
  font-size: 14px;
}

/* 问题摘要和代表性评论样式 */
.complaint-content {
  padding: 10px;
}

.complaint-item {
  padding: 12px;
  margin-bottom: 10px;
  background: #fef0f0;
  border-radius: 4px;
  font-size: 14px;
  line-height: 1.6;
  color: #666;
}

.quote-content {
  padding: 10px;
}

.quote-item {
  padding: 12px;
  margin-bottom: 10px;
  background: #f0f9ff;
  border-radius: 4px;
  font-size: 14px;
  line-height: 1.6;
  color: #666;
  font-style: italic;
}
</style>
