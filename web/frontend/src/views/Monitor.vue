<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api'

const route = useRoute()
const router = useRouter()
const taskId = route.params.id
const connected = ref(false)
const activeTab = ref('messages')
const isCompleted = ref(false)

const agentTeams = ref([
  { name: '分析师团队', agents: [
    { name: '技术分析师', status: 'pending' },
    { name: '情绪分析师', status: 'pending' },
    { name: '新闻分析师', status: 'pending' },
    { name: '基本面分析师', status: 'pending' },
  ]},
  { name: '研究团队', agents: [
    { name: '多头研究员', status: 'pending' },
    { name: '空头研究员', status: 'pending' },
    { name: '研究经理', status: 'pending' },
  ]},
  { name: '交易团队', agents: [{ name: '交易员', status: 'pending' }] },
  { name: '风控团队', agents: [
    { name: '激进分析师', status: 'pending' },
    { name: '保守分析师', status: 'pending' },
    { name: '中性分析师', status: 'pending' },
  ]},
  { name: '投资组合管理', agents: [{ name: '投资组合经理', status: 'pending' }] },
])

const messages = ref<any[]>([])
const stats = ref({ llm_calls: 0, tool_calls: 0, tokens_in: 0, tokens_out: 0 })
const currentReport = ref('')
const completedCount = ref(0)
const totalAgents = ref(11)
const elapsed = ref('00:00')
let ws: WebSocket | null = null
let startTime = 0
let timer: any = null

function updateElapsed() {
  const s = Math.floor((Date.now() - startTime) / 1000)
  elapsed.value = `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
}

function updateAgentStatus(agentName: string, status: string) {
  for (const team of agentTeams.value) {
    const agent = team.agents.find(a => a.name === agentName)
    if (agent) {
      agent.status = status
      break
    }
  }
  completedCount.value = agentTeams.value.reduce(
    (sum, team) => sum + team.agents.filter(a => a.status === 'completed').length, 0
  )
}

onMounted(() => {
  startTime = Date.now()
  timer = setInterval(updateElapsed, 1000)

  const wsUrl = `ws://${window.location.host}/ws/analysis/${taskId}`
  ws = new WebSocket(wsUrl)
  ws.onopen = () => { connected.value = true }
  ws.onclose = () => { connected.value = false }
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    switch (data.type) {
      case 'agent_status':
        updateAgentStatus(data.agent, data.status)
        break
      case 'message':
        messages.value.unshift({ ...data, timestamp: data.timestamp || new Date().toLocaleTimeString() })
        break
      case 'tool_call':
        messages.value.unshift({ type: 'tool_call', msg_type: '工具', content: `${data.tool_name}(${JSON.stringify(data.args).slice(0, 80)})`, timestamp: data.timestamp || new Date().toLocaleTimeString() })
        break
      case 'report_update':
        currentReport.value = data.content
        break
      case 'stats':
        stats.value = data
        break
      case 'completed':
        clearInterval(timer)
        isCompleted.value = true
        break
    }
  }
})

onUnmounted(() => {
  ws?.close()
  clearInterval(timer)
})

const statusIcon = (s: string) => {
  if (s === 'completed') return '✅'
  if (s === 'in_progress') return '⏳'
  return '○'
}
const statusColor = (s: string) => {
  if (s === 'completed') return '#3fb950'
  if (s === 'in_progress') return '#f0883e'
  return '#484f58'
}
</script>

