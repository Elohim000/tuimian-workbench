<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ArrowUpRight, CalendarDays, Columns3, ListTree, Plus, Save, Trash2 } from '@lucide/vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import ApplicationSummary from '../components/ApplicationSummary.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import ModalShell from '../components/ModalShell.vue'
import SideDrawer from '../components/SideDrawer.vue'
import { useWorkspaceStore } from '../stores/workspace'
import { formatDate, formatDateTime, formatShortDate } from '../utils/date'

const workspace = useWorkspaceStore()
const route = useRoute()
const router = useRouter()
const applications = ref([])
const statuses = ref([])
const activeStatus = ref('全部')
const loading = ref(true)
const showModal = ref(false)
const selected = ref(null)
const deleting = ref(null)
const savingId = ref(null)
const viewMode = ref(localStorage.getItem('application-view') || 'timeline')
const draft = reactive({ school: '', title: '', deadline: '', status: '待了解', note: '', source_url: '' })

const filtered = computed(() => activeStatus.value === '全部' ? applications.value : applications.value.filter((item) => item.status === activeStatus.value))
const grouped = computed(() => {
  const map = new Map()
  filtered.value.forEach((item) => { const key = formatDate(item.deadline); if (!map.has(key)) map.set(key, []); map.get(key).push(item) })
  return [...map.entries()].map(([date, items]) => ({ date, items }))
})
const statusCounts = computed(() => {
  const counts = { 全部: applications.value.length }
  applications.value.forEach((item) => { counts[item.status] = (counts[item.status] || 0) + 1 })
  return counts
})

async function load() {
  loading.value = true
  try {
    const result = await api.get('/api/applications')
    applications.value = result.items
    statuses.value = result.statuses
    const target = Number(route.query.open)
    if (target) selected.value = applications.value.find((item) => item.id === target) || null
  } catch (error) { workspace.notify(error.message, 'error') }
  finally { loading.value = false }
}

async function update(item, changes) {
  savingId.value = item.id
  try {
    const updated = await api.patch(`/api/applications/${item.id}`, changes)
    Object.assign(item, updated)
    workspace.notify('申请进度已保存')
    workspace.loadDashboard().catch(() => {})
  } catch (error) { workspace.notify(error.message, 'error'); await load() }
  finally { savingId.value = null }
}

async function confirmDelete() {
  const item = deleting.value
  if (!item) return
  savingId.value = item.id
  try {
    await api.delete(`/api/applications/${item.id}`)
    deleting.value = null; selected.value = null
    workspace.notify('申请记录已删除', 'info')
    await load(); workspace.loadDashboard().catch(() => {})
  } catch (error) { workspace.notify(error.message, 'error') }
  finally { savingId.value = null }
}

async function create() {
  try {
    await api.post('/api/applications', { ...draft, deadline: draft.deadline || null })
    showModal.value = false
    Object.assign(draft, { school: '', title: '', deadline: '', status: '待了解', note: '', source_url: '' })
    workspace.notify('手动申请已创建'); await load(); workspace.loadDashboard().catch(() => {})
  } catch (error) { workspace.notify(error.message, 'error') }
}

function openDetail(item) { selected.value = item; router.replace({ query: { ...route.query, open: item.id } }) }
function closeDetail() { selected.value = null; const query = { ...route.query }; delete query.open; router.replace({ query }) }
function chooseStatus(status) { activeStatus.value = status }
function setView(mode) { viewMode.value = mode; localStorage.setItem('application-view', mode) }
const dateLabel = formatShortDate

onMounted(load)
</script>

