<script setup lang="ts">
import { ref, computed, onMounted, nextTick, onUnmounted } from 'vue'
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

// Stock search
const stockSearchResults = ref<Array<{symbol: string, name: string, market: string}>>([])
const stockSearchLoading = ref(false)
let stockSearchTimer: ReturnType<typeof setTimeout> | null = null

// Sync suggestions
const suggestions = ref<any[]>([])

// Main tabs
const mainTab = ref('collectors')

// Data management
const dataTables = ref<any[]>([])
const backups = ref<any[]>([])
const importTarget = ref('')
const importFile = ref<File | null>(null)

// System configs
const configs = ref<any[]>([])

// WebSocket / progress / streaming logs
const ws = ref<WebSocket | null>(null)
const collecting = ref(false)
const collectorProgress = ref<Record<string, { current: number; total: number; symbol: string }>>({})
const streamLogs = ref<Array<{ time: string; level: string; collector: string; message: string }>>([])
const logEnd = ref<HTMLElement | null>(null)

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

function isPerStockCollector(collector: any): boolean {
  return collector?.params_schema && 'symbol' in collector.params_schema
}

const statsCards = computed(() => [
  { label: '采集器总数', value: collectors.value.length, sub: `启用: ${collectors.value.filter(c => c.enabled).length}` },
  { label: '数据记录', value: stats.value.total_records?.toLocaleString() || '0', sub: `数据库: ${(stats.value as any).db_size_mb || 0} MB` },
  { label: '今日采集', value: stats.value.today_runs || 0, sub: `成功率: ${(stats.value as any).today_success_rate || 0}%` },
  { label: '同步建议', value: suggestions.value.length, sub: suggestions.value.filter(s => s.level === 'critical').length > 0 ? `${suggestions.value.filter(s => s.level === 'critical').length} 项紧急` : '数据正常' },
])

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

async function fetchSuggestions() {
  try {
    const { data } = await api.get('/collectors/suggestions')
    suggestions.value = data
  } catch { /* ignore */ }
}

async function fetchDataTables() {
  try {
    const { data } = await api.get('/data/tables')
    dataTables.value = data
  } catch { /* ignore */ }
}

async function fetchBackups() {
  try {
    const { data } = await api.get('/collectors/backups')
    backups.value = data
  } catch { /* ignore */ }
}

async function fetchConfigs() {
  try {
    const { data } = await api.get('/collectors/config')
    configs.value = data
  } catch { /* ignore */ }
}

async function runCollector(name: string, force = false) {
  runningMap.value[name] = true
  try {
    const collector = collectors.value.find(c => c.name === name)
    if (isPerStockCollector(collector)) {
      await api.post(`/collectors/${name}/run-batch`, { params: {}, force })
    } else {
      await api.post(`/collectors/${name}/run`, { force, params: {} })
    }
    ElMessage.success(`${name} 同步完成`)
    await refreshAll()
  } catch (e: any) {
    // Error will appear in WebSocket log stream
    console.error(`${name} failed:`, e)
  } finally {
    runningMap.value[name] = false
  }
}

async function runCollectorBatchForce(name: string) {
  runningMap.value[name] = true
  try {
    await api.post(`/collectors/${name}/run-batch`, { params: {}, force: true })
    ElMessage.success(`${name} 全市场覆盖同步完成`)
    await refreshAll()
  } catch (e: any) {
    // Error will appear in WebSocket log stream
    console.error(`${name} batch force failed:`, e)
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
    // Error will appear in WebSocket log stream
    console.error('runAll failed:', e)
  } finally {
    runAllLoading.value = false
  }
}

async function submitConfig(force: boolean) {
  if (!configTarget.value) return
  configRunning.value = true
  try {
    if (isPerStockCollector(configTarget.value)) {
      const { data } = await api.post(`/collectors/${configTarget.value.name}/run-batch`, { params: configParams.value, force })
      ElMessage.success(`批量采集已启动，共 ${data.total} 只股票`)
    } else {
      await api.post(`/collectors/${configTarget.value.name}/run`, { force, params: configParams.value })
      ElMessage.success(`${configTarget.value.name} 采集完成`)
    }
    configDialogVisible.value = false
    await refreshAll()
  } catch (e: any) {
    // Error will appear in WebSocket log stream
    console.error('submitConfig failed:', e)
  } finally {
    configRunning.value = false
  }
}

