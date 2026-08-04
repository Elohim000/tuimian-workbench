<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Check, Download, ExternalLink, Eye, FileCheck2, FolderOpen, History, Plus, Star, Trash2, Upload } from '@lucide/vue'
import { api } from '../api'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import DocumentWorkspace from '../components/DocumentWorkspace.vue'
import ModalShell from '../components/ModalShell.vue'
import { useWorkspaceStore } from '../stores/workspace'

const workspace = useWorkspaceStore()
const materials = ref([])
const statuses = ref([])
const loading = ref(true)
const showModal = ref(false)
const uploadingId = ref(null)
const actingFileId = ref(null)
const draggingId = ref(null)
const confirmation = ref(null)
const selectedFile = ref(null)
const draft = reactive({ name: '', status: '未准备', note: '' })
const acceptTypes = '.pdf,.doc,.docx,.xls,.xlsx,.csv,.txt,.md,.png,.jpg,.jpeg,.zip'

const done = computed(() => materials.value.filter((item) => item.status === '已完成').length)
const percent = computed(() => materials.value.length ? Math.round(done.value / materials.value.length * 100) : 0)

async function load() {
  loading.value = true
  try { const result = await api.get('/api/materials'); materials.value = result.items; statuses.value = result.statuses }
  catch (error) { workspace.notify(error.message, 'error') }
  finally { loading.value = false }
}

async function update(item, changes) {
  try { Object.assign(item, await api.patch(`/api/materials/${item.id}`, changes)); workspace.notify('材料状态已更新') }
  catch (error) { workspace.notify(error.message, 'error') }
}

async function create() {
  try { await api.post('/api/materials', draft); showModal.value = false; Object.assign(draft, { name: '', status: '未准备', note: '' }); workspace.notify('材料已添加'); await load() }
  catch (error) { workspace.notify(error.message, 'error') }
}

function askRemove(item) { const detail = item.files?.length ? `，并同时永久删除 ${item.files.length} 个本地文件版本` : ''; confirmation.value = { type: 'material', item, title: '删除材料项', message: `确认删除“${item.name}”${detail}吗？` } }

async function uploadFile(item, event) {
  const input = event.target
  const file = input.files?.[0]
  if (!file) return
  await uploadSelected(item, file, input)
}

async function uploadSelected(item, file, input = null) {
  if (file.size > 20 * 1024 * 1024) {
    workspace.notify('单个文件不能超过 20 MB', 'error'); if (input) input.value = ''; return
  }
  uploadingId.value = item.id
  const form = new FormData()
  form.append('file', file)
  try {
    await api.upload(`/api/materials/${item.id}/files`, form)
    workspace.notify(`“${file.name}”已上传并设为当前版本`)
    await load()
  } catch (error) { workspace.notify(error.message, 'error') }
  finally { uploadingId.value = null; if (input) input.value = '' }
}

function dropFile(item, event) { draggingId.value = null; const file = event.dataTransfer?.files?.[0]; if (file) uploadSelected(item, file) }

async function fileAction(file, action, successMessage) {
  actingFileId.value = file.id
  try { await api.post(`/api/material-files/${file.id}/${action}`, {}); workspace.notify(successMessage); if (action === 'current') await load() }
  catch (error) { workspace.notify(error.message, 'error') }
  finally { actingFileId.value = null }
}

function askDeleteFile(file) { confirmation.value = { type: 'file', item: file, title: '删除文件版本', message: `确认永久删除“${file.original_name}”吗？此操作会同时删除本地文件。` } }

