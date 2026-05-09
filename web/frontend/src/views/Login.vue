<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import api from '../api'

const router = useRouter()
const store = useUserStore()
const mode = ref<'login' | 'register'>('login')
const username = ref('')
const email = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

async function handleLogin() {
  loading.value = true
  error.value = ''
  try {
    await store.login(username.value, password.value)
    router.push('/')
  } catch (e: any) {
    error.value = e.response?.data?.detail || '登录失败'
  } finally {
    loading.value = false
  }
}

async function handleRegister() {
  loading.value = true
  error.value = ''
  try {
    await api.post('/auth/register', {
      username: username.value,
      email: email.value,
      password: password.value,
    })
    await store.login(username.value, password.value)
    router.push('/')
  } catch (e: any) {
    error.value = e.response?.data?.detail || '注册失败'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-container">
    <el-card class="login-card">
      <h2 style="text-align:center;margin-bottom:8px;">TradingAgents</h2>
      <p style="text-align:center;color:#8b949e;margin-bottom:24px;">多智能体金融交易框架</p>

      <!-- 登录 -->
      <template v-if="mode === 'login'">
        <el-form @submit.prevent="handleLogin">
          <el-form-item>
            <el-input v-model="username" placeholder="用户名" prefix-icon="User" />
          </el-form-item>
          <el-form-item>
            <el-input v-model="password" type="password" placeholder="密码" prefix-icon="Lock" show-password />
          </el-form-item>
          <el-alert v-if="error" :title="error" type="error" show-icon style="margin-bottom:16px;" />
          <el-button type="primary" :loading="loading" @click="handleLogin" style="width:100%;">
            登录
          </el-button>
        </el-form>
        <div style="text-align:center;margin-top:16px;">
          <span style="color:#8b949e;font-size:13px;">没有账号？</span>
          <el-button text type="primary" size="small" @click="mode = 'register'; error = ''">立即注册</el-button>
        </div>
      </template>

      <!-- 注册 -->
      <template v-else>
        <el-form @submit.prevent="handleRegister">
          <el-form-item>
            <el-input v-model="username" placeholder="用户名（至少3个字符）" prefix-icon="User" />
          </el-form-item>
          <el-form-item>
            <el-input v-model="email" placeholder="邮箱" prefix-icon="Message" />
          </el-form-item>
          <el-form-item>
            <el-input v-model="password" type="password" placeholder="密码（至少6个字符）" prefix-icon="Lock" show-password />
          </el-form-item>
          <el-alert v-if="error" :title="error" type="error" show-icon style="margin-bottom:16px;" />
          <el-button type="primary" :loading="loading" @click="handleRegister" style="width:100%;">
            注册
          </el-button>
        </el-form>
        <div style="text-align:center;margin-top:16px;">
          <span style="color:#8b949e;font-size:13px;">已有账号？</span>
          <el-button text type="primary" size="small" @click="mode = 'login'; error = ''">返回登录</el-button>
        </div>
      </template>
    </el-card>
  </div>
</template>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #0d1117;
}
.login-card {
  width: 400px;
  background: #161b22;
  border: 1px solid #30363d;
}
</style>
