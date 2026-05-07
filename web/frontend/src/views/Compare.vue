<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import api from '../api'

const tasks = ref<any[]>([])
const selected = ref<number[]>([])
const comparison = ref<any[]>([])

onMounted(async () => {
  const { data } = await api.get('/analysis')
  tasks.value = data.filter((t: any) => t.status === 'completed')
})

async function addComparison(taskId: number) {
  if (selected.value.includes(taskId)) return
  selected.value.push(taskId)
  try {
    const { data } = await api.get('/reports/compare', { params: { task_ids: selected.value.join(',') } })
    comparison.value = data
    await nextTick()
    renderChart(data)
  } catch {}
}

function renderChart(data: any[]) {
  const el = document.getElementById('compare-chart')
  if (!el) return
  const chart = echarts.init(el)
  chart.setOption({
    backgroundColor: '#0d1117',
    tooltip: { trigger: 'axis' },
    legend: { data: data.map(d => d.ticker), textStyle: { color: '#8b949e' } },
    xAxis: { type: 'category', data: data.map(d => d.analysis_date), axisLabel: { color: '#8b949e' } },
    yAxis: { type: 'value', name: '收益率 %', axisLabel: { color: '#8b949e' }, splitLine: { lineStyle: { color: '#21262d' } } },
    series: data.map((d, i) => ({
      name: d.ticker,
      type: 'bar',
      data: [d.return_pct],
      itemStyle: { color: ['#3fb950', '#58a6ff', '#f0883e', '#a371f7', '#f85149'][i % 5] },
    })),
  })
}
</script>

<template>
  <div>
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="font-weight:bold;">选择要对比的分析记录</span></template>
      <el-select v-model="null" placeholder="添加分析记录..." @change="addComparison" style="width:300px;">
        <el-option v-for="t in tasks" :key="t.id" :label="`${t.ticker} - ${t.analysis_date} (${t.signal})`" :value="t.id" />
      </el-select>
    </el-card>

    <el-card v-if="comparison.length" shadow="never" style="background:#161b22;border:1px solid #30363d;">
      <div id="compare-chart" style="height:400px;"></div>
      <el-table :data="comparison" style="margin-top:16px;" :header-cell-style="{background:'#161b22',color:'#8b949e'}" :cell-style="{background:'#161b22',color:'#c9d1d9'}">
        <el-table-column prop="ticker" label="股票" />
        <el-table-column prop="analysis_date" label="日期" />
        <el-table-column prop="signal" label="信号" />
        <el-table-column prop="return_pct" label="收益率"><template #default="{row}"><span :style="{color: row.return_pct > 0 ? '#3fb950' : '#f85149'}">{{ row.return_pct }}%</span></template></el-table-column>
      </el-table>
    </el-card>
  </div>
</template>
