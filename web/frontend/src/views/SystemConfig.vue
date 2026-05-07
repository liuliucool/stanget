<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api'

const config = ref<Record<string, any>>({})
const loading = ref(false)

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
</script>

<template>
  <div style="max-width:800px;">
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">LLM 提供商配置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="默认提供商">
              <el-select v-model="config.llm_provider" style="width:100%;">
                <el-option label="OpenAI" value="openai" /><el-option label="Anthropic" value="anthropic" />
                <el-option label="DeepSeek" value="deepseek" /><el-option label="通义千问" value="qwen" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="API Key">
              <el-input v-model="config.api_key" type="password" show-password placeholder="sk-..." />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-bottom:16px;">
      <template #header><span style="color:#58a6ff;font-weight:bold;">系统设置</span></template>
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="默认输出语言">
              <el-select v-model="config.output_language" style="width:100%;">
                <el-option label="中文" value="Chinese" /><el-option label="English" value="English" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="最大并发任务">
              <el-input-number v-model="config.max_concurrent" :min="1" :max="10" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="Agent Prompt 语言">
              <el-select v-model="config.agent_prompt_language" style="width:100%;">
                <el-option label="中文" value="Chinese" /><el-option label="English（推理更准）" value="English" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <div style="text-align:right;">
      <el-button type="primary" :loading="loading" @click="saveConfig('all', config)">保存配置</el-button>
    </div>
  </div>
</template>
