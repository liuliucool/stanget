import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api'

interface User {
  id: number
  username: string
  email: string
  role: string
  is_active: boolean
}

export const useUserStore = defineStore('user', () => {
  const user = ref<User | null>(null)
  const token = ref(localStorage.getItem('token') || '')

  async function login(username: string, password: string) {
    const { data } = await api.post('/auth/login', { username, password })
    token.value = data.access_token
    localStorage.setItem('token', data.access_token)
    await fetchUser()
  }

  async function fetchUser() {
    try {
      const { data } = await api.get('/auth/me')
      user.value = data
    } catch {
      logout()
    }
  }

  function logout() {
    user.value = null
    token.value = ''
    localStorage.removeItem('token')
  }

  const isAdmin = () => user.value?.role === 'admin'

  return { user, token, login, fetchUser, logout, isAdmin }
})
