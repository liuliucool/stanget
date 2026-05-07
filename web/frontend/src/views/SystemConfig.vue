<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api'

const config = ref<Record<string, any>>({})
const loading = ref(false)

const providerOptions = [
  { value: 'openai', label: 'OpenAI', keyLabel: 'OpenAI API Key' },
  { value: 'anthropic', label: 'Anthropic', keyLabel: 'Anthropic API Key' },
  { value: 'google', label: 'Google', keyLabel: 'Google API Key' },
  { value: 'xai', label: 'xAI', keyLabel: 'xAI API Key' },
  { value: 'deepseek', label: 'DeepSeek', keyLabel: 'DeepSeek API Key' },
  { value: 'qwen', label: '通义千问', keyLabel: 'DashScope API Key' },
  { value: 'glm', label: '智谱 GLM', keyLabel: '智谱 API Key' },
  { value: 'openrouter', label: 'OpenRouter', keyLabel: 'OpenRouter API Key' },
  { value: 'azure', label: 'Azure OpenAI', keyLabel: 'Azure API Key' },
  { value: 'ollama', label: 'Ollama', keyLabel: '' },
  { value: 'xiaomi', label: '小米 MiMo', keyLabel: 'MiMo API Key' },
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

onMounted(async () => {
  try {
    const { data } = await api.get('/config')
    config.value = data
  } catch {}
})

async function saveConfig(key: string, value: any) {
  loading.value = true
  try {
    await api.put('/config', { key, value })
    ElMessage.success('配置已保存')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    loading.value = false
  }
}

async function saveAll() {
  loading.value = true
  try {
    for (const [key, value] of Object.entries(config.value)) {
      await api.put('/config', { key, value })
    }
    ElMessage.success('所有配置已保存')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div style="max-width:900px;">
    <!-- LLM 提供商配置 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">LLM 提供商配置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="默认提供商">
              <el-select v-model="config.llm_provider" style="width:100%;">
                <el-option v-for="p in providerOptions" :key="p.value" :label="p.label" :value="p.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="默认快速思考模型">
              <el-input v-model="config.quick_think_llm" placeholder="gpt-5.4-mini" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="默认深度思考模型">
              <el-input v-model="config.deep_think_llm" placeholder="gpt-5.4" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="自定义 API 端点（留空使用默认）">
              <el-input v-model="config.backend_url" placeholder="https://your-api.example.com/v1" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- API Keys -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">API Keys</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="12" v-for="p in providerOptions.filter(p => p.keyLabel)" :key="p.value">
            <el-form-item :label="p.keyLabel">
              <el-input v-model="config[`api_key_${p.value}`]" type="password" show-password placeholder="sk-..." />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- Azure OpenAI 专用配置 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">Azure OpenAI 配置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="Azure 端点">
              <el-input v-model="config.azure_endpoint" placeholder="https://your-resource.openai.azure.com" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="部署名称">
              <el-input v-model="config.azure_deployment" placeholder="your-deployment-name" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="API 版本">
              <el-input v-model="config.azure_api_version" placeholder="2024-02-15-preview" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- 系统设置 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">系统设置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="默认输出语言">
              <el-select v-model="config.output_language" style="width:100%;">
                <el-option v-for="lang in outputLanguageOptions" :key="lang.value" :label="lang.label" :value="lang.value" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="最大并发任务">
              <el-input-number v-model="config.max_concurrent" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="Agent Prompt 语言">
              <el-select v-model="config.agent_prompt_language" style="width:100%;">
                <el-option label="中文" value="Chinese" /><el-option label="English（推理更准）" value="English" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="默认辩论轮数">
              <el-input-number v-model="config.max_debate_rounds" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="默认风控讨论轮数">
              <el-input-number v-model="config.max_risk_discuss_rounds" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="递归限制">
              <el-input-number v-model="config.max_recur_limit" :min="10" :max="500" :step="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="报告保留天数">
              <el-input-number v-model="config.report_retention_days" :min="0" :max="365" style="width:100%;" placeholder="不限制" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16" style="margin-top:8px;">
          <el-col :span="8">
            <el-checkbox v-model="config.memory_log_enabled">启用决策记忆日志</el-checkbox>
          </el-col>
          <el-col :span="8">
            <el-checkbox v-model="config.checkpoint_enabled">启用断点恢复</el-checkbox>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- 数据供应商 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">数据供应商</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="6">
            <el-form-item label="股票行情数据">
              <el-select v-model="config.data_vendors_core_stock_apis" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" /><el-option label="Alpha Vantage" value="alpha_vantage" /><el-option label="AKShare（A股免费）" value="akshare" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="技术指标数据">
              <el-select v-model="config.data_vendors_technical_indicators" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" /><el-option label="Alpha Vantage" value="alpha_vantage" /><el-option label="AKShare（A股免费）" value="akshare" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="基本面数据">
              <el-select v-model="config.data_vendors_fundamental_data" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" /><el-option label="Alpha Vantage" value="alpha_vantage" /><el-option label="AKShare（A股免费）" value="akshare" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="新闻数据">
              <el-select v-model="config.data_vendors_news_data" style="width:100%;">
                <el-option label="yfinance（免费）" value="yfinance" /><el-option label="Alpha Vantage" value="alpha_vantage" /><el-option label="AKShare（A股免费）" value="akshare" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <!-- 目录与存储 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">目录与存储</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="报告输出目录">
              <el-input v-model="config.results_dir" placeholder="~/.tradingagents/logs" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="数据缓存目录">
              <el-input v-model="config.data_cache_dir" placeholder="~/.tradingagents/cache" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="决策日志路径">
              <el-input v-model="config.memory_log_path" placeholder="~/.tradingagents/memory/trading_memory.md" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="决策日志最大条目">
              <el-input-number v-model="config.memory_log_max_entries" :min="0" :max="10000" style="width:100%;" placeholder="不限制" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <div style="text-align:right;">
      <el-button type="primary" :loading="loading" @click="saveAll">保存所有配置</el-button>
    </div>
  </div>
</template>
