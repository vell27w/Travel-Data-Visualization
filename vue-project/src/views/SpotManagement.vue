<template>
  <div class="spot-management">
    <div class="header">
      <h1>景点管理</h1>
      <p class="subtitle">管理系统景点数据</p>
    </div>

    <!-- 搜索和操作栏 -->
    <div class="toolbar">
      <div class="search-box">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索景点名称"
          clearable
          @clear="handleSearch"
          @keyup.enter="handleSearch"
          style="width: 300px"
        >
          <template #append>
            <el-button :icon="Search" @click="handleSearch" />
          </template>
        </el-input>
      </div>
      <div class="actions">
        <el-button type="primary" :icon="Refresh" @click="refreshList">刷新</el-button>
      </div>
    </div>

    <!-- 景点表格 -->
    <div class="table-container">
      <el-table
        :data="spotsList"
        v-loading="loading"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="景点名称" min-width="150" />
        <el-table-column prop="province" label="省份" width="100" />
        <el-table-column prop="city" label="城市" width="100" />
        <el-table-column prop="level" label="级别" width="100" />
        <el-table-column prop="price" label="门票" width="80">
          <template #default="scope">
            {{ scope.row.isFree ? '免费' : (scope.row.price ? '¥' + scope.row.price : '-') }}
          </template>
        </el-table-column>
        <el-table-column prop="rating" label="评分" width="80" />
        <el-table-column label="状态" width="90">
          <template #default="scope">
            <el-tag :type="getStatusType(scope.row)" size="small" effect="plain">
              {{ getStatusText(scope.row) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="scope">
            <div class="action-cell">
              <el-button
                type="primary"
                size="small"
                :icon="Edit"
                @click="handleEdit(scope.row)"
              >
                编辑
              </el-button>
              <el-button
                :type="scope.row.status === 'inactive' ? 'success' : 'warning'"
                size="small"
                @click="handleToggleStatus(scope.row)"
              >
                {{ scope.row.status === 'inactive' ? '上架' : '下架' }}
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 30, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          :total="total"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </div>

    <!-- 编辑景点对话框 -->
    <el-dialog
      v-model="editDialogVisible"
      title="编辑景点"
      width="700px"
      @close="handleDialogClose"
    >
      <el-form
        ref="editFormRef"
        :model="editForm"
        :rules="editRules"
        label-width="100px"
      >
        <el-form-item label="景点名称" prop="name">
          <el-input v-model="editForm.name" />
        </el-form-item>
        <el-form-item label="级别" prop="level">
          <el-select v-model="editForm.level" placeholder="请选择级别" clearable style="width: 100%">
            <el-option label="A级" value="A" />
            <el-option label="AA级" value="AA" />
            <el-option label="AAA级" value="AAA" />
            <el-option label="AAAA级" value="AAAA" />
            <el-option label="AAAAA级" value="AAAAA" />
          </el-select>
        </el-form-item>
        <el-form-item label="门票价格">
          <div style="display: flex; gap: 10px; align-items: center;">
            <el-switch v-model="editForm.isFree" active-text="免费" inactive-text="收费" />
            <el-input-number
              v-model="editForm.price"
              :min="0"
              :max="9999"
              :precision="2"
              :disabled="editForm.isFree"
              placeholder="价格"
              style="width: 140px"
            />
          </div>
        </el-form-item>
        <el-form-item label="开放时间">
          <el-input v-model="editForm.openingHours" placeholder="例如：08:00-17:30" />
        </el-form-item>
        <el-form-item label="景点介绍">
          <el-input
            v-model="editForm.introduction"
            type="textarea"
            :rows="4"
            placeholder="请输入景点介绍文字..."
          />
        </el-form-item>
        <el-form-item label="评分" prop="rating">
          <el-input-number v-model="editForm.rating" :min="0" :max="5" :step="0.1" :precision="1" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="editDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleUpdate" :loading="editLoading">
            保存
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Edit } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/authStore'
import api from '@/api'
import { spotAPI } from '@/api/admin'

export default {
  name: 'SpotManagement',
  setup() {
    const authStore = useAuthStore()
    const loading = ref(false)
    const searchKeyword = ref('')
    const currentPage = ref(1)
    const pageSize = ref(10)
    const total = ref(0)
    const spotsList = ref([])

    // 编辑对话框状态
    const editDialogVisible = ref(false)
    const editLoading = ref(false)
    const editFormRef = ref()
    const editForm = reactive({
      id: null,
      name: '',
      level: '',
      price: null,
      isFree: false,
      openingHours: '',
      introduction: '',
      rating: null
    })

    // 表单验证规则
    const editRules = {
      name: [
        { required: true, message: '请输入景点名称', trigger: 'blur' }
      ]
    }

    const fetchSpotsList = async () => {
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
          // 为每条数据添加 status 字段（默认为上架）
          const list = (result.data.list || []).map(item => ({
            ...item,
            status: item.status || 'active'
          }))
          spotsList.value = list
          total.value = result.data.total || 0
        } else {
          ElMessage.error(result.message || '获取景点列表失败')
        }
      } catch (error) {
        console.error('获取景点列表失败:', error)
        ElMessage.error('网络错误，请稍后重试')
      } finally {
        loading.value = false
      }
    }

    // 状态显示辅助
    const getStatusType = (row) => row.status === 'inactive' ? 'danger' : 'success'
    const getStatusText = (row) => row.status === 'inactive' ? '已下架' : '上架中'

    const handleSearch = () => {
      currentPage.value = 1
      fetchSpotsList()
    }

    const refreshList = () => {
      currentPage.value = 1
      searchKeyword.value = ''
      fetchSpotsList()
    }

    const handleSizeChange = (size) => {
      pageSize.value = size
      currentPage.value = 1
      fetchSpotsList()
    }

    const handleCurrentChange = (page) => {
      currentPage.value = page
      fetchSpotsList()
    }

    // 打开编辑对话框
    const handleEdit = (row) => {
      editForm.id = row.id
      editForm.name = row.name || ''
      editForm.level = row.level || ''
      editForm.price = row.price ?? null
      editForm.isFree = row.isFree || false
      editForm.openingHours = row.openingHours || ''
      editForm.introduction = row.introduction || ''
      editForm.rating = row.rating ?? null
      editDialogVisible.value = true
    }

    // 提交编辑
    const handleUpdate = async () => {
      try {
        const valid = await editFormRef.value.validate()
        if (!valid) return

        editLoading.value = true
        const result = await spotAPI.updateSpot(editForm.id, {
          name: editForm.name,
          level: editForm.level,
          price: editForm.isFree ? 0 : editForm.price,
          isFree: editForm.isFree,
          openingHours: editForm.openingHours,
          introduction: editForm.introduction,
          rating: editForm.rating
        })
        if (result.code === 200) {
          ElMessage.success('景点信息更新成功')
          editDialogVisible.value = false
          fetchSpotsList()
        } else {
          ElMessage.error(result.message || '更新失败')
        }
      } catch (error) {
        ElMessage.error('更新失败，请稍后重试')
      } finally {
        editLoading.value = false
      }
    }

    // 切换上架/下架状态
    const handleToggleStatus = async (row) => {
      const newStatus = row.status === 'inactive' ? 'active' : 'inactive'
      const actionText = newStatus === 'inactive' ? '下架' : '上架'

      try {
        await ElMessageBox.confirm(
          `确定要${actionText}景点 "${row.name}" 吗？`,
          '确认操作',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
        )

        // 先更新本地状态
        row.status = newStatus

        // 调用后端接口（失败时回滚）
        try {
          await spotAPI.toggleSpotStatus(row.id, newStatus)
          ElMessage.success(`景点已${actionText}`)
        } catch {
          row.status = newStatus === 'inactive' ? 'active' : 'inactive'
          ElMessage.warning('后端接口暂未实现，状态仅在前端生效')
        }
      } catch {
        // 用户取消操作
      }
    }

    // 对话框关闭
    const handleDialogClose = () => {
      editFormRef.value?.resetFields()
      editForm.id = null
    }

    onMounted(() => {
      if (!authStore.isAdmin()) {
        ElMessage.error('无权访问管理员页面')
        return
      }
      fetchSpotsList()
    })

    return {
      Search,
      Refresh,
      Edit,
      loading,
      searchKeyword,
      currentPage,
      pageSize,
      total,
      spotsList,
      editDialogVisible,
      editLoading,
      editFormRef,
      editForm,
      editRules,
      handleSearch,
      refreshList,
      handleSizeChange,
      handleCurrentChange,
      handleEdit,
      handleUpdate,
      handleToggleStatus,
      handleDialogClose,
      getStatusType,
      getStatusText
    }
  }
}
</script>

<style scoped>
.spot-management {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: calc(100vh - 64px);
}

.header {
  margin-bottom: 20px;
}

.header h1 {
  margin: 0;
  font-size: 24px;
  color: #333;
}

.subtitle {
  margin: 5px 0 0;
  font-size: 14px;
  color: #666;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 20px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.search-box {
  display: flex;
  gap: 10px;
}

.actions {
  display: flex;
  gap: 10px;
}

.table-container {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}

.action-cell {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
</style>