<template>
  <div style="display:flex;gap:16px;height:calc(100vh - 140px);">
    <!-- 左侧：Agent 状态 -->
    <div style="width:280px;background:#161b22;border:1px solid #30363d;border-radius:8px;overflow-y:auto;">
      <div style="padding:12px;border-bottom:1px solid #30363d;">
        <div style="display:flex;justify-content:space-between;margin-bottom:8px;">
          <span style="color:#8b949e;">整体进度</span>
          <span style="color:#58a6ff;">{{ completedCount }}/{{ totalAgents }}</span>
        </div>
        <el-progress :percentage="Math.round(completedCount / totalAgents * 100)" :stroke-width="6" />
      </div>
      <div v-for="team in agentTeams" :key="team.name" style="padding:8px 12px;border-bottom:1px solid #21262d;">
        <div style="color:#8b949e;font-size:11px;margin-bottom:6px;">{{ team.name }}</div>
        <div v-for="agent in team.agents" :key="agent.name" style="display:flex;align-items:center;gap:8px;padding:4px 0;font-size:13px;">
          <span>{{ statusIcon(agent.status) }}</span>
          <span :style="{color: statusColor(agent.status)}">{{ agent.name }}</span>
          <span v-if="agent.status === 'in_progress'" style="margin-left:auto;">
            <el-icon class="is-loading" style="color:#f0883e;"><Loading /></el-icon>
          </span>
          <span v-if="agent.status === 'completed'" style="margin-left:auto;color:#3fb950;font-size:11px;">完成</span>
        </div>
      </div>
      <div style="padding:12px;border-top:1px solid #30363d;display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:11px;">
        <div><span style="color:#8b949e;">LLM:</span> <span style="color:#58a6ff;">{{ stats.llm_calls }}</span></div>
        <div><span style="color:#8b949e;">工具:</span> <span style="color:#58a6ff;">{{ stats.tool_calls }}</span></div>
        <div><span style="color:#8b949e;">入:</span> <span style="color:#58a6ff;">{{ (stats.tokens_in / 1000).toFixed(1) }}k</span></div>
        <div><span style="color:#8b949e;">出:</span> <span style="color:#58a6ff;">{{ (stats.tokens_out / 1000).toFixed(1) }}k</span></div>
      </div>
    </div>

    <!-- 右侧：消息 + 报告 -->
    <div style="flex:1;background:#161b22;border:1px solid #30363d;border-radius:8px;display:flex;flex-direction:column;">
      <div style="display:flex;align-items:center;justify-content:space-between;padding:8px 16px;border-bottom:1px solid #30363d;">
        <div style="display:flex;gap:16px;">
          <span :style="{color: activeTab === 'messages' ? '#58a6ff' : '#8b949e', cursor:'pointer', borderBottom: activeTab === 'messages' ? '2px solid #58a6ff' : 'none', paddingBottom: '4px'}" @click="activeTab='messages'">消息流</span>
          <span :style="{color: activeTab === 'report' ? '#58a6ff' : '#8b949e', cursor:'pointer', borderBottom: activeTab === 'report' ? '2px solid #58a6ff' : 'none', paddingBottom: '4px'}" @click="activeTab='report'">当前报告</span>
          <span v-if="isCompleted" :style="{color: activeTab === 'full' ? '#58a6ff' : '#8b949e', cursor:'pointer', borderBottom: activeTab === 'full' ? '2px solid #58a6ff' : 'none', paddingBottom: '4px'}" @click="activeTab='full'">完整报告</span>
        </div>
        <div style="display:flex;gap:12px;align-items:center;font-size:12px;">
          <span :style="{color: connected ? '#3fb950' : '#f85149'}">● {{ connected ? '已连接' : '断开' }}</span>
          <span style="color:#8b949e;">⏱ {{ elapsed }}</span>
        </div>
      </div>
      <div style="flex:1;overflow-y:auto;padding:12px;">
        <template v-if="activeTab === 'messages'">
          <div v-for="(msg, i) in messages" :key="i" style="margin-bottom:8px;padding:8px;background:#0d1117;border-radius:6px;border-left:3px solid #30363d;">
            <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
              <span style="font-size:12px;color:#8b949e;">{{ msg.msg_type || '消息' }}</span>
              <span style="font-size:11px;color:#484f58;">{{ msg.timestamp }}</span>
            </div>
            <div style="font-size:13px;color:#c9d1d9;word-break:break-all;">{{ msg.content }}</div>
          </div>
          <div v-if="!messages.length" style="text-align:center;color:#484f58;padding:40px;">等待消息...</div>
        </template>
        <template v-else-if="activeTab === 'report'">
          <div style="color:#c9d1d9;font-size:13px;white-space:pre-wrap;">{{ currentReport || '等待报告...' }}</div>
        </template>
        <template v-else>
          <div style="text-align:center;padding:20px;">
            <el-button type="primary" @click="router.push(`/analysis/${taskId}/report`)">查看完整报告</el-button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>
