<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import api from '../api'

const route = useRoute()
const taskId = route.params.id
const report = ref<any>(null)
const klineData = ref<any>(null)
const activeReportTab = ref('market')
const loading = ref(true)

onMounted(async () => {
  try {
    const { data } = await api.get(`/reports/${taskId}`)
    report.value = data
    // Fetch K-line data
    try {
      const { data: kl } = await api.get(`/stock/${data.ticker}/kline`, { params: { period: '3mo' } })
      klineData.value = kl
      await nextTick()
      renderKline(kl)
    } catch {
      // K-line endpoint may not exist yet
    }
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
})

function renderKline(data: any) {
  const el = document.getElementById('kline-chart')
  if (!el) return
  const chart = echarts.init(el)
  const option = {
    backgroundColor: '#0d1117',
    xAxis: { type: 'category', data: data.dates, axisLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e' } },
    yAxis: { type: 'value', axisLine: { lineStyle: { color: '#30363d' } }, splitLine: { lineStyle: { color: '#21262d' } }, axisLabel: { color: '#8b949e' } },
    series: [{ type: 'candlestick', data: data.ohlc, itemStyle: { color: '#3fb950', color0: '#f85149', borderColor: '#3fb950', borderColor0: '#f85149' } }],
    tooltip: { trigger: 'axis' },
  }
  chart.setOption(option)
  window.addEventListener('resize', () => chart.resize())
}

const signalMap: Record<string, { text: string; color: string }> = {
  Buy: { text: '买入', color: '#3fb950' },
  Overweight: { text: '增持', color: '#58a6ff' },
  Hold: { text: '持有', color: '#f0883e' },
  Underweight: { text: '减持', color: '#f85149' },
  Sell: { text: '卖出', color: '#f85149' },
}

const signalInfo = () => signalMap[report.value?.signal] || { text: report.value?.signal || '—', color: '#8b949e' }
</script>

<template>
  <div v-loading="loading">
    <template v-if="report">
      <!-- 信号摘要 -->
      <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-bottom:16px;">
        <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;text-align:center;">
          <div style="color:#8b949e;font-size:12px;">信号</div>
          <div style="font-size:22px;font-weight:bold;margin-top:8px;" :style="{color: signalInfo().color}">{{ signalInfo().text }}</div>
        </el-card>
        <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;text-align:center;">
          <div style="color:#8b949e;font-size:12px;">股票</div>
          <div style="font-size:22px;font-weight:bold;color:#58a6ff;margin-top:8px;">{{ report.ticker }}</div>
        </el-card>
        <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;text-align:center;">
          <div style="color:#8b949e;font-size:12px;">日期</div>
          <div style="font-size:22px;font-weight:bold;color:#c9d1d9;margin-top:8px;">{{ report.analysis_date }}</div>
        </el-card>
        <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;text-align:center;">
          <div style="color:#8b949e;font-size:12px;">收益率</div>
          <div style="font-size:22px;font-weight:bold;margin-top:8px;" :style="{color: (report.return_pct || 0) >= 0 ? '#3fb950' : '#f85149'}">
            {{ report.return_pct != null ? `${report.return_pct > 0 ? '+' : ''}${report.return_pct}%` : '—' }}
          </div>
        </el-card>
        <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;text-align:center;">
          <div style="color:#8b949e;font-size:12px;">状态</div>
          <div style="font-size:22px;font-weight:bold;color:#3fb950;margin-top:8px;">已完成</div>
        </el-card>
      </div>

      <div style="display:flex;gap:16px;">
        <!-- 左侧：K线图 -->
        <div style="flex:2;">
          <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
            <template #header>
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-weight:bold;">{{ report.ticker }} 价格走势</span>
                <div style="display:flex;gap:4px;">
                  <span style="padding:2px 8px;background:#1f6feb22;color:#58a6ff;border-radius:4px;font-size:10px;">3M</span>
                </div>
              </div>
            </template>
            <div id="kline-chart" style="height:300px;"></div>
            <div v-if="!klineData" style="height:300px;display:flex;align-items:center;justify-content:center;color:#484f58;">
              K线图数据加载中...
            </div>
          </el-card>

          <!-- 技术指标 -->
          <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
            <template #header><span style="font-weight:bold;">技术指标</span></template>
            <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;">
              <div v-for="ind in [
                { name: 'RSI (14)', value: '—', status: '—', color: '#8b949e' },
                { name: 'MACD', value: '—', status: '—', color: '#8b949e' },
                { name: '布林带', value: '—', status: '—', color: '#8b949e' },
                { name: 'ADX', value: '—', status: '—', color: '#8b949e' },
                { name: 'ATR', value: '—', status: '—', color: '#8b949e' },
                { name: 'MFI', value: '—', status: '—', color: '#8b949e' },
              ]" :key="ind.name" style="padding:8px;background:#0d1117;border-radius:6px;">
                <div style="color:#8b949e;font-size:10px;">{{ ind.name }}</div>
                <div style="font-size:16px;font-weight:bold;" :style="{color: ind.color}">{{ ind.value }}</div>
                <div style="font-size:10px;" :style="{color: ind.color}">{{ ind.status }}</div>
              </div>
            </div>
          </el-card>
        </div>

        <!-- 右侧：投资论点 -->
        <div style="flex:1;">
          <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
            <template #header><span style="font-weight:bold;">投资论点</span></template>
            <div v-if="report.final_decision" style="font-size:13px;color:#8b949e;line-height:1.8;white-space:pre-wrap;">{{ report.final_decision.slice(0, 800) }}</div>
            <div v-else style="color:#484f58;text-align:center;padding:20px;">暂无数据</div>
          </el-card>
        </div>
      </div>

      <!-- 报告 Tab -->
      <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-top:16px;">
        <el-tabs v-model="activeReportTab">
          <el-tab-pane label="技术分析" name="market">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;max-height:400px;overflow-y:auto;">{{ report.market_report || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="情绪分析" name="sentiment">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;max-height:400px;overflow-y:auto;">{{ report.sentiment_report || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="新闻分析" name="news">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;max-height:400px;overflow-y:auto;">{{ report.news_report || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="基本面分析" name="fundamentals">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;max-height:400px;overflow-y:auto;">{{ report.fundamentals_report || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="多空辩论" name="debate">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;max-height:400px;overflow-y:auto;">{{ report.investment_plan || '暂无数据' }}</div>
          </el-tab-pane>
          <el-tab-pane label="风控讨论" name="risk">
            <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;line-height:1.8;max-height:400px;overflow-y:auto;">{{ report.risk_debate || '暂无数据' }}</div>
          </el-tab-pane>
        </el-tabs>
      </el-card>
    </template>
  </div>
</template>