<template>
  <section class="applications-page page-enter">
    <div class="section-intro application-intro">
      <div><p>用摘要查看进展，在详情中维护状态、日期和下一步行动。</p><span>状态支持自由调整，不强制单向流转</span></div>
      <button class="primary-button" type="button" @click="showModal = true"><Plus :size="17" />手动添加</button>
    </div>

    <div class="application-toolbar">
      <div class="status-tabs" role="tablist" aria-label="申请状态筛选"><button v-for="status in ['全部', ...statuses]" :key="status" type="button" :class="{ active: activeStatus === status }" @click="chooseStatus(status)">{{ status }} <span>{{ statusCounts[status] || 0 }}</span></button></div>
      <div class="view-switch"><button type="button" :class="{ active: viewMode === 'timeline' }" title="时间线" @click="setView('timeline')"><ListTree :size="16" /></button><button type="button" :class="{ active: viewMode === 'board' }" title="状态看板" @click="setView('board')"><Columns3 :size="16" /></button></div>
    </div>

    <div v-if="loading" class="loading-inline"><i></i>正在读取申请记录…</div>
    <div v-else-if="filtered.length && viewMode === 'timeline'" class="application-timeline">
      <section v-for="group in grouped" :key="group.date" class="application-group">
        <div class="application-date"><CalendarDays :size="17" /><strong>{{ dateLabel(group.date) }}</strong></div><div class="application-line"></div>
        <div class="application-stack"><ApplicationSummary v-for="item in group.items" :key="item.id" :item="item" @open="openDetail" /></div>
      </section>
    </div>
    <div v-else-if="filtered.length" class="application-board">
      <section v-for="status in statuses" :key="status" class="board-column" v-show="activeStatus === '全部' || activeStatus === status">
        <header><strong>{{ status }}</strong><span>{{ statusCounts[status] || 0 }}</span></header>
        <div><ApplicationSummary v-for="item in applications.filter((entry) => entry.status === status)" :key="item.id" :item="item" compact @open="openDetail" /><p v-if="!statusCounts[status]" class="board-empty">暂无记录</p></div>
      </section>
    </div>
    <div v-else class="empty-state"><span>始</span><h3>这里还没有申请</h3><p>去通知页挑选目标，或手动添加一个申请。</p><RouterLink to="/notices" class="text-link">浏览保研通知 →</RouterLink></div>

    <SideDrawer v-if="selected" :title="selected.school" eyebrow="申请详情" @close="closeDetail">
      <div class="drawer-summary"><span class="status-chip">{{ selected.status }}</span><p>{{ selected.title }}</p><small>{{ savingId === selected.id ? '正在保存…' : `最后更新 ${formatDateTime(selected.updated_at).slice(0, 16)}` }}</small></div>
      <div class="drawer-form">
        <label><span>当前状态</span><select :value="selected.status" @change="update(selected, { status: $event.target.value })"><option v-for="status in statuses" :key="status">{{ status }}</option></select></label>
        <label><span>截止日期</span><input :value="selected.deadline || ''" type="date" @change="update(selected, { deadline: $event.target.value || null })" /></label>
        <label><span>官网或报名地址</span><input v-model="selected.source_url" type="url" placeholder="https://…" @blur="update(selected, { source_url: selected.source_url })" /></label>
        <label><span>下一步行动与备注</span><textarea v-model="selected.note" rows="7" placeholder="记录报名账号、待处理事项或结果…" @blur="update(selected, { note: selected.note })"></textarea></label>
        <a v-if="selected.source_url" :href="selected.source_url" target="_blank" rel="noopener" class="outline-button">打开官网 <ArrowUpRight :size="15" /></a>
      </div>
      <div class="drawer-danger"><div><strong>删除申请记录</strong><p>只删除工作台记录，不会删除原始通知。</p></div><button type="button" @click="deleting = selected"><Trash2 :size="16" />删除</button></div>
    </SideDrawer>

    <ModalShell v-if="showModal" title="添加申请" eyebrow="新建申请" @close="showModal = false">
      <form class="modal-form" @submit.prevent="create">
        <div class="field-grid"><label><span>学校名称 *</span><input v-model="draft.school" required placeholder="例如：浙江大学" /></label><label><span>截止日期</span><input v-model="draft.deadline" type="date" /></label></div>
        <label><span>项目或通知名称 *</span><input v-model="draft.title" required placeholder="例如：控制学院优秀大学生夏令营" /></label>
        <label><span>当前状态</span><select v-model="draft.status"><option v-for="status in statuses" :key="status">{{ status }}</option></select></label>
        <label><span>官网或报名地址</span><input v-model="draft.source_url" type="url" placeholder="https://…" /></label>
        <label><span>备注</span><textarea v-model="draft.note" rows="3" placeholder="记录下一步行动"></textarea></label>
        <div class="modal-actions"><button type="button" class="outline-button" @click="showModal = false">取消</button><button type="submit" class="primary-button"><Save :size="16" />保存申请</button></div>
      </form>
    </ModalShell>
    <ConfirmDialog v-if="deleting" title="删除申请" :message="`确认删除“${deleting.school}”的申请记录吗？`" confirm-text="删除申请" danger :busy="savingId === deleting.id" @cancel="deleting = null" @confirm="confirmDelete" />
  </section>
</template>
