import { defineStore } from 'pinia'
import { api } from '../api'

export const useWorkspaceStore = defineStore('workspace', {
  state: () => ({
    dashboard: null,
    sync: null,
    toast: null,
    loading: false,
  }),
  actions: {
    async loadDashboard() {
      this.dashboard = await api.get('/api/dashboard')
      this.sync = this.dashboard.sync
    },
    notify(message, tone = 'success') {
      this.toast = { message, tone, key: Date.now() }
      window.clearTimeout(this.toastTimer)
      this.toastTimer = window.setTimeout(() => { this.toast = null }, 3200)
    },
    async syncNotices() {
      this.loading = true
      try {
        const result = await api.post('/api/notices/sync', {})
        this.notify(`同步完成，共整理 ${result.item_count} 条通知`)
        this.sync = await api.get('/api/sync/status')
        return result
      } catch (error) {
        try { this.sync = await api.get('/api/sync/status') } catch { /* 保留原错误 */ }
        this.notify(error.message, 'error')
        throw error
      } finally {
        this.loading = false
      }
    },
  },
})

