<script setup>
import { computed, onMounted, ref } from 'vue'
import { Archive, Database, Download, FolderOpen, HardDrive, History, RefreshCcw, Trash2, Upload } from '@lucide/vue'
import { api } from '../api'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import { useWorkspaceStore } from '../stores/workspace'

const workspace = useWorkspaceStore()
const storage = ref(null)
const backups = ref([])
const loading = ref(true)
const busy = ref(false)
const confirmation = ref(null)
const pendingUpload = ref(null)
const totalBytes = computed(() => storage.value ? storage.value.database_bytes + storage.value.uploads_bytes : 0)

function formatSize(bytes = 0) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`
  return `${(bytes / 1024 / 1024 / 1024).toFixed(2)} GB`
}
function formatTime(value) { return value?.replace('T', ' ').slice(0, 19) || '—' }

async function load() {
  loading.value = true
  try {
    const [space, history] = await Promise.all([api.get('/api/system/storage'), api.get('/api/backups')])
    storage.value = space; backups.value = history.items
  } catch (error) { workspace.notify(error.message, 'error') }
  finally { loading.value = false }
}

async function createBackup() {
  busy.value = true
  try { const result = await api.post('/api/backups', {}); workspace.notify(`备份已创建：${result.name}`); await load() }
  catch (error) { workspace.notify(error.message, 'error') }
  finally { busy.value = false }
}

async function openData() { try { await api.post('/api/system/data-directory/open', {}); workspace.notify('已打开数据目录') } catch (error) { workspace.notify(error.message, 'error') } }
async function reveal(item) { try { await api.post(`/api/backups/${encodeURIComponent(item.name)}/reveal`, {}); workspace.notify('已在资源管理器中定位备份') } catch (error) { workspace.notify(error.message, 'error') } }

function askRestore(item) { confirmation.value = { type: 'restore', item, title: '恢复历史备份', message: `将工作台恢复到“${item.name}”。当前数据会先自动备份，恢复后页面将重新加载。`, confirmText: '确认恢复' } }
function askDelete(item) { confirmation.value = { type: 'delete', item, title: '删除历史备份', message: `确认永久删除“${item.name}”吗？`, confirmText: '删除备份' } }

function chooseBackup(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  pendingUpload.value = file
  confirmation.value = { type: 'upload', title: '恢复外部备份', message: `确认从“${file.name}”恢复吗？当前数据会先自动备份。`, confirmText: '确认恢复' }
}

async function executeConfirmation() {
  if (!confirmation.value) return
  busy.value = true
  try {
    if (confirmation.value.type === 'delete') {
      await api.delete(`/api/backups/${encodeURIComponent(confirmation.value.item.name)}`)
      workspace.notify('历史备份已删除', 'info')
    } else if (confirmation.value.type === 'restore') {
      await api.post(`/api/backups/${encodeURIComponent(confirmation.value.item.name)}/restore`, {})
      workspace.notify('数据恢复成功，正在重新加载')
      window.setTimeout(() => window.location.reload(), 900)
    } else {
      const form = new FormData(); form.append('file', pendingUpload.value)
      await api.upload('/api/backups/restore', form)
      workspace.notify('数据恢复成功，正在重新加载')
      window.setTimeout(() => window.location.reload(), 900)
    }
    confirmation.value = null; pendingUpload.value = null; await load()
  } catch (error) { workspace.notify(error.message, 'error') }
  finally { busy.value = false }
}

onMounted(load)
</script>

<template>
  <section class="backup-page page-enter">
    <div v-if="loading" class="loading-inline"><i></i>正在检查本地数据…</div>
    <template v-else-if="storage">
      <div class="storage-hero">
        <div><p class="eyebrow">数据位置</p><h2>数据与备份</h2><p class="storage-path">{{ storage.data_path }}</p><button class="outline-button" type="button" @click="openData"><FolderOpen :size="16" />打开数据目录</button></div>
        <div class="storage-total"><HardDrive :size="22" /><span>当前业务数据</span><strong>{{ formatSize(totalBytes) }}</strong></div>
      </div>
      <div class="storage-grid"><article><Database :size="19" /><span>档案与申请</span><strong>{{ formatSize(storage.database_bytes) }}</strong></article><article><Archive :size="19" /><span>上传材料</span><strong>{{ formatSize(storage.uploads_bytes) }}</strong></article><article><History :size="19" /><span>历史备份</span><strong>{{ formatSize(storage.backups_bytes) }}</strong></article></div>

      <div class="backup-toolbar"><div><p class="eyebrow">历史记录</p><h2>备份记录</h2><span>备份包含个人档案、申请记录和上传材料</span></div><div><label class="outline-button restore-upload"><Upload :size="16" />恢复外部备份<input type="file" accept=".zip" hidden @change="chooseBackup" /></label><button class="primary-button" type="button" :disabled="busy" @click="createBackup"><RefreshCcw :size="16" />{{ busy ? '处理中' : '立即备份' }}</button></div></div>
      <div v-if="backups.length" class="backup-list"><article v-for="item in backups" :key="item.name"><div class="backup-file-icon"><Archive :size="19" /></div><div><strong>{{ item.name }}</strong><span>{{ formatTime(item.created_at) }} · {{ formatSize(item.size_bytes) }}</span></div><div class="backup-actions"><button type="button" @click="reveal(item)"><FolderOpen :size="15" />定位</button><a :href="`/api/backups/${encodeURIComponent(item.name)}/download`"><Download :size="15" />下载</a><button type="button" @click="askRestore(item)"><RefreshCcw :size="15" />恢复</button><button class="danger-action" type="button" @click="askDelete(item)"><Trash2 :size="15" />删除</button></div></article></div>
      <div v-else class="empty-state backup-empty"><span>备</span><h3>还没有历史备份</h3><p>第一次录入真实档案或上传材料后，建议立即创建备份。</p></div>
    </template>
    <ConfirmDialog v-if="confirmation" :title="confirmation.title" :message="confirmation.message" :confirm-text="confirmation.confirmText" :danger="confirmation.type === 'delete'" :busy="busy" @cancel="confirmation=null; pendingUpload=null" @confirm="executeConfirmation" />
  </section>
</template>
