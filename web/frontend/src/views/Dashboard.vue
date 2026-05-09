<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const tasks = ref<any[]>([])
const stats = ref({ total: 0, avgReturn: 0, winRate: 0, running: 0 })

onMounted(async () => {
  try {
    const { data } = await api.get('/analysis')
    tasks.value = data
    stats.value.total = data.length
    const completed = data.filter((t: any) => t.status === 'completed')
    stats.value.running = data.filter((t: any) => t.status === 'running').length
    if (completed.length) {
      const returns = completed.filter((t: any) => t.return_pct != null).map((t: any) => t.return_pct)
      if (returns.length) {
        stats.value.avgReturn = +(returns.reduce((a: number, b: number) => a + b, 0) / returns.length).toFixed(2)
        stats.value.winRate = +((returns.filter((r: number) => r > 0).length / returns.length) * 100).toFixed(1)
      }
    }
  } catch {}
})

const signalColor = (s: string) => {
  const map: Record<string, string> = { Buy: '#3fb950', Overweight: '#58a6ff', Hold: '#f0883e', Underweight: '#f85149', Sell: '#f85149' }
  return map[s] || '#8b949e'
}

const statusColor = (s: string) => {
  const map: Record<string, string> = { pending: 'warning', running: 'primary', completed: 'success', failed: 'danger', cancelled: 'info' }
  return map[s] || 'info'
}
</script>

<template>
  <div>
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:24px;">
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
        <div style="color:#8b949e;font-size:13px;">总分析次数</div>
        <div style="font-size:28px;font-weight:bold;color:#58a6ff;margin-top:8px;">{{ stats.total }}</div>
      </el-card>
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
        <div style="color:#8b949e;font-size:13px;">平均收益率</div>
        <div style="font-size:28px;font-weight:bold;color:#3fb950;margin-top:8px;">{{ stats.avgReturn }}%</div>
      </el-card>
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
        <div style="color:#8b949e;font-size:13px;">胜率</div>
        <div style="font-size:28px;font-weight:bold;color:#f0883e;margin-top:8px;">{{ stats.winRate }}%</div>
      </el-card>
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
        <div style="color:#8b949e;font-size:13px;">运行中任务</div>
        <div style="font-size:28px;font-weight:bold;color:#f85149;margin-top:8px;">{{ stats.running }}</div>
      </el-card>
    </div>

    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span style="font-weight:bold;">最近分析</span>
          <el-button text type="primary" @click="router.push('/history')">查看全部 →</el-button>
        </div>
      </template>
      <el-table :data="tasks" style="background:transparent;" :header-cell-style="{background:'#161b22',color:'#8b949e',borderColor:'#30363d'}" :cell-style="{background:'#161b22',borderColor:'#30363d',color:'#c9d1d9'}">
        <el-table-column prop="ticker" label="股票" width="100">
          <template #default="{ row }">
            <span style="font-weight:bold;">{{ row.ticker }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="analysis_date" label="日期" width="120" />
        <el-table-column prop="signal" label="信号" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.signal" :color="signalColor(row.signal)" style="border:none;color:white;" size="small">{{ row.signal }}</el-tag>
            <span v-else style="color:#484f58;">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="return_pct" label="收益率" width="100">
          <template #default="{ row }">
            <span :style="{color: row.return_pct > 0 ? '#3fb950' : row.return_pct < 0 ? '#f85149' : '#8b949e'}">
              {{ row.return_pct != null ? `${row.return_pct > 0 ? '+' : ''}${row.return_pct}%` : '—' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusColor(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button text type="primary" size="small" @click="router.push(`/analysis/${row.id}/report`)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>
