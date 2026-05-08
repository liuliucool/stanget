<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api'

// ---------- Types ----------
interface Collector {
  name: string
  display_name: string
  category: string
  enabled: boolean
  description: string
  fields: string[]
  params_schema: Record<string, ParamSchema>
  last_run: string | null
  last_count: number | null
  status: 'ok' | 'error' | 'idle'
}

interface ParamSchema {
  type: string
  description: string
  default?: any
  enum?: string[]
}

interface CollectLog {
  time: string
  collector: string
  target: string
  status: 'ok' | 'error'
  count: number
  duration: number
  error: string | null
}

interface Stats {
  total_collectors: number
  enabled_collectors: number
  today_runs: number
  total_records: number
}

// ---------- State ----------
const collectors = ref<Collector[]>([])
const logs = ref<CollectLog[]>([])
const stats = ref<Stats>({ total_collectors: 0, enabled_collectors: 0, today_runs: 0, total_records: 0 })
const activeTab = ref('')
const runningMap = ref<Record<string, boolean>>({})
const runAllLoading = ref(false)
const configDialogVisible = ref(false)
const configTarget = ref<Collector | null>(null)
const configParams = ref<Record<string, any>>({})
const configRunning = ref(false)

const categoryTabs = [
  { key: '', label: '全部' },
  { key: 'core_stock_apis', label: '行情数据' },
  { key: 'fundamental_data', label: '基本面' },
  { key: 'news_data', label: '新闻' },
  { key: 'a_share_special', label: '特色数据' },
  { key: 'sentiment_data', label: '情绪数据' },
]

// ---------- Computed ----------
const filteredCollectors = computed(() => {
  if (!activeTab.value) return collectors.value
  return collectors.value.filter(c => c.category === activeTab.value)
})

// ---------- API ----------
async function fetchCollectors() {
  try {
    const { data } = await api.get('/collectors')
    collectors.value = data
  } catch { /* ignore */ }
}

async function fetchLogs() {
  try {
    const { data } = await api.get('/collectors/logs', { params: { limit: 20 } })
    logs.value = data
  } catch { /* ignore */ }
}

async function fetchStats() {
  try {
    const { data } = await api.get('/collectors/stats')
    stats.value = data
  } catch { /* ignore */ }
}

async function runCollector(name: string, force = false) {
  runningMap.value[name] = true
  try {
    await api.post(`/collectors/${name}/run`, { force, params: {} })
    ElMessage.success(`${name} 采集完成`)
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || `${name} 采集失败`)
  } finally {
    runningMap.value[name] = false
  }
}

async function runAll() {
  runAllLoading.value = true
  try {
    await api.post('/collectors/run-all')
    ElMessage.success('全部采集完成')
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '全部采集失败')
  } finally {
    runAllLoading.value = false
  }
}

async function submitConfig(force: boolean) {
  if (!configTarget.value) return
  configRunning.value = true
  try {
    await api.post(`/collectors/${configTarget.value.name}/run`, { force, params: configParams.value })
    ElMessage.success(`${configTarget.value.name} 采集完成`)
    configDialogVisible.value = false
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '采集失败')
  } finally {
    configRunning.value = false
  }
}

// ---------- Helpers ----------
function statusTag(status: string) {
  if (status === 'ok') return { type: 'success', text: '正常' }
  if (status === 'error') return { type: 'danger', text: '异常' }
  return { type: 'info', text: '未运行' }
}

function categoryLabel(key: string): string {
  const map: Record<string, string> = {
    core_stock_apis: '行情数据',
    fundamental_data: '基本面',
    news_data: '新闻',
    a_share_special: '特色数据',
    sentiment_data: '情绪数据',
  }
  return map[key] || key
}

function formatRecords(n: number | null) {
  if (n == null) return '--'
  if (n >= 1000000) return (n / 1000000).toFixed(1) + 'M'
  if (n >= 1000) return (n / 1000).toFixed(1) + 'K'
  return String(n)
}

function openConfig(collector: Collector) {
  configTarget.value = collector
  // Build default param values from schema
  const defaults: Record<string, any> = {}
  for (const [key, schema] of Object.entries(collector.params_schema || {})) {
    defaults[key] = schema.default ?? ''
  }
  configParams.value = defaults
  configDialogVisible.value = true
}

async function refreshAll() {
  await Promise.all([fetchCollectors(), fetchLogs(), fetchStats()])
}

onMounted(() => {
  refreshAll()
})
</script>

