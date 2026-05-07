<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

const router = useRouter()
const loading = ref(false)

const form = reactive({
  ticker: '',
  analysis_date: new Date().toISOString().slice(0, 10),
  output_language: 'Chinese',
  analysts: ['market', 'social', 'news', 'fundamentals'],
  llm_provider: 'openai',
  deep_think_llm: 'gpt-5.4',
  quick_think_llm: 'gpt-5.4-mini',
  max_debate_rounds: 3,
  max_risk_discuss_rounds: 3,
  data_vendors: {
    core_stock_apis: 'yfinance',
    technical_indicators: 'yfinance',
    fundamental_data: 'yfinance',
    news_data: 'yfinance',
  },
  checkpoint_enabled: false,
  agent_prompt_language: 'Chinese',
})

const analystOptions = [
  { value: 'market', label: '技术分析师', desc: '技术指标、价格形态、交易量', icon: '📈' },
  { value: 'social', label: '情绪分析师', desc: '社交媒体、新闻情绪', icon: '💬' },
  { value: 'news', label: '新闻分析师', desc: '宏观新闻、公司公告、内部交易', icon: '📰' },
  { value: 'fundamentals', label: '基本面分析师', desc: '财务报表、现金流、估值', icon: '📊' },
]

const providerOptions = [
  { value: 'openai', label: 'OpenAI' },
  { value: 'anthropic', label: 'Anthropic' },
  { value: 'google', label: 'Google' },
  { value: 'xai', label: 'xAI' },
  { value: 'deepseek', label: 'DeepSeek' },
  { value: 'qwen', label: '通义千问' },
  { value: 'glm', label: '智谱 GLM' },
  { value: 'openrouter', label: 'OpenRouter' },
  { value: 'azure', label: 'Azure OpenAI' },
  { value: 'ollama', label: 'Ollama' },
]

const models = ref<Record<string, any>>({})
onMounted(async () => {
  try {
    const { data } = await api.get(`/config/models/${form.llm_provider}`)
    models.value = data
  } catch {}
})

async function onProviderChange() {
  try {
    const { data } = await api.get(`/config/models/${form.llm_provider}`)
    models.value = data
    if (data.quick?.length) form.quick_think_llm = data.quick[0][1]
    if (data.deep?.length) form.deep_think_llm = data.deep[0][1]
  } catch {}
}

async function handleSubmit() {
  if (!form.ticker.trim()) {
    ElMessage.warning('请输入股票代码')
    return
  }
  loading.value = true
  try {
    const { data } = await api.post('/analysis', form)
    ElMessage.success('分析任务已创建')
    router.push(`/analysis/${data.id}/monitor`)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div style="max-width:900px;">
    <!-- ① 基础信息 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">① 基础信息</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="股票代码">
              <el-input v-model="form.ticker" placeholder="例如: AAPL, 7203.T, 0700.HK" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="分析日期">
              <el-date-picker v-model="form.analysis_date" type="date" value-format="YYYY-MM-DD" style="width:100%;" :disabled-date="(d: Date) => d > new Date()" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="输出语言">
              <el-select v-model="form.output_language" style="width:100%;">
                <el-option label="中文" value="Chinese" />
                <el-option label="English" value="English" />
                <el-option label="日本語" value="Japanese" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- ② 分析师团队 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">② 分析师团队</span></template>
      <el-checkbox-group v-model="form.analysts">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
          <el-checkbox v-for="opt in analystOptions" :key="opt.value" :value="opt.value" border style="margin:0;height:auto;background:#0d1117;border-color:#30363d;padding:12px;">
            <div>
              <div style="font-weight:bold;">{{ opt.icon }} {{ opt.label }}</div>
              <div style="font-size:12px;color:#8b949e;">{{ opt.desc }}</div>
            </div>
          </el-checkbox>
        </div>
      </el-checkbox-group>
    </el-card>

    <!-- ③ LLM 模型配置 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">③ LLM 模型配置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="LLM 提供商">
              <el-select v-model="form.llm_provider" style="width:100%;" @change="onProviderChange">
                <el-option v-for="p in providerOptions" :key="p.value" :label="p.label" :value="p.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="推理深度">
              <el-select v-model="form.max_debate_rounds" style="width:100%;">
                <el-option label="浅层 — 快速分析" :value="1" />
                <el-option label="中等 — 平衡速度与深度" :value="3" />
                <el-option label="深层 — 全面深入研究" :value="5" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="快速思考模型">
              <el-select v-model="form.quick_think_llm" style="width:100%;">
                <el-option v-for="m in (models.quick || [])" :key="m[1]" :label="m[0]" :value="m[1]" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="深度思考模型">
              <el-select v-model="form.deep_think_llm" style="width:100%;">
                <el-option v-for="m in (models.deep || [])" :key="m[1]" :label="m[0]" :value="m[1]" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- ④ 高级配置 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">④ 高级配置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="辩论轮数">
              <el-input-number v-model="form.max_debate_rounds" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="风控讨论轮数">
              <el-input-number v-model="form.max_risk_discuss_rounds" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="Agent Prompt 语言">
              <el-select v-model="form.agent_prompt_language" style="width:100%;">
                <el-option label="中文" value="Chinese" />
                <el-option label="English（推理更准）" value="English" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="股票数据源">
              <el-select v-model="form.data_vendors.core_stock_apis" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" />
                <el-option label="Alpha Vantage" value="alpha_vantage" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="新闻数据源">
              <el-select v-model="form.data_vendors.news_data" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" />
                <el-option label="Alpha Vantage" value="alpha_vantage" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-checkbox v-model="form.checkpoint_enabled">启用断点恢复（崩溃后可从上次成功的步骤继续）</el-checkbox>
      </el-form>
    </el-card>

    <!-- 操作按钮 -->
    <div style="display:flex;justify-content:flex-end;gap:12px;">
      <el-button>保存为模板</el-button>
      <el-button type="primary" :loading="loading" @click="handleSubmit" size="large">
        开始分析
      </el-button>
    </div>
  </div>
</template>