async function confirmDelete() {
  const target = confirmation.value
  if (!target) return
  actingFileId.value = target.item.id
  try {
    if (target.type === 'material') { await api.delete(`/api/materials/${target.item.id}`); workspace.notify('材料及其文件已删除', 'info') }
    else { await api.delete(`/api/material-files/${target.item.id}`); workspace.notify('文件版本已删除', 'info') }
    confirmation.value = null; await load()
  } catch (error) { workspace.notify(error.message, 'error') }
  finally { actingFileId.value = null }
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

function formatTime(value) { return value?.replace('T', ' ').slice(0, 16) || '—' }

onMounted(load)
</script>

<template>
  <section class="materials-page page-enter">
    <div class="material-hero">
      <div><p class="eyebrow">材料进度</p><h2>通用材料准备度</h2><p>每项材料可以保留多个版本，新上传文件自动设为当前版本。</p></div>
      <div class="material-score"><strong>{{ percent }}</strong><span>%</span><p>{{ done }} / {{ materials.length }} 已完成</p></div>
      <div class="material-meter"><span :style="{ width: `${percent}%` }"></span></div>
    </div>
    <div class="materials-toolbar"><div><strong>材料索引</strong><span>共 {{ materials.length }} 项 · 单文件最大 20 MB</span></div><button class="primary-button" type="button" @click="showModal = true"><Plus :size="17" />添加材料</button></div>
    <div v-if="loading" class="loading-inline"><i></i>正在读取材料清单…</div>
    <div v-else class="material-list">
      <article v-for="(item, index) in materials" :key="item.id" class="material-entry" :class="[`material-entry--${item.status}`, { dragging: draggingId === item.id }]" @dragenter.prevent="draggingId = item.id" @dragover.prevent @dragleave.self="draggingId = null" @drop.prevent="dropFile(item, $event)">
        <div class="material-row">
          <span class="material-number">{{ String(index + 1).padStart(2, '0') }}</span>
          <div class="material-icon"><Check v-if="item.status === '已完成'" :size="18" /><FileCheck2 v-else :size="18" /></div>
          <div class="material-info"><h3>{{ item.name }}</h3><input v-model="item.note" placeholder="添加版本或缺失项备注" @blur="update(item, { note: item.note })" /></div>
          <select :value="item.status" aria-label="材料状态" @change="update(item, { status: $event.target.value })"><option v-for="status in statuses" :key="status">{{ status }}</option></select>
          <div class="material-main-actions">
            <input :id="`upload-${item.id}`" type="file" :accept="acceptTypes" hidden @change="uploadFile(item, $event)" />
            <label :for="`upload-${item.id}`" class="upload-button" :class="{ disabled: uploadingId === item.id }"><Upload :size="15" />{{ uploadingId === item.id ? '上传中' : '上传版本' }}</label>
            <button class="icon-button" type="button" aria-label="删除材料" @click.stop="askRemove(item)"><Trash2 :size="16" /></button>
          </div>
        </div>

        <div class="file-versions">
          <header><div><History :size="15" /><strong>文件版本</strong><span>{{ item.files?.length || 0 }}</span></div><small>点击文件名进入内置工作区；旧格式仍可使用系统应用打开</small></header>
          <div v-if="item.files?.length" class="version-list">
            <div v-for="file in item.files" :key="file.id" class="version-row" :class="{ current: file.is_current }">
              <div class="version-badge"><Star v-if="file.is_current" :size="14" fill="currentColor" /><span>{{ file.extension.replace('.', '').toUpperCase() }}</span></div>
              <div class="version-info">
                <button type="button" class="file-name-button" :disabled="actingFileId === file.id" @click="selectedFile = file">{{ file.original_name }}</button>
                <p>{{ formatSize(file.size_bytes) }} · {{ formatTime(file.uploaded_at) }} <b v-if="file.is_current">当前版本</b></p>
              </div>
              <div class="version-actions">
                <button type="button" title="在文档工作区中查看" @click="selectedFile = file"><Eye :size="15" /><span>查看</span></button>
                <button type="button" title="使用系统默认应用打开" @click="fileAction(file, 'open', '已调用系统默认程序打开文件')"><ExternalLink :size="15" /><span>外部打开</span></button>
                <button type="button" title="在资源管理器中定位" @click="fileAction(file, 'reveal', '已在资源管理器中定位文件')"><FolderOpen :size="15" /><span>定位</span></button>
                <a :href="`/api/material-files/${file.id}/download`" title="下载文件"><Download :size="15" /><span>下载</span></a>
                <button v-if="!file.is_current" type="button" title="设为当前版本" @click="fileAction(file, 'current', '已设为当前版本')"><Star :size="15" /><span>设为当前</span></button>
                <button type="button" class="danger-action" title="删除版本" @click.stop="askDeleteFile(file)"><Trash2 :size="15" /><span>删除</span></button>
              </div>
            </div>
          </div>
          <div v-else class="no-files"><Upload :size="17" /><span>尚未上传真实文件</span></div>
        </div>
      </article>
    </div>

    <ModalShell v-if="showModal" title="添加通用材料" eyebrow="添加材料" @close="showModal = false">
      <form class="modal-form" @submit.prevent="create"><label><span>材料名称 *</span><input v-model="draft.name" required placeholder="例如：个人陈述" /></label><label><span>准备状态</span><select v-model="draft.status"><option v-for="status in statuses" :key="status">{{ status }}</option></select></label><label><span>备注</span><textarea v-model="draft.note" rows="3" placeholder="记录版本、缺失项或更新时间"></textarea></label><div class="modal-actions"><button type="button" class="outline-button" @click="showModal = false">取消</button><button type="submit" class="primary-button">确认添加</button></div></form>
    </ModalShell>
    <ConfirmDialog v-if="confirmation" :title="confirmation.title" :message="confirmation.message" confirm-text="永久删除" danger :busy="actingFileId === confirmation.item.id" @cancel="confirmation = null" @confirm="confirmDelete" />
    <DocumentWorkspace v-if="selectedFile" :file="selectedFile" @close="selectedFile = null" />
  </section>
</template>
