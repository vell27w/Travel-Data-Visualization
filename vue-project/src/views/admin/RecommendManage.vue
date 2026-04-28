<template>
  <div class="recommend-manage">
    <div class="header">
      <h1>推荐管理</h1>
      <p class="subtitle">配置热门推荐权重、人工干预与模型监控</p>
    </div>

    <!-- 标签页 -->
    <el-tabs v-model="activeTab" class="manage-tabs">
      <!-- 权重配置 -->
      <el-tab-pane label="权重配置" name="weights">
        <div class="config-section">
          <el-card class="weight-card">
            <template #header>
              <div class="card-header">
                <span>热门推荐权重配置</span>
              </div>
            </template>
            <div class="weight-form">
              <div class="weight-item">
                <div class="weight-label">
                  <span class="label-text">评分权重</span>
                  <span class="label-value">{{ ratingWeight }}%</span>
                </div>
                <el-slider
                  v-model="ratingWeight"
                  :min="0"
                  :max="100"
                  :step="5"
                  show-stops
                />
                <p class="weight-desc">控制评分在热门推荐计算中的占比</p>
              </div>
              <div class="weight-item">
                <div class="weight-label">
                  <span class="label-text">评论数权重</span>
                  <span class="label-value">{{ countWeight }}%</span>
                </div>
                <el-slider
                  v-model="countWeight"
                  :min="0"
                  :max="100"
                  :step="5"
                  show-stops
                />
                <p class="weight-desc">控制评论数在热门推荐计算中的占比</p>
              </div>
              <div class="weight-tips">
                <el-alert type="info" :closable="false">
                  <template #title>
                    当前配置：评分 × {{ ratingWeight }}% + 评论数 × {{ countWeight }}%
                  </template>
                  权重总和会自动归一化。旺季可提高评论权重突出热度，淡季可提高评分权重注重口碑。
                </el-alert>
              </div>
              <el-button type="primary" @click="saveWeights" :loading="savingWeights" class="save-btn">
                保存配置
              </el-button>
            </div>
          </el-card>
        </div>
      </el-tab-pane>

      <!-- 景点干预 -->
      <el-tab-pane label="景点干预" name="spots">
        <div class="config-section">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>人工干预</span>
                <el-select v-model="filterStatus" placeholder="筛选状态" clearable @change="loadSpots" style="width: 150px">
                  <el-option label="全部" :value="null" />
                  <el-option label="上架" :value="0" />
                  <el-option label="置顶" :value="1" />
                  <el-option label="下架" :value="-1" />
                </el-select>
              </div>
            </template>
            <el-table :data="spotsList" v-loading="loadingSpots" stripe>
              <el-table-column prop="id" label="ID" width="80" />
              <el-table-column prop="name" label="景点名称" min-width="180" />
              <el-table-column prop="city" label="城市" width="100" />
              <el-table-column prop="rating" label="评分" width="80" />
              <el-table-column prop="reviewCount" label="评论数" width="100" />
              <el-table-column label="推荐状态" width="120">
                <template #default="scope">
                  <el-tag :type="getStatusType(scope.row.recommendStatus)">
                    {{ getStatusText(scope.row.recommendStatus) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="230" fixed="right">
                <template #default="scope">
                  <div class="action-btns">
                    <el-button size="small" type="success" @click="updateStatus(scope.row, 1)" :disabled="scope.row.recommendStatus === 1">
                      置顶
                    </el-button>
                    <el-button size="small" type="warning" @click="updateStatus(scope.row, 0)" :disabled="scope.row.recommendStatus === 0">
                      上架
                    </el-button>
                    <el-button size="small" type="danger" @click="updateStatus(scope.row, -1)" :disabled="scope.row.recommendStatus === -1">
                      下架
                    </el-button>
                  </div>
                </template>
              </el-table-column>
            </el-table>
            <div class="pagination">
              <el-pagination
                v-model:current-page="currentPage"
                v-model:page-size="pageSize"
                :page-sizes="[10, 20, 30]"
                layout="total, sizes, prev, pager, next"
                :total="total"
                @size-change="loadSpots"
                @current-change="loadSpots"
              />
            </div>
          </el-card>
        </div>
      </el-tab-pane>

      <!-- 模型监控 -->
      <el-tab-pane label="模型监控" name="model">
        <div class="config-section">
          <el-row :gutter="20">
            <el-col :span="6">
              <el-card class="stat-card">
                <div class="stat-content">
                  <div class="stat-icon success">
                    <el-icon><CircleCheck /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-label">模型状态</div>
                    <div class="stat-value">{{ modelStatus || '未运行' }}</div>
                  </div>
                </div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="stat-card">
                <div class="stat-content">
                  <div class="stat-icon info">
                    <el-icon><Clock /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-label">上次运行</div>
                    <div class="stat-value">{{ lastRunTime || '-' }}</div>
                  </div>
                </div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="stat-card">
                <div class="stat-content">
                  <div class="stat-icon primary">
                    <el-icon><User /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-label">覆盖用户</div>
                    <div class="stat-value">{{ userCoverage || 0 }}</div>
                  </div>
                </div>
              </el-card>
            </el-col>
            <el-col :span="6">
              <el-card class="stat-card">
                <div class="stat-content">
                  <div class="stat-icon warning">
                    <el-icon><DataAnalysis /></el-icon>
                  </div>
                  <div class="stat-info">
                    <div class="stat-label">矩阵规模</div>
                    <div class="stat-value">{{ matrixSize || 0 }}</div>
                  </div>
                </div>
              </el-card>
            </el-col>
          </el-row>

          <el-card class="train-card">
            <template #header>
              <div class="card-header">
                <span>模型训练</span>
              </div>
            </template>
            <div class="train-action">
              <p class="train-desc">
                手动触发ALS矩阵分解模型训练，重新计算所有用户的个性化推荐结果。
                训练任务会在后台异步执行。
              </p>
              <el-button type="primary" size="large" @click="triggerTrain" :loading="training" :disabled="training">
                <el-icon><Cpu /></el-icon>
                手动触发ALS训练
              </el-button>
            </div>
          </el-card>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { recommendManageAPI } from '@/api/recommendManage'
import { Search, Refresh, CircleCheck, Clock, User, DataAnalysis, Cpu } from '@element-plus/icons-vue'

const activeTab = ref('weights')
const ratingWeight = ref(40)
const countWeight = ref(60)
const savingWeights = ref(false)

const spotsList = ref([])
const loadingSpots = ref(false)
const filterStatus = ref(null)
const currentPage = ref(1)
const pageSize = ref(10)
const total = ref(0)

const modelStatus = ref(null)
const lastRunTime = ref(null)
const userCoverage = ref(0)
const matrixSize = ref(0)
const training = ref(false)

const loadWeights = async () => {
  try {
    const res = await recommendManageAPI.getConfig()
    if (res.code === 200 && res.data) {
      ratingWeight.value = Math.round(parseFloat(res.data.rating_weight || '0.4') * 100)
      countWeight.value = Math.round(parseFloat(res.data.count_weight || '0.6') * 100)
    }
  } catch (e) {
    console.error('加载权重失败', e)
  }
}

const saveWeights = async () => {
  savingWeights.value = true
  try {
    const res = await recommendManageAPI.updateConfig({
      ratingWeight: ratingWeight.value / 100,
      countWeight: countWeight.value / 100
    })
    if (res.code === 200) {
      ElMessage.success('权重配置保存成功')
    } else {
      ElMessage.error(res.message || '保存失败')
    }
  } catch (e) {
    ElMessage.error('保存失败')
  } finally {
    savingWeights.value = false
  }
}

const loadSpots = async () => {
  loadingSpots.value = true
  try {
    const res = await recommendManageAPI.getSpots({
      status: filterStatus.value,
      page: currentPage.value,
      pageSize: pageSize.value
    })
    if (res.code === 200 && res.data) {
      spotsList.value = res.data.list || []
      total.value = res.data.total || 0
    }
  } catch (e) {
    ElMessage.error('加载景点列表失败')
  } finally {
    loadingSpots.value = false
  }
}

const updateStatus = async (spot, status) => {
  try {
    const res = await recommendManageAPI.updateSpotStatus(spot.poiId, status)
    if (res.code === 200) {
      ElMessage.success('状态更新成功')
      loadSpots()
    } else {
      ElMessage.error(res.message || '更新失败')
    }
  } catch (e) {
    ElMessage.error('更新失败')
  }
}

const getStatusText = (status) => {
  const map = { 0: '上架', 1: '置顶', '-1': '下架' }
  return status === null || status === undefined ? '上架' : (map[status] || '上架')
}

const getStatusType = (status) => {
  const map = { 0: 'info', 1: 'success', '-1': 'danger' }
  return status === 1 ? 'success' : status === -1 ? 'danger' : 'info'
}

const loadModelStatus = async () => {
  try {
    const res = await recommendManageAPI.getModelStatus()
    if (res.code === 200 && res.data) {
      modelStatus.value = res.data.status
      lastRunTime.value = res.data.lastRunTime ? new Date(res.data.lastRunTime).toLocaleString() : null
      userCoverage.value = res.data.userCoverage || 0
      matrixSize.value = res.data.matrixSize || 0
    }
  } catch (e) {
    console.error('加载模型状态失败', e)
  }
}

const triggerTrain = async () => {
  training.value = true
  try {
    const res = await recommendManageAPI.triggerTrain()
    if (res.code === 200) {
      ElMessage.success('训练已启动，请在模型监控中查看进度')
      loadModelStatus()
    } else {
      ElMessage.error(res.message || '启动失败')
    }
  } catch (e) {
    ElMessage.error('启动训练失败')
  } finally {
    training.value = false
  }
}

onMounted(() => {
  loadWeights()
  loadSpots()
  loadModelStatus()
})
</script>

<style scoped>
.recommend-manage {
  padding: 24px;
}

.header {
  margin-bottom: 24px;
}

.header h1 {
  font-size: 28px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0 0 8px 0;
}

.subtitle {
  color: #666;
  font-size: 14px;
  margin: 0;
}

.manage-tabs {
  background: white;
  border-radius: 12px;
  padding: 20px;
}

.config-section {
  padding: 20px 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.weight-card {
  max-width: 600px;
}

.weight-form {
  padding: 20px;
}

.weight-item {
  margin-bottom: 32px;
}

.weight-label {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
}

.label-text {
  font-size: 16px;
  font-weight: 500;
  color: #333;
}

.label-value {
  font-size: 18px;
  font-weight: 600;
  color: #409eff;
}

.weight-desc {
  color: #999;
  font-size: 13px;
  margin-top: 8px;
}

.weight-tips {
  margin: 24px 0;
}

.save-btn {
  width: 100%;
  height: 44px;
  font-size: 16px;
}

.stat-card {
  text-align: center;
}

.stat-card .stat-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  width: 50px;
  height: 50px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.stat-icon.success {
  background: #e8f8e8;
  color: #52c41a;
}

.stat-icon.info {
  background: #e6f7ff;
  color: #1890ff;
}

.stat-icon.primary {
  background: #f0f5ff;
  color: #722ed1;
}

.stat-icon.warning {
  background: #fff7e6;
  color: #fa8c16;
}

.stat-info {
  text-align: left;
}

.stat-label {
  color: #999;
  font-size: 13px;
}

.stat-value {
  font-size: 20px;
  font-weight: 600;
  color: #333;
}

.train-card {
  margin-top: 20px;
  max-width: 600px;
}

.train-action {
  text-align: center;
  padding: 20px;
}

.train-desc {
  color: #666;
  margin-bottom: 20px;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.action-btns {
  display: flex;
  gap: 8px;
}

.action-btns .el-button {
  flex: 1;
  justify-content: center;
  padding: 6px 0;
}
</style>