<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

const router = useRouter()
const loading = ref(false)
const batchMode = ref(false)
const batchTickers = ref('')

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
  max_recur_limit: 100,
  data_vendors: {
    core_stock_apis: 'yfinance',
    technical_indicators: 'yfinance',
    fundamental_data: 'yfinance',
    news_data: 'yfinance',
  },
  checkpoint_enabled: false,
  agent_prompt_language: 'Chinese',
  backend_url: '',
  google_thinking_level: null as string | null,
  openai_reasoning_effort: null as string | null,
  anthropic_effort: null as string | null,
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
  { value: 'xiaomi', label: '小米 MiMo' },
]

const outputLanguageOptions = [
  { value: 'Chinese', label: '中文' },
  { value: 'English', label: 'English' },
  { value: 'Japanese', label: '日本語' },
  { value: 'Korean', label: '한국어' },
  { value: 'Hindi', label: 'हिन्दी' },
  { value: 'Spanish', label: 'Español' },
  { value: 'Portuguese', label: 'Português' },
  { value: 'French', label: 'Français' },
  { value: 'German', label: 'Deutsch' },
  { value: 'Arabic', label: 'العربية' },
  { value: 'Russian', label: 'Русский' },
]

const presetDepth = ref(3)

function applyPreset(depth: number) {
  presetDepth.value = depth
  form.max_debate_rounds = depth
  form.max_risk_discuss_rounds = depth
}

const showGoogleConfig = computed(() => form.llm_provider === 'google')
const showOpenaiConfig = computed(() => form.llm_provider === 'openai')
const showAnthropicConfig = computed(() => form.llm_provider === 'anthropic')
const showCustomBackend = computed(() => !['openai', 'anthropic', 'google'].includes(form.llm_provider))

const models = ref<Record<string, any>>({})
onMounted(async () => {
  try {
    const { data } = await api.get(`/config/models/${form.llm_provider}`)
    models.value = data
  } catch {}
})

async function onProviderChange() {
  form.google_thinking_level = null
  form.openai_reasoning_effort = null
  form.anthropic_effort = null
  try {
    const { data } = await api.get(`/config/models/${form.llm_provider}`)
    models.value = data
    if (data.quick?.length) form.quick_think_llm = data.quick[0][1]
    if (data.deep?.length) form.deep_think_llm = data.deep[0][1]
  } catch {}
}

async function handleSubmit() {
  if (batchMode.value) {
    // Batch mode
    const tickers = batchTickers.value
      .split('\n')
      .map(t => t.trim())
      .filter(t => t.length > 0)
    if (tickers.length === 0) {
      ElMessage.warning('请输入至少一个股票代码')
      return
    }
    if (tickers.length > 10) {
      ElMessage.warning('批量分析最多支持10只股票')
      return
    }
    loading.value = true
    try {
      const payload: any = {
        tickers,
        analysis_date: form.analysis_date,
        output_language: form.output_language,
        analysts: form.analysts,
        llm_provider: form.llm_provider,
        deep_think_llm: form.deep_think_llm,
        quick_think_llm: form.quick_think_llm,
        max_debate_rounds: form.max_debate_rounds,
        max_risk_discuss_rounds: form.max_risk_discuss_rounds,
        max_recur_limit: form.max_recur_limit,
        data_vendors: form.data_vendors,
        checkpoint_enabled: form.checkpoint_enabled,
        agent_prompt_language: form.agent_prompt_language,
      }
      if (form.backend_url) payload.backend_url = form.backend_url
      if (form.google_thinking_level) payload.google_thinking_level = form.google_thinking_level
      if (form.openai_reasoning_effort) payload.openai_reasoning_effort = form.openai_reasoning_effort
      if (form.anthropic_effort) payload.anthropic_effort = form.anthropic_effort
      await api.post('/analysis/batch', payload)
      ElMessage.success(`已提交 ${tickers.length} 只股票的分析任务`)
      router.push('/')
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '创建失败')
    } finally {
      loading.value = false
    }
  } else {
    // Single mode
    if (!form.ticker.trim()) {
      ElMessage.warning('请输入股票代码')
      return
    }
    loading.value = true
    try {
      const payload: any = { ...form }
      if (!payload.backend_url) delete payload.backend_url
      if (!payload.google_thinking_level) delete payload.google_thinking_level
      if (!payload.openai_reasoning_effort) delete payload.openai_reasoning_effort
      if (!payload.anthropic_effort) delete payload.anthropic_effort
      const { data } = await api.post('/analysis', payload)
      ElMessage.success('分析任务已创建')
      router.push(`/analysis/${data.id}/monitor`)
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '创建失败')
    } finally {
      loading.value = false
    }
  }
}
</script>