async function smartSync(name: string) {
  runningMap.value[name] = true
  try {
    await api.post(`/collectors/${name}/smart-sync`, { params: {} })
    ElMessage.success(`${name} 智能同步完成`)
    await refreshAll()
  } catch (e: any) {
    console.error(`${name} smart sync failed:`, e)
  } finally {
    runningMap.value[name] = false
  }
}

async function submitSmartSync() {
  if (!configTarget.value) return
  configRunning.value = true
  try {
    await api.post(`/collectors/${configTarget.value.name}/smart-sync`, { params: configParams.value })
    ElMessage.success(`${configTarget.value.name} 智能同步完成`)
    configDialogVisible.value = false
    await refreshAll()
  } catch (e: any) {
    console.error(`${configTarget.value.name} smart sync failed:`, e)
  } finally {
    configRunning.value = false
  }
}

// ---------- Data Management ----------
function exportTable(table: string, format: string) {
  const url = `/api/data/export/${table}?format=${format}`
  const token = localStorage.getItem('token')
  fetch(url, { headers: { Authorization: `Bearer ${token}` } })
    .then(r => r.blob())
    .then(blob => {
      const url2 = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url2
      a.download = `${table}.${format}`
      a.click()
      URL.revokeObjectURL(url2)
    })
}

function handleImportFile(file: any) {
  importFile.value = file.raw
}

async function importData() {
  if (!importFile.value || !importTarget.value) return
  const formData = new FormData()
  formData.append('file', importFile.value)
  try {
    await api.post(`/data/import/${importTarget.value}`, formData)
    ElMessage.success('导入成功')
    fetchDataTables()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '导入失败')
  }
}

async function restoreBackup(table: string) {
  try {
    await api.post(`/collectors/${table}/restore`)
    ElMessage.success('恢复成功')
    fetchDataTables()
    fetchBackups()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '恢复失败')
  }
}

async function deleteBackup(table: string) {
  try {
    await api.delete(`/collectors/backups/${table}`)
    ElMessage.success('删除成功')
    fetchBackups()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}

// ---------- Config Management ----------
async function saveConfig(cfg: any) {
  try {
    await api.put(`/collectors/config/${cfg.key}`, { value: cfg.value })
    ElMessage.success('配置已保存')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  }
}

async function resetConfig() {
  try {
    await api.post('/collectors/config/reset')
    ElMessage.success('配置已重置')
    fetchConfigs()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '重置失败')
  }
}

// ---------- Cancel ----------
async function cancelAll() {
  try {
    await api.post('/collectors/cancel-all')
    ElMessage.success('已发送终止信号')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '终止失败')
  }
}

async function cancelCollector(name: string) {
  try {
    await api.post(`/collectors/${name}/cancel`)
    ElMessage.success(`已发送终止信号: ${name}`)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '终止失败')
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
  stockSearchResults.value = []
  configDialogVisible.value = true
}

async function searchStock(query: string, cb: (results: any[]) => void) {
  if (!query) {
    stockSearchResults.value = []
    cb([])
    return
  }
  if (stockSearchTimer) clearTimeout(stockSearchTimer)
  stockSearchTimer = setTimeout(async () => {
    stockSearchLoading.value = true
    try {
      const { data } = await api.get('/collectors/stock-search', { params: { q: query } })
      stockSearchResults.value = data
      cb(data)
    } catch {
      stockSearchResults.value = []
      cb([])
    } finally {
      stockSearchLoading.value = false
    }
  }, 300)
}

function onStockSelect(item: {symbol: string, name: string}) {
  configParams.value.symbol = item.symbol
}

async function refreshAll() {
  await Promise.all([fetchCollectors(), fetchLogs(), fetchStats(), fetchSuggestions(), fetchDataTables(), fetchBackups(), fetchConfigs()])
}

// ---------- WebSocket ----------
function connectWS() {
  try {
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    ws.value = new WebSocket(`${protocol}//${location.host}/ws/collectors`)
    ws.value.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type === 'progress') {
          collecting.value = true
          collectorProgress.value[data.collector] = {
            current: data.current,
            total: data.total,
            symbol: data.symbol || '',
          }
        } else if (data.type === 'log') {
          streamLogs.value.push({
            time: new Date().toLocaleTimeString(),
            level: data.level || 'info',
            collector: data.collector || '',
            message: data.message || '',
          })
          nextTick(() => logEnd.value?.scrollIntoView({ behavior: 'smooth' }))
        } else if (data.type === 'complete') {
          delete collectorProgress.value[data.collector]
          if (Object.keys(collectorProgress.value).length === 0) {
            collecting.value = false
          }
          streamLogs.value.push({
            time: new Date().toLocaleTimeString(),
            level: 'info',
            collector: data.collector || '',
            message: `采集完成: ${data.completed}/${data.total}, 失败: ${data.failed}`,
          })
          nextTick(() => logEnd.value?.scrollIntoView({ behavior: 'smooth' }))
          refreshAll()
        }
      } catch { /* ignore parse errors */ }
    }
    ws.value.onclose = () => {
      setTimeout(connectWS, 3000)
    }
    ws.value.onerror = () => {
      ws.value?.close()
    }
  } catch { /* ignore */ }
}

