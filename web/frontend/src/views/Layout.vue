<script setup lang="ts">
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '../stores/user'

const router = useRouter()
const route = useRoute()
const store = useUserStore()
const isCollapse = ref(false)

const menuItems = [
  { path: '/', icon: 'DataAnalysis', label: '仪表盘' },
  { path: '/analysis/new', icon: 'Plus', label: '新建分析' },
  { path: '/history', icon: 'List', label: '分析历史' },
  { path: '/compare', icon: 'TrendCharts', label: '股票对比' },
]

const adminItems = [
  { path: '/admin/collectors', icon: 'Download', label: '数据采集' },
  { path: '/admin/config', icon: 'Setting', label: '系统配置' },
  { path: '/admin/users', icon: 'User', label: '用户管理' },
]

function handleLogout() {
  store.logout()
  router.push('/login')
}
</script>

<template>
  <el-container style="height:100vh;">
    <el-aside :width="isCollapse ? '64px' : '220px'" style="background:#161b22;border-right:1px solid #30363d;transition:width 0.3s;">
      <div style="padding:16px;text-align:center;border-bottom:1px solid #30363d;">
        <span v-if="!isCollapse" style="color:#58a6ff;font-weight:bold;font-size:16px;">TradingAgents</span>
        <span v-else style="color:#58a6ff;">TA</span>
      </div>
      <el-menu
        :default-active="route.path"
        :collapse="isCollapse"
        background-color="#161b22"
        text-color="#8b949e"
        active-text-color="#58a6ff"
        router
      >
        <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
          <el-icon><component :is="item.icon" /></el-icon>
          <template #title>{{ item.label }}</template>
        </el-menu-item>
        <template v-if="store.isAdmin()">
          <el-divider />
          <el-menu-item v-for="item in adminItems" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>{{ item.label }}</template>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header style="background:#161b22;border-bottom:1px solid #30363d;display:flex;align-items:center;justify-content:space-between;">
        <el-icon style="cursor:pointer;color:#8b949e;" @click="isCollapse = !isCollapse"><Fold /></el-icon>
        <div style="display:flex;align-items:center;gap:12px;">
          <span style="color:#8b949e;font-size:13px;">{{ store.user?.username }}</span>
          <el-tag :type="store.isAdmin() ? 'danger' : 'primary'" size="small">
            {{ store.isAdmin() ? '管理员' : '用户' }}
          </el-tag>
          <el-button text style="color:#8b949e;" @click="handleLogout">退出</el-button>
        </div>
      </el-header>
      <el-main style="background:#0d1117;padding:20px;">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>
