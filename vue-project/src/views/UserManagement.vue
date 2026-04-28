<template>
  <div class="user-management">
    <div class="header">
      <h1>用户管理</h1>
      <p class="subtitle">管理系统用户，可以查看、编辑和删除用户信息</p>
    </div>

    <!-- 搜索和操作栏 -->
    <div class="toolbar">
      <div class="search-box">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索用户名或邮箱"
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

    <!-- 用户表格 -->
    <div class="table-container">
      <el-table
        :data="userList"
        v-loading="loading"
        stripe
        style="width: 100%"
        :default-sort="{ prop: 'createdAt', order: 'descending' }"
      >
        <el-table-column prop="id" label="ID" width="80" sortable />
        <el-table-column prop="username" label="用户名" width="150" />
        <el-table-column prop="email" label="邮箱" width="200" />
        <el-table-column prop="role" label="角色" width="120">
          <template #default="scope">
            <el-tag :type="scope.row.role === 'admin' ? 'danger' : 'success'" size="small">
              {{ scope.row.role === 'admin' ? '管理员' : '普通用户' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="createdAt" label="注册时间" width="180" sortable>
          <template #default="scope">
            {{ formatDate(scope.row.createdAt) }}
          </template>
        </el-table-column>
        <el-table-column prop="updatedAt" label="更新时间" width="180">
          <template #default="scope">
            {{ formatDate(scope.row.updatedAt) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="190" fixed="right">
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
                type="danger"
                size="small"
                :icon="Delete"
                @click="handleDelete(scope.row)"
                v-if="scope.row.role !== 'admin' || scope.row.id !== currentUser.id"
              >
                删除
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

    <!-- 编辑用户对话框 -->
    <el-dialog
      v-model="editDialogVisible"
      title="编辑用户"
      width="500px"
      @close="handleDialogClose"
    >
      <el-form
        ref="editFormRef"
        :model="editForm"
        :rules="editRules"
        label-width="80px"
      >
        <el-form-item label="用户名" prop="username">
          <el-input v-model="editForm.username" disabled />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="editForm.email" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="editForm.role" placeholder="请选择角色">
            <el-option label="普通用户" value="user" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item label="头像">
          <el-input v-model="editForm.avatar" placeholder="头像URL" />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="editDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="submitEdit" :loading="editLoading">
            保存
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Edit, Delete } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/authStore'
import { userAPI } from '@/api/index'

export default {
  name: 'UserManagement',
  setup() {
    // 状态管理
    const authStore = useAuthStore()
    const loading = ref(false)
    const searchKeyword = ref('')
    const currentPage = ref(1)
    const pageSize = ref(10)
    const total = ref(0)
    const userList = ref([])

    // 当前登录用户信息
    const currentUser = computed(() => authStore.getUser())

    // 编辑对话框相关
    const editDialogVisible = ref(false)
    const editLoading = ref(false)
    const editFormRef = ref()
    const editForm = reactive({
      id: null,
      username: '',
      email: '',
      role: 'user',
      avatar: ''
    })

    // 表单验证规则
    const editRules = {
      email: [
        { type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }
      ],
      role: [
        { required: true, message: '请选择角色', trigger: 'change' }
      ]
    }

    // 日期格式化
    const formatDate = (dateString) => {
      if (!dateString) return '-'
      try {
        const date = new Date(dateString)
        return date.toLocaleString('zh-CN')
      } catch (e) {
        return dateString
      }
    }

    // 获取用户列表
    const fetchUserList = async () => {
      loading.value = true
      try {
        const params = {
          page: currentPage.value,
          size: pageSize.value
        }
        const result = await userAPI.getUsers(params)

        if (result.code === 200) {
          userList.value = result.data.list || []
          total.value = result.data.total || 0
        } else {
          ElMessage.error(result.message || '获取用户列表失败')
        }
      } catch (error) {
        console.error('获取用户列表失败:', error)
        ElMessage.error('网络错误，请稍后重试')
      } finally {
        loading.value = false
      }
    }

    // 搜索处理
    const handleSearch = () => {
      currentPage.value = 1
      fetchUserList()
    }

    // 刷新列表
    const refreshList = () => {
      currentPage.value = 1
      searchKeyword.value = ''
      fetchUserList()
    }

    // 分页处理
    const handleSizeChange = (size) => {
      pageSize.value = size
      currentPage.value = 1
      fetchUserList()
    }

    const handleCurrentChange = (page) => {
      currentPage.value = page
      fetchUserList()
    }

    // 编辑用户
    const handleEdit = (row) => {
      editForm.id = row.id
      editForm.username = row.username
      editForm.email = row.email || ''
      editForm.role = row.role || 'user'
      editForm.avatar = row.avatar || ''
      editDialogVisible.value = true
    }

    // 提交编辑
    const submitEdit = async () => {
      try {
        const valid = await editFormRef.value.validate()
        if (!valid) return

        editLoading.value = true
        const result = await userAPI.updateUser(editForm.id, {
          email: editForm.email,
          role: editForm.role,
          avatar: editForm.avatar
        })

        if (result.code === 200) {
          ElMessage.success('用户信息更新成功')
          editDialogVisible.value = false
          fetchUserList() // 刷新列表
        } else {
          ElMessage.error(result.message || '更新失败')
        }
      } catch (error) {
        console.error('更新用户失败:', error)
        ElMessage.error('更新失败，请稍后重试')
      } finally {
        editLoading.value = false
      }
    }

    // 删除用户
    const handleDelete = (row) => {
      ElMessageBox.confirm(
        `确定要删除用户 "${row.username}" 吗？此操作不可恢复。`,
        '确认删除',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        }
      ).then(async () => {
        try {
          const result = await userAPI.deleteUser(row.id)
          if (result.code === 200) {
            ElMessage.success('用户删除成功')
            fetchUserList() // 刷新列表
          } else {
            ElMessage.error(result.message || '删除失败')
          }
        } catch (error) {
          console.error('删除用户失败:', error)
          ElMessage.error('删除失败，请稍后重试')
        }
      }).catch(() => {
        // 用户取消删除
      })
    }

    // 对话框关闭处理
    const handleDialogClose = () => {
      editFormRef.value?.resetFields()
      editForm.id = null
    }

    // 组件挂载时加载数据
    onMounted(() => {
      // 先刷新状态，确保获取最新的用户信息
      authStore.checkAuth()

      // 检查是否是管理员
      if (!authStore.isAdmin()) {
        ElMessage.error('无权访问管理员页面')
        return
      }
      fetchUserList()
    })

    return {
      // 图标
      Search,
      Refresh,
      Edit,
      Delete,

      // 状态
      loading,
      searchKeyword,
      currentPage,
      pageSize,
      total,
      userList,
      currentUser,

      // 编辑对话框
      editDialogVisible,
      editLoading,
      editFormRef,
      editForm,
      editRules,

      // 方法
      formatDate,
      handleSearch,
      refreshList,
      handleSizeChange,
      handleCurrentChange,
      handleEdit,
      submitEdit,
      handleDelete,
      handleDialogClose
    }
  }
}
</script>

<style scoped>
.user-management {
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

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.action-cell {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8px;
}
</style>