<template>
  <div style="max-width:900px;">
    <!-- ① 基础信息 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">① 基础信息</span></template>
      <el-form label-position="top">
        <el-form-item label="分析模式">
          <el-radio-group v-model="batchMode">
            <el-radio-button :value="false">单股分析</el-radio-button>
            <el-radio-button :value="true">批量分析</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="!batchMode" label="股票代码">
          <el-input v-model="form.ticker" placeholder="例如: AAPL, 7203.T, 0700.HK" />
        </el-form-item>
        <el-form-item v-else label="股票代码（批量）">
          <el-input v-model="batchTickers" type="textarea" :rows="4" placeholder="每行一个股票代码，最多10只&#10;例如:&#10;600519.SH&#10;000858.SZ" />
          <div style="font-size:12px;color:#8b949e;margin-top:4px;">每行一个代码，最多10只</div>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="分析日期">
              <el-date-picker v-model="form.analysis_date" type="date" value-format="YYYY-MM-DD" style="width:100%;" :disabled-date="(d: Date) => d > new Date()" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="输出语言">
              <el-select v-model="form.output_language" style="width:100%;">
                <el-option v-for="lang in outputLanguageOptions" :key="lang.value" :label="lang.label" :value="lang.value" />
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
          <el-col :span="12" v-if="showCustomBackend">
            <el-form-item label="自定义 API 端点">
              <el-input v-model="form.backend_url" placeholder="https://your-api.example.com/v1" />
            </el-form-item>
          </el-col>
        </el-row>

        <!-- Provider-specific thinking config -->
        <el-divider content-position="left" style="border-color:#30363d;">
          <span style="color:#8b949e;font-size:12px;">推理配置</span>
        </el-divider>
        <el-row :gutter="16">
          <el-col :span="12" v-if="showGoogleConfig">
            <el-form-item label="Gemini 思考模式">
              <el-select v-model="form.google_thinking_level" style="width:100%;" clearable placeholder="默认">
                <el-option label="高 — 深度推理" value="high" />
                <el-option label="中等" value="medium" />
                <el-option label="低 — 快速响应" value="low" />
                <el-option label="最小" value="minimal" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12" v-if="showOpenaiConfig">
            <el-form-item label="OpenAI 推理强度">
              <el-select v-model="form.openai_reasoning_effort" style="width:100%;" clearable placeholder="默认">
                <el-option label="高 — 深度推理" value="high" />
                <el-option label="中等" value="medium" />
                <el-option label="低 — 快速响应" value="low" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12" v-if="showAnthropicConfig">
            <el-form-item label="Anthropic 努力等级">
              <el-select v-model="form.anthropic_effort" style="width:100%;" clearable placeholder="默认">
                <el-option label="高 — 深度推理" value="high" />
                <el-option label="中等" value="medium" />
                <el-option label="低 — 快速响应" value="low" />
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
            <el-form-item label="推理深度预设">
              <el-select v-model="presetDepth" style="width:100%;" @change="applyPreset">
                <el-option label="浅层 — 快速分析" :value="1" />
                <el-option label="中等 — 平衡速度与深度" :value="3" />
                <el-option label="深层 — 全面深入研究" :value="5" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="4">
            <el-form-item label="辩论轮数">
              <el-input-number v-model="form.max_debate_rounds" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="4">
            <el-form-item label="风控讨论轮数">
              <el-input-number v-model="form.max_risk_discuss_rounds" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="4">
            <el-form-item label="递归限制">
              <el-input-number v-model="form.max_recur_limit" :min="10" :max="500" :step="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="4">
            <el-form-item label="Agent Prompt 语言">
              <el-select v-model="form.agent_prompt_language" style="width:100%;">
                <el-option label="中文" value="Chinese" />
                <el-option label="English（推理更准）" value="English" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left" style="border-color:#30363d;">
          <span style="color:#8b949e;font-size:12px;">数据供应商</span>
        </el-divider>
        <el-row :gutter="16">
          <el-col :span="6">
            <el-form-item label="股票行情数据">
              <el-select v-model="form.data_vendors.core_stock_apis" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" />
                <el-option label="Alpha Vantage" value="alpha_vantage" />
                <el-option label="AKShare（A股免费）" value="akshare" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="技术指标数据">
              <el-select v-model="form.data_vendors.technical_indicators" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" />
                <el-option label="Alpha Vantage" value="alpha_vantage" />
                <el-option label="AKShare（A股免费）" value="akshare" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="基本面数据">
              <el-select v-model="form.data_vendors.fundamental_data" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" />
                <el-option label="Alpha Vantage" value="alpha_vantage" />
                <el-option label="AKShare（A股免费）" value="akshare" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="新闻数据">
              <el-select v-model="form.data_vendors.news_data" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" />
                <el-option label="Alpha Vantage" value="alpha_vantage" />
                <el-option label="AKShare（A股免费）" value="akshare" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-checkbox v-model="form.checkpoint_enabled">启用断点恢复（崩溃后可从上次成功的步骤继续）</el-checkbox>
      </el-form>
    </el-card>

    <!-- 操作按钮 -->
    <div style="display:flex;justify-content:flex-end;gap:12px;">
      <el-button type="primary" :loading="loading" @click="handleSubmit" size="large">
        开始分析
      </el-button>
    </div>
  </div>
</template>
