<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import api from '../api'

const tasks = ref<any[]>([])
const selected = ref<number[]>([])
const comparison = ref<any[]>([])
const selectValue = ref<number | null>(null)

onMounted(async () => {
  const { data } = await api.get('/analysis')
  tasks.value = data.filter((t: any) => t.status === 'completed')
})

async function addComparison(taskId: number) {
  if (!taskId || selected.value.includes(taskId)) return
  selected.value.push(taskId)
  selectValue.value = null
  try {
    const { data } = await api.get('/reports/compare', { params: { task_ids: selected.value.join(',') } })
    comparison.value = data
    await nextTick()
    renderChart(data)
  } catch {}
}

function removeComparison(taskId: number) {
  selected.value = selected.value.filter(id => id !== taskId)
  comparison.value = comparison.value.filter(d => d.task_id !== taskId)
  if (comparison.value.length) {
    nextTick().then(() => renderChart(comparison.value))
  }
}

function renderChart(data: any[]) {
  const el = document.getElementById('compare-chart')
  if (!el) return
  const chart = echarts.init(el)
  const colors = ['#3fb950', '#58a6ff', '#f0883e', '#a371f7', '#f85149']
  chart.setOption({
    backgroundColor: '#0d1117',
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        return params.map((p: any) => `${p.marker} ${p.seriesName}: ${p.value > 0 ? '+' : ''}${p.value}%`).join('<br/>')
      }
    },
    legend: { data: data.map(d => `${d.ticker} (${d.signal})`), textStyle: { color: '#8b949e' }, top: 10 },
    xAxis: {
      type: 'category',
      data: data.map(d => d.analysis_date),
      axisLine: { lineStyle: { color: '#30363d' } },
      axisLabel: { color: '#8b949e' },
    },
    yAxis: {
      type: 'value',
      name: '收益率 %',
      axisLine: { lineStyle: { color: '#30363d' } },
      splitLine: { lineStyle: { color: '#21262d' } },
      axisLabel: { color: '#8b949e' },
    },
    series: data.map((d, i) => ({
      name: `${d.ticker} (${d.signal})`,
      type: 'line',
      data: [d.return_pct],
      symbol: 'circle',
      symbolSize: 10,
      lineStyle: { width: 2, color: colors[i % 5] },
      itemStyle: { color: colors[i % 5] },
      label: {
        show: true,
        position: 'top',
        formatter: `{c}%`,
        color: colors[i % 5],
      },
    })),
    grid: { left: 60, right: 30, top: 60, bottom: 30 },
  })
  window.addEventListener('resize', () => chart.resize())
}

const signalColor = (s: string) => {
  const map: Record<string, string> = { Buy: '#3fb950', Overweight: '#58a6ff', Hold: '#f0883e', Underweight: '#f85149', Sell: '#f85149' }
  return map[s] || '#8b949e'
}
</script>

<template>
  <div>
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="font-weight:bold;">选择要对比的分析记录</span></template>
      <div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;">
        <el-select v-model="selectValue" placeholder="添加分析记录..." @change="addComparison" style="width:300px;">
          <el-option v-for="t in tasks" :key="t.id" :label="`${t.ticker} - ${t.analysis_date} (${t.signal})`" :value="t.id" />
        </el-select>
        <el-tag
          v-for="item in comparison"
          :key="item.task_id"
          closable
          @close="removeComparison(item.task_id)"
          style="cursor:pointer;"
        >
          {{ item.ticker }} {{ item.analysis_date }}
        </el-tag>
      </div>
    </el-card>

    <el-card v-if="comparison.length" shadow="never" style="background:#161b22;border:1px solid #30363d;">
      <template #header><span style="font-weight:bold;">收益对比</span></template>
      <div id="compare-chart" style="height:350px;"></div>
      <el-table :data="comparison" style="margin-top:16px;" :header-cell-style="{background:'#161b22',color:'#8b949e',borderColor:'#30363d'}" :cell-style="{background:'#161b22',color:'#c9d1d9',borderColor:'#30363d'}">
        <el-table-column prop="ticker" label="股票" width="120">
          <template #default="{row}"><span style="font-weight:bold;color:#58a6ff;">{{ row.ticker }}</span></template>
        </el-table-column>
        <el-table-column prop="analysis_date" label="分析日期" width="140" />
        <el-table-column prop="signal" label="信号" width="120">
          <template #default="{row}">
            <el-tag v-if="row.signal" :color="signalColor(row.signal)" style="border:none;color:white;" size="small">{{ row.signal }}</el-tag>
            <span v-else style="color:#484f58;">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="return_pct" label="收益率" width="140">
          <template #default="{row}">
            <span :style="{color: (row.return_pct || 0) > 0 ? '#3fb950' : (row.return_pct || 0) < 0 ? '#f85149' : '#8b949e', fontWeight: 'bold'}">
              {{ row.return_pct != null ? `${row.return_pct > 0 ? '+' : ''}${row.return_pct}%` : '—' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{row}">
            <el-button text type="primary" size="small" @click="removeComparison(row.task_id)">移除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-empty v-else description="请添加分析记录进行对比" />
  </div>
</template>
