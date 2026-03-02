<template>
  <div class="audit-logs page-container">
    <div class="page-header">
      <el-breadcrumb separator="/">
        <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
        <el-breadcrumb-item>系统管理</el-breadcrumb-item>
        <el-breadcrumb-item>审计日志</el-breadcrumb-item>
      </el-breadcrumb>
    </div>

    <el-card>
      <div class="filter-bar">
        <el-form :inline="true" :model="filters" size="small">
          <el-form-item label="操作人">
            <el-input v-model="filters.search" placeholder="姓名/IP" clearable style="width: 180px" />
          </el-form-item>
          <el-form-item label="模块">
            <el-select v-model="filters.module" placeholder="全部模块" clearable style="width: 150px">
              <el-option label="用户管理" value="用户管理" />
              <el-option label="权限管理" value="权限管理" />
              <el-option label="工作流管理" value="工作流管理" />
              <el-option label="电子签章" value="电子签章" />
              <el-option label="教务管理" value="教务管理" />
            </el-select>
          </el-form-item>
          <el-form-item label="操作类型">
            <el-select v-model="filters.action" placeholder="全部类型" clearable style="width: 120px">
              <el-option label="创建" value="create" />
              <el-option label="更新" value="update" />
              <el-option label="删除" value="delete" />
              <el-option label="登录" value="login" />
              <el-option label="上传" value="upload" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="handleSearch">查询</el-button>
            <el-button @click="handleReset">重置</el-button>
          </el-form-item>
        </el-form>
      </div>

      <el-table :data="logs" v-loading="loading" style="width: 100%" border size="small">
        <el-table-column prop="created_at" label="操作时间" width="170" />
        <el-table-column prop="user_name" label="操作人" width="120" />
        <el-table-column prop="module" label="功能模块" width="120" />
        <el-table-column prop="action_display" label="操作类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getActionTagType(row.action)" size="small">{{ row.action_display }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="操作描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="ip_address" label="IP地址" width="130" />
        <el-table-column prop="status_code" label="状态码" width="80">
          <template #default="{ row }">
            <span :class="row.status_code >= 400 ? 'text-danger' : 'text-success'">{{ row.status_code }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="viewDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :total="pagination.total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 日志详情对话框 -->
    <el-dialog v-model="detailVisible" title="操作日志详情" width="600px">
      <div v-if="currentLog" class="log-detail">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="操作人">{{ currentLog.user_name }}</el-descriptions-item>
          <el-descriptions-item label="请求路径">{{ currentLog.path }}</el-descriptions-item>
          <el-descriptions-item label="请求方法">{{ currentLog.method }}</el-descriptions-item>
          <el-descriptions-item label="浏览器代理">{{ currentLog.user_agent }}</el-descriptions-item>
        </el-descriptions>
        <div v-if="currentLog.payload" class="json-box">
          <div class="box-label">请求负载:</div>
          <pre>{{ JSON.stringify(currentLog.payload, null, 2) }}</pre>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import api from '@/utils/api'

const loading = ref(false)
const logs = ref([])
const detailVisible = ref(false)
const currentLog = ref(null)

const filters = reactive({
  search: '',
  module: '',
  action: ''
})

const pagination = reactive({
  page: 1,
  pageSize: 20,
  total: 0
})

const fetchLogs = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      ...filters
    }
    const res = await api.get('/rbac/audit-logs/', { params })
    logs.value = res.data.results
    pagination.total = res.data.count
  } catch (e) {
    console.error('获取日志失败', e)
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  pagination.page = 1
  fetchLogs()
}

const handleReset = () => {
  Object.keys(filters).forEach(key => filters[key] = '')
  handleSearch()
}

const handleSizeChange = (val) => {
  pagination.pageSize = val
  fetchLogs()
}

const handleCurrentChange = (val) => {
  pagination.page = val
  fetchLogs()
}

const viewDetail = (log) => {
  currentLog.value = log
  detailVisible.value = true
}

const getActionTagType = (action) => {
  const map = {
    'create': 'success',
    'update': 'warning',
    'delete': 'danger',
    'login': 'info',
    'upload': 'success',
    'download': 'info'
  }
  return map[action] || 'info'
}

onMounted(fetchLogs)
</script>

<style scoped>
.filter-bar {
  margin-bottom: 20px;
}
.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}
.text-danger { color: #f56c6c; }
.text-success { color: #67c23a; }
.json-box {
  margin-top: 20px;
  .box-label { font-weight: bold; margin-bottom: 8px; }
  pre {
    background: #f8f9fa;
    padding: 10px;
    border-radius: 4px;
    font-size: 12px;
    overflow-x: auto;
  }
}
</style>