onMounted(() => {
  refreshAll()
  connectWS()
})

onUnmounted(() => {
  if (ws.value) {
    ws.value.onclose = null
    ws.value.close()
    ws.value = null
  }
})
</script>

<template>
  <div class="data-collect-page">
    <!-- Header -->
    <div class="page-header">
      <div style="display:flex;align-items:center;gap:12px;">
        <h2 class="page-title">数据采集管理</h2>
        <el-button v-if="collecting" type="danger" plain size="small" @click="cancelAll">终止全部</el-button>
      </div>
      <el-button type="primary" :loading="runAllLoading" @click="runAll" :disabled="collecting">全部采集</el-button>
    </div>

    <!-- Enhanced Stats Cards -->
    <div style="display:flex;flex-wrap:wrap;gap:16px;margin-bottom:16px;">
      <div v-for="card in statsCards" :key="card.label"
           style="flex:1;min-width:180px;background:#161b22;border:1px solid #30363d;border-radius:8px;padding:16px;">
        <div style="color:#8b949e;font-size:12px;margin-bottom:4px;">{{ card.label }}</div>
        <div style="color:#c9d1d9;font-size:24px;font-weight:bold;">{{ card.value }}</div>
        <div v-if="card.sub" style="color:#8b949e;font-size:11px;margin-top:2px;">{{ card.sub }}</div>
      </div>
    </div>

    <!-- Sync Suggestions -->
    <div v-if="suggestions.length > 0" style="margin:16px 0;">
      <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px;">
        <span style="color:#f0883e;font-weight:bold;">同步建议</span>
        <el-tag size="small" type="warning">{{ suggestions.length }}</el-tag>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;">
        <div v-for="s in suggestions" :key="s.table"
             style="background:#161b22;border:1px solid #30363d;border-radius:6px;padding:10px 14px;display:flex;align-items:center;gap:10px;flex:1;min-width:280px;">
          <div style="width:8px;height:8px;border-radius:50%;flex-shrink:0;"
               :style="{background: s.level === 'critical' ? '#f85149' : s.level === 'warning' ? '#f0883e' : '#58a6ff'}"></div>
          <div style="flex:1;">
            <div style="color:#c9d1d9;font-size:13px;">{{ s.collector_display || s.table }}</div>
            <div style="color:#8b949e;font-size:11px;">{{ s.reason }}</div>
          </div>
          <el-button size="small" type="primary" plain @click="s.collector && runCollector(s.collector, false)"
                     :disabled="!s.collector">
            同步
          </el-button>
        </div>
      </div>
    </div>

    <!-- Main Tabs -->
    <el-tabs v-model="mainTab" style="margin-top:16px;">
      <!-- Tab 1: Collectors -->
      <el-tab-pane label="采集器" name="collectors">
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
              <el-tag v-if="collectorProgress[row.name] || runningMap[row.name]" type="warning" size="small">运行中</el-tag>
              <el-tag v-else :type="statusTag(row.status).type as any" size="small">{{ statusTag(row.status).text }}</el-tag>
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
          <el-table-column label="操作" width="400" fixed="right">
            <template #default="{ row }">
              <div style="display:flex;gap:4px;flex-wrap:wrap;">
                <template v-if="isPerStockCollector(row)">
                  <el-button size="small" type="success" plain
                             @click="smartSync(row.name)" :loading="runningMap[row.name]">
                    智能增量同步
                  </el-button>
                  <el-button size="small" type="primary" plain @click="openConfig(row)">
                    自定义同步
                  </el-button>
                  <el-button size="small" type="warning" plain
                             @click="runCollector(row.name, false)" :loading="runningMap[row.name]">
                    全市场增量同步
                  </el-button>
                  <el-button size="small" type="danger" plain
                             @click="runCollectorBatchForce(row.name)" :loading="runningMap[row.name]">
                    全市场覆盖同步
                  </el-button>
                </template>
                <template v-else>
                  <el-button size="small" type="success" plain
                             @click="smartSync(row.name)" :loading="runningMap[row.name]">
                    智能增量同步
                  </el-button>
                  <el-button size="small" type="primary" plain @click="openConfig(row)">
                    自定义同步
                  </el-button>
                  <el-button size="small" type="danger" plain
                             @click="runCollector(row.name, true)" :loading="runningMap[row.name]">
                    覆盖同步
                  </el-button>
                </template>
                <el-button v-if="collectorProgress[row.name]" size="small" type="warning" plain
                           @click="cancelCollector(row.name)">终止</el-button>
              </div>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- Tab 2: Logs -->
      <el-tab-pane label="采集日志" name="logs">
        <!-- Per-collector Progress Bars -->
        <div v-if="collecting" style="margin:0 0 16px 0;">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
            <span style="color:#58a6ff;font-weight:bold;">采集进度</span>
            <el-button size="small" type="danger" plain @click="cancelAll">终止全部</el-button>
          </div>

          <div v-for="(prog, colName) in collectorProgress" :key="colName"
               style="margin-bottom:8px;background:#161b22;border:1px solid #30363d;border-radius:6px;padding:10px 14px;">
            <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
              <span style="color:#c9d1d9;font-size:13px;">{{ colName }}</span>
              <div style="display:flex;align-items:center;gap:8px;">
                <span style="color:#8b949e;font-size:12px;">{{ prog.current }}/{{ prog.total }}</span>
                <el-button size="small" type="danger" plain @click="cancelCollector(String(colName))" style="padding:2px 8px;">终止</el-button>
              </div>
            </div>
            <el-progress :percentage="Math.round((prog.current / prog.total) * 100)" :stroke-width="14" :text-inside="true" />
            <div style="color:#8b949e;font-size:11px;margin-top:2px;">当前: {{ prog.symbol }}</div>
          </div>
        </div>

        <!-- Real-time Log Stream -->
        <div v-if="collecting || streamLogs.length > 0"
             style="background:#0d1117;border:1px solid #30363d;border-radius:6px;padding:12px;max-height:300px;overflow-y:auto;margin-bottom:16px;">
          <div style="color:#58a6ff;font-weight:bold;margin-bottom:8px;">实时日志</div>
          <div v-for="(log, i) in streamLogs" :key="i"
               :style="{color: log.level === 'error' ? '#f85149' : '#8b949e', 'font-size': '12px', 'line-height': '1.8'}">
            <span style="color:#58a6ff;">[{{ log.time }}]</span>
            <span :style="{color: log.level === 'error' ? '#f85149' : '#7ee787'}">[{{ log.collector }}]</span>
            {{ log.message }}
          </div>
          <div ref="logEnd"></div>
        </div>

        <!-- History Logs Table -->
        <el-table :data="logs" stripe style="width:100%;" max-height="600" :header-cell-style="{ background:'#0d1117',color:'#c9d1d9',borderColor:'#30363d' }" :cell-style="{ background:'#161b22',color:'#c9d1d9',borderColor:'#30363d' }">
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
      </el-tab-pane>

      <!-- Tab 3: Data Management -->
      <el-tab-pane label="数据管理" name="data">
        <div style="display:flex;flex-wrap:wrap;gap:16px;">
          <!-- Export -->
          <el-card style="flex:1;min-width:300px;background:#161b22;border:1px solid #30363d;">
            <template #header><span style="color:#58a6ff;font-weight:bold;">数据导出</span></template>
            <div v-if="dataTables.length === 0" style="color:#8b949e;">暂无数据表</div>
            <div v-for="t in dataTables" :key="t.name" style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #21262d;">
              <span style="color:#c9d1d9;">{{ t.name }} <span style="color:#8b949e;">({{ t.row_count }}条)</span></span>
              <div>
                <el-button size="small" @click="exportTable(t.name, 'csv')">CSV</el-button>
                <el-button size="small" @click="exportTable(t.name, 'json')">JSON</el-button>
              </div>
            </div>
          </el-card>

          <!-- Import -->
          <el-card style="flex:1;min-width:300px;background:#161b22;border:1px solid #30363d;">
            <template #header><span style="color:#58a6ff;font-weight:bold;">数据导入</span></template>
            <el-select v-model="importTarget" placeholder="选择目标表" style="width:100%;margin-bottom:12px;">
              <el-option v-for="t in dataTables" :key="t.name" :label="t.name" :value="t.name" />
            </el-select>
            <el-upload :auto-upload="false" :on-change="handleImportFile" accept=".csv" :limit="1">
              <el-button type="primary">选择CSV文件</el-button>
            </el-upload>
            <el-button type="success" style="margin-top:12px;" @click="importData" :disabled="!importFile || !importTarget">
              开始导入
            </el-button>
          </el-card>

          <!-- Backups -->
          <el-card style="flex:1;min-width:300px;background:#161b22;border:1px solid #30363d;">
            <template #header><span style="color:#58a6ff;font-weight:bold;">备份管理</span></template>
            <div v-if="backups.length === 0" style="color:#8b949e;">暂无备份</div>
            <div v-for="b in backups" :key="b.backup_table" style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #21262d;">
              <span style="color:#c9d1d9;">{{ b.original_table }} <span style="color:#8b949e;">({{ b.row_count }}条)</span></span>
              <div>
                <el-button size="small" type="warning" @click="restoreBackup(b.original_table)">恢复</el-button>
                <el-button size="small" type="danger" @click="deleteBackup(b.original_table)">删除</el-button>
              </div>
            </div>
          </el-card>
        </div>
      </el-tab-pane>

      <!-- Tab 4: Config -->
      <el-tab-pane label="系统配置" name="config">
        <el-card style="background:#161b22;border:1px solid #30363d;">
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span style="color:#58a6ff;font-weight:bold;">采集系统配置</span>
              <el-button size="small" type="danger" plain @click="resetConfig">恢复默认</el-button>
            </div>
          </template>
          <div v-if="configs.length === 0" style="color:#8b949e;">暂无配置项</div>
          <div v-for="cfg in configs" :key="cfg.key" style="display:flex;align-items:center;padding:10px 0;border-bottom:1px solid #21262d;">
            <div style="flex:1;">
              <div style="color:#c9d1d9;font-size:13px;">{{ cfg.description || cfg.key }}</div>
              <div style="color:#8b949e;font-size:11px;">{{ cfg.key }} ({{ cfg.category }})</div>
            </div>
            <el-input v-model="cfg.value" style="width:300px;" size="small" @change="saveConfig(cfg)" />
          </div>
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <!-- Config Dialog -->
    <el-dialog v-model="configDialogVisible" title="自定义同步" width="500px"
               :close-on-click-modal="false">
      <div v-if="configTarget">
        <div style="color:#8b949e;margin-bottom:16px;">
          {{ configTarget.display_name }} — {{ configTarget.description }}
        </div>

        <!-- Dynamic params -->
        <el-form label-position="top">
          <template v-for="(schema, key) in configTarget.params_schema" :key="key">
            <!-- Symbol field: autocomplete -->
            <el-form-item v-if="key === 'symbol'" :label="schema.description || key">
              <el-autocomplete
                v-model="configParams[key]"
                :fetch-suggestions="searchStock"
                :loading="stockSearchLoading"
                placeholder="输入股票代码或名称（如 600519 或 贵州茅台）"
                style="width:100%;"
                @select="onStockSelect"
                value-key="symbol"
              >
                <template #default="{ item }">
                  <div style="display:flex;justify-content:space-between;">
                    <span style="color:#c9d1d9;">{{ item.symbol }}</span>
                    <span style="color:#8b949e;">{{ item.name }}</span>
                  </div>
                </template>
              </el-autocomplete>
            </el-form-item>

            <!-- Enum field: select -->
            <el-form-item v-else-if="schema.enum" :label="schema.description || key">
              <el-select v-model="configParams[key]" style="width:100%;">
                <el-option v-for="opt in schema.enum" :key="opt" :label="opt" :value="opt" />
              </el-select>
            </el-form-item>

            <!-- String field: input -->
            <el-form-item v-else :label="schema.description || key">
              <el-input v-model="configParams[key]" :placeholder="schema.default || ''" />
            </el-form-item>
          </template>
        </el-form>

        <!-- Warning for force sync -->
        <div style="background:#1c2128;border:1px solid #30363d;padding:12px;border-radius:6px;margin-top:12px;">
          <span style="color:#8b949e;font-size:12px;">覆盖同步会先备份已有数据，然后全量替换</span>
        </div>
      </div>

      <template #footer>
        <div style="display:flex;gap:8px;justify-content:flex-end;">
          <el-button @click="configDialogVisible = false">取消</el-button>
          <el-button type="success" :loading="configRunning" @click="submitSmartSync()">
            智能增量同步
          </el-button>
          <el-button type="primary" :loading="configRunning" @click="submitConfig(false)">
            自定义同步（增量）
          </el-button>
          <el-button type="danger" :loading="configRunning" @click="submitConfig(true)">
            自定义同步（覆盖）
          </el-button>
        </div>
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
.category-tabs {
  margin-bottom: 16px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
