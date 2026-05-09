<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'

const users = ref<any[]>([])
const dialogVisible = ref(false)
const newUser = ref({ username: '', email: '', password: '', role: 'user' })

onMounted(loadUsers)

async function loadUsers() {
  const { data } = await api.get('/users')
  users.value = data
}

async function createUser() {
  try {
    await api.post('/users', null, { params: newUser.value })
    ElMessage.success('用户创建成功')
    dialogVisible.value = false
    newUser.value = { username: '', email: '', password: '', role: 'user' }
    loadUsers()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  }
}

async function toggleStatus(userId: number) {
  try {
    await api.put(`/users/${userId}/status`)
    loadUsers()
  } catch {}
}

async function deleteUser(userId: number, username: string) {
  await ElMessageBox.confirm(`确定删除用户 ${username}？`, '确认')
  try {
    await api.delete(`/users/${userId}`)
    ElMessage.success('已删除')
    loadUsers()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}
</script>

<template>
  <div>
    <div style="display:flex;justify-content:space-between;margin-bottom:16px;">
      <span style="font-weight:bold;font-size:18px;">用户管理</span>
      <el-button type="primary" @click="dialogVisible = true">+ 添加用户</el-button>
    </div>

    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;">
      <el-table :data="users" :header-cell-style="{background:'#161b22',color:'#8b949e',borderColor:'#30363d'}" :cell-style="{background:'#161b22',borderColor:'#30363d',color:'#c9d1d9'}">
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="email" label="邮箱" />
        <el-table-column prop="role" label="角色" width="100">
          <template #default="{row}">
            <el-tag :type="row.role === 'admin' ? 'danger' : 'primary'" size="small">{{ row.role === 'admin' ? '管理员' : '用户' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_active" label="状态" width="80">
          <template #default="{row}">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '启用' : '禁用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="last_login" label="最后登录" width="180">
          <template #default="{row}">
            <span style="color:#8b949e;font-size:12px;">{{ row.last_login ? new Date(row.last_login).toLocaleString() : '从未登录' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{row}">
            <el-button text type="primary" size="small" @click="toggleStatus(row.id)">{{ row.is_active ? '禁用' : '启用' }}</el-button>
            <el-button text type="danger" size="small" @click="deleteUser(row.id, row.username)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 角色权限说明 -->
    <el-card shadow="never" style="background:#161b22;border:1px solid #30363d;margin-top:16px;">
      <template #header><span style="font-weight:bold;">角色权限说明</span></template>
      <el-row :gutter="16">
        <el-col :span="12">
          <div style="padding:12px;background:#0d1117;border-radius:6px;border-left:3px solid #f85149;">
            <div style="font-weight:bold;color:#f85149;margin-bottom:8px;">管理员</div>
            <ul style="color:#8b949e;font-size:13px;margin:0;padding-left:16px;">
              <li>配置系统参数</li>
              <li>管理用户账号</li>
              <li>查看所有分析记录</li>
              <li>提交分析任务</li>
            </ul>
          </div>
        </el-col>
        <el-col :span="12">
          <div style="padding:12px;background:#0d1117;border-radius:6px;border-left:3px solid #58a6ff;">
            <div style="font-weight:bold;color:#58a6ff;margin-bottom:8px;">普通用户</div>
            <ul style="color:#8b949e;font-size:13px;margin:0;padding-left:16px;">
              <li>提交分析任务</li>
              <li>查看自己的分析记录</li>
              <li>导出报告</li>
              <li>修改个人密码</li>
            </ul>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <el-dialog v-model="dialogVisible" title="添加用户" style="background:#161b22;">
      <el-form label-position="top">
        <el-form-item label="用户名"><el-input v-model="newUser.username" /></el-form-item>
        <el-form-item label="邮箱"><el-input v-model="newUser.email" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="newUser.password" type="password" show-password /></el-form-item>
        <el-form-item label="角色">
          <el-select v-model="newUser.role" style="width:100%;">
            <el-option label="普通用户" value="user" /><el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createUser">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>