<template>
  <div class="data-collect-page">
    <!-- Header -->
    <div class="page-header">
      <h2 class="page-title">数据采集管理</h2>
      <el-button type="primary" :loading="runAllLoading" @click="runAll">全部采集</el-button>
    </div>

    <!-- Stats Cards -->
    <div class="stats-cards">
      <div class="stat-card">
        <div class="stat-value">{{ stats.total_collectors }}</div>
        <div class="stat-label">总采集器</div>
      </div>
      <div class="stat-card">
        <div class="stat-value" style="color:#3fb950;">{{ stats.enabled_collectors }}</div>
        <div class="stat-label">启用</div>
      </div>
      <div class="stat-card">
        <div class="stat-value" style="color:#58a6ff;">{{ stats.today_runs }}</div>
        <div class="stat-label">今日采集</div>
      </div>
      <div class="stat-card">
        <div class="stat-value" style="color:#d2a8ff;">{{ formatRecords(stats.total_records) }}</div>
        <div class="stat-label">数据量</div>
      </div>
    </div>

    <!-- Category Tabs -->
    <div class="category-tabs">
      <el-button
        v-for="tab in categoryTabs"
        :key="tab.key"
        :type="activeTab === tab.key ? 'primary' : 'default'"
        size="small"
        @click="activeTab = tab.key"
      >{{ tab.label }}</el-button>
    </div>

    <!-- Collectors Table -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:20px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">采集器列表</span></template>
      <el-table :data="filteredCollectors" stripe style="width:100%;" max-height="600" :header-cell-style="{ background:'#0d1117',color:'#c9d1d9',borderColor:'#30363d' }" :cell-style="{ background:'#161b22',color:'#c9d1d9',borderColor:'#30363d' }">
        <el-table-column type="expand">
          <template #default="{ row }">
            <div style="padding:16px;">
              <p style="color:#c9d1d9;margin-bottom:12px;">{{ row.description || '暂无描述' }}</p>
              <div>
                <span style="color:#8b949e;margin-right:8px;">采集字段：</span>
                <el-tag
                  v-for="field in (row.fields || [])"
                  :key="field"
                  size="small"
                  style="margin:2px;"
                  type="info"
                >{{ field }}</el-tag>
                <span v-if="!row.fields || row.fields.length === 0" style="color:#8b949e;">无</span>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="display_name" label="名称" min-width="160">
          <template #default="{ row }">
            {{ row.display_name || row.name }}
          </template>
        </el-table-column>
        <el-table-column label="分类" min-width="100">
          <template #default="{ row }">
            {{ categoryLabel(row.category) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status).type as any" size="small">{{ statusTag(row.status).text }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="最后采集" min-width="150">
          <template #default="{ row }">
            <span style="font-size:13px;">{{ row.last_run || '--' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="条数" width="80">
          <template #default="{ row }">
            {{ formatRecords(row.last_count) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" :loading="runningMap[row.name]" @click="runCollector(row.name)">采集</el-button>
            <el-button size="small" @click="openConfig(row)">配置</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- Logs Table -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">采集日志</span></template>
      <el-table :data="logs" stripe style="width:100%;" max-height="400" :header-cell-style="{ background:'#0d1117',color:'#c9d1d9',borderColor:'#30363d' }" :cell-style="{ background:'#161b22',color:'#c9d1d9',borderColor:'#30363d' }">
        <el-table-column prop="time" label="时间" min-width="180">
          <template #default="{ row }">
            <span style="font-size:13px;">{{ row.time }}</span>
          </template>
        </el-table-column>
        <el-table-column label="采集器" min-width="200">
          <template #default="{ row }">
            {{ row.collector }}<span v-if="row.target" style="color:#8b949e;">({{ row.target }})</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'ok' ? 'success' : 'danger'" size="small">{{ row.status === 'ok' ? '成功' : '失败' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="条数" width="80">
          <template #default="{ row }">{{ row.count }}</template>
        </el-table-column>
        <el-table-column label="耗时" width="80">
          <template #default="{ row }">{{ row.duration }}s</template>
        </el-table-column>
        <el-table-column label="错误" min-width="200">
          <template #default="{ row }">
            <span v-if="row.error" style="color:#f85149;font-size:13px;">{{ row.error }}</span>
            <span v-else style="color:#8b949e;">--</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- Config Dialog -->
    <el-dialog
      v-model="configDialogVisible"
      :title="configTarget ? `${configTarget.name} - 配置` : '配置'"
      width="90%"
      :close-on-click-modal="false"
    >
      <div v-if="configTarget">
        <p v-if="configTarget.description" style="color:#8b949e;margin-bottom:16px;">{{ configTarget.description }}</p>
        <el-form label-position="top">
          <el-form-item
            v-for="(schema, key) in configTarget.params_schema"
            :key="key"
            :label="schema.description || String(key)"
          >
            <!-- Enum -> el-select -->
            <el-select
              v-if="schema.enum"
              v-model="configParams[key]"
              style="width:100%;"
              :placeholder="'请选择'"
            >
              <el-option v-for="opt in schema.enum" :key="opt" :label="opt" :value="opt" />
            </el-select>
            <!-- String -> el-input -->
            <el-input
              v-else
              v-model="configParams[key]"
              :placeholder="schema.default != null ? String(schema.default) : ''"
            />
          </el-form-item>
        </el-form>
        <el-alert
          type="warning"
          :closable="false"
          show-icon
          style="margin-top:12px;background:#1c1917;border-color:#92400e;"
        >
          <template #title>
            <span style="color:#fbbf24;">强制同步会覆盖已有数据</span>
          </template>
        </el-alert>
      </div>
      <template #footer>
        <el-button @click="configDialogVisible = false">取消</el-button>
        <el-button type="warning" :loading="configRunning" @click="submitConfig(false)">增量同步</el-button>
        <el-button type="danger" :loading="configRunning" @click="submitConfig(true)">强制全量同步</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.data-collect-page {
  width: 100%;
  max-width: 100%;
  box-sizing: border-box;
}
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 12px;
}
.page-title {
  color: #c9d1d9;
  margin: 0;
  font-size: 20px;
}
.stats-cards {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 20px;
}
.stat-card {
  background: #161b22;
  border: 1px solid #30363d;
  border-radius: 8px;
  padding: 20px;
  text-align: center;
  flex: 1;
  min-width: 180px;
}
.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #c9d1d9;
  line-height: 1.2;
}
.stat-label {
  font-size: 13px;
  color: #8b949e;
  margin-top: 6px;
}
.category-tabs {
  margin-bottom: 16px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
