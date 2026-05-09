<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const tasks = ref<any[]>([])
const viewMode = ref<'stock' | 'timeline'>('stock')
const search = ref('')
const signalFilter = ref('')

onMounted(async () => {
  const { data } = await api.get('/analysis')
  tasks.value = data
})

const grouped = computed(() => {
  const map: Record<string, any[]> = {}
  for (const t of tasks.value) {
    if (!map[t.ticker]) map[t.ticker] = []
    map[t.ticker].push(t)
  }
  return Object.entries(map).map(([ticker, items]) => {
    const returns = items.filter(t => t.return_pct != null).map(t => t.return_pct)
    const avgReturn = returns.length ? +(returns.reduce((a, b) => a + b, 0) / returns.length).toFixed(2) : null
    return { ticker, count: items.length, latest: items[0], items, avgReturn }
  }).filter(g => !search.value || g.ticker.includes(search.value.toUpperCase()))
})

const filtered = computed(() => {
  return tasks.value.filter(t =>
    (!search.value || t.ticker.includes(search.value.toUpperCase())) &&
    (!signalFilter.value || t.signal === signalFilter.value)
  )
})

const signalColor = (s: string) => {
  const m: Record<string, string> = { Buy: '#3fb950', Overweight: '#58a6ff', Hold: '#f0883e', Underweight: '#f85149', Sell: '#f85149' }
  return m[s] || '#8b949e'
}
</script>

<template>
  <div>
    <div style="display:flex;gap:12px;margin-bottom:16px;">
      <el-input v-model="search" placeholder="搜索股票代码..." prefix-icon="Search" style="width:300px;" />
      <el-select v-model="signalFilter" placeholder="筛选信号" clearable style="width:150px;">
        <el-option label="买入" value="Buy" /><el-option label="增持" value="Overweight" />
        <el-option label="持有" value="Hold" /><el-option label="卖出" value="Sell" />
      </el-select>
      <el-radio-group v-model="viewMode" style="margin-left:auto;">
        <el-radio-button value="stock">按股票</el-radio-button>
        <el-radio-button value="timeline">时间线</el-radio-button>
      </el-radio-group>
    </div>

    <template v-if="viewMode === 'stock'">
      <el-card v-for="g in grouped" :key="g.ticker" shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:12px;cursor:pointer;" @click="router.push(`/analysis/${g.latest.id}/report`)">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <div>
            <span style="font-weight:bold;font-size:16px;">{{ g.ticker }}</span>
            <span style="color:#8b949e;margin-left:12px;">{{ g.count }} 次分析</span>
            <span v-if="g.avgReturn != null" style="margin-left:12px;font-weight:bold;" :style="{color: g.avgReturn >= 0 ? '#3fb950' : '#f85149'}">
              平均 {{ g.avgReturn > 0 ? '+' : '' }}{{ g.avgReturn }}%
            </span>
          </div>
          <el-tag v-if="g.latest.signal" :color="signalColor(g.latest.signal)" style="border:none;color:white;">{{ g.latest.signal }}</el-tag>
        </div>
        <div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap;">
          <el-tag v-for="item in g.items.slice(0, 5)" :key="item.id" size="small" style="background:#0d1117;border-color:#30363d;color:#c9d1d9;">
            {{ item.analysis_date }} {{ item.signal || '—' }} {{ item.return_pct != null ? `${item.return_pct > 0 ? '+' : ''}${item.return_pct}%` : '' }}
          </el-tag>
        </div>
      </el-card>
    </template>

    <template v-else>
      <el-table :data="filtered" style="background:transparent;" :header-cell-style="{background:'#161b22',color:'#8b949e',borderColor:'#30363d'}" :cell-style="{background:'#161b22',borderColor:'#30363d',color:'#c9d1d9'}">
        <el-table-column prop="ticker" label="股票" width="100"><template #default="{row}"><span style="font-weight:bold;">{{ row.ticker }}</span></template></el-table-column>
        <el-table-column prop="analysis_date" label="日期" width="120" />
        <el-table-column prop="signal" label="信号" width="100"><template #default="{row}"><el-tag v-if="row.signal" :color="signalColor(row.signal)" style="border:none;color:white;" size="small">{{ row.signal }}</el-tag></template></el-table-column>
        <el-table-column prop="return_pct" label="收益率" width="100"><template #default="{row}"><span :style="{color: row.return_pct > 0 ? '#3fb950' : '#f85149'}">{{ row.return_pct != null ? `${row.return_pct > 0 ? '+' : ''}${row.return_pct}%` : '—' }}</span></template></el-table-column>
        <el-table-column prop="status" label="状态" width="100"><template #default="{row}"><el-tag :type="row.status === 'completed' ? 'success' : 'info'" size="small">{{ row.status }}</el-tag></template></el-table-column>
        <el-table-column label="操作" width="100"><template #default="{row}"><el-button text type="primary" size="small" @click="router.push(`/analysis/${row.id}/report`)">查看</el-button></template></el-table-column>
      </el-table>
    </template>
  </div>
</template>
