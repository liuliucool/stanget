import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

const routes = [
  { path: '/login', name: 'Login', component: () => import('../views/Login.vue') },
  {
    path: '/',
    component: () => import('../views/Layout.vue'),
    meta: { requiresAuth: true },
    children: [
      { path: '', name: 'Dashboard', component: () => import('../views/Dashboard.vue') },
      { path: 'analysis/new', name: 'NewAnalysis', component: () => import('../views/NewAnalysis.vue') },
      { path: 'analysis/:id/monitor', name: 'Monitor', component: () => import('../views/Monitor.vue') },
      { path: 'analysis/:id/report', name: 'Report', component: () => import('../views/Report.vue') },
      { path: 'history', name: 'History', component: () => import('../views/History.vue') },
      { path: 'compare', name: 'Compare', component: () => import('../views/Compare.vue') },
      { path: 'admin/config', name: 'SystemConfig', component: () => import('../views/SystemConfig.vue'), meta: { admin: true } },
      { path: 'admin/users', name: 'UserManage', component: () => import('../views/UserManage.vue'), meta: { admin: true } },
      { path: 'admin/collectors', name: 'DataCollect', component: () => import('../views/DataCollect.vue'), meta: { admin: true } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const store = useUserStore()
  if (to.meta.requiresAuth && !store.token) {
    return '/login'
  }
  if (store.token && !store.user) {
    await store.fetchUser()
  }
  if (to.meta.admin && store.user?.role !== 'admin') {
    return '/'
  }
})

export default router
