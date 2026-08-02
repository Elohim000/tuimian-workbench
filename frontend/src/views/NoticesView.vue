<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ArrowUpRight, BookmarkPlus, Filter, LayoutList, RefreshCw, Rows3, Search, Star, X } from '@lucide/vue'
import { api } from '../api'
import AppPagination from '../components/AppPagination.vue'
import NoticeTimeline from '../components/NoticeTimeline.vue'
import { useWorkspaceStore } from '../stores/workspace'
import { formatDate, noticeDeadlineMeta } from '../utils/date'

const workspace = useWorkspaceStore()
const notices = ref([])
const total = ref(0)
const totalPages = ref(1)
const loading = ref(true)
const addingId = ref(null)
const favoriteId = ref(null)
const viewMode = ref(localStorage.getItem('notice-view') || 'timeline')
const filters = reactive({ q: '', discipline: '全部', deadline_status: '报名中', favorite_only: false, sort: 'deadline_asc', page: 1, page_size: 30 })
let searchTimer

async function loadNotices({ keepResults = false } = {}) {
  loading.value = true
  try {
    const params = new URLSearchParams()
    Object.entries(filters).forEach(([key, value]) => params.set(key, String(value)))
    const result = await api.get(`/api/notices?${params}`)
    notices.value = result.items
    total.value = result.total
    totalPages.value = result.total_pages
  } catch (error) {
    workspace.notify(error.message, 'error')
    if (!keepResults) notices.value = []
  } finally { loading.value = false }
}

function changeFilters() { filters.page = 1; loadNotices({ keepResults: true }) }
function onSearch() { window.clearTimeout(searchTimer); searchTimer = window.setTimeout(changeFilters, 280) }
function changePage(page) { filters.page = page; loadNotices({ keepResults: true }); window.scrollTo({ top: 0, behavior: 'smooth' }) }
function setView(mode) { viewMode.value = mode; localStorage.setItem('notice-view', mode) }

async function addApplication(notice) {
  addingId.value = notice.id
  try {
    await api.post('/api/applications', { notice_id: notice.id, school: notice.school, title: notice.title, deadline: notice.deadline, status: '待了解', note: '', source_url: notice.source_url })
    notice.is_applied = 1
    workspace.notify(`已将 ${notice.school} 加入申请`)
    workspace.loadDashboard().catch(() => {})
  } catch (error) { workspace.notify(error.message, error.message.includes('已在') ? 'info' : 'error') }
  finally { addingId.value = null }
}

async function toggleFavorite(notice) {
  favoriteId.value = notice.id
  const previous = notice.is_favorite
  notice.is_favorite = previous ? 0 : 1
  try {
    if (previous) await api.delete(`/api/notices/${notice.id}/favorite`)
    else await api.post(`/api/notices/${notice.id}/favorite`, {})
    workspace.notify(previous ? '已取消收藏' : '已加入我的关注', 'info')
    if (filters.favorite_only && previous) await loadNotices({ keepResults: true })
    workspace.loadDashboard().catch(() => {})
  } catch (error) { notice.is_favorite = previous; workspace.notify(error.message, 'error') }
  finally { favoriteId.value = null }
}

async function sync() { try { await workspace.syncNotices(); filters.page = 1; await loadNotices({ keepResults: true }) } catch { /* toast 已处理 */ } }
function clearFilters() { Object.assign(filters, { q: '', discipline: '全部', deadline_status: '报名中', favorite_only: false, sort: 'deadline_asc', page: 1 }); loadNotices({ keepResults: true }) }

onMounted(loadNotices)
</script>

<template>
  <section class="notices-page page-enter">
    <div class="section-intro">
      <div><p>聚合公开通知到本地筛选，不经过广告详情页。</p><span>当前结果 {{ total }} 条 · “通知原文”直达发布来源，信息请以原文为准</span></div>
      <button class="outline-button" type="button" :disabled="workspace.loading" @click="sync"><RefreshCw :size="16" :class="{ spinning: workspace.loading }" />{{ workspace.loading ? '同步中' : '同步通知' }}</button>
    </div>

    <div class="filter-bar notice-filter-bar">
      <label class="search-box"><Search :size="18" /><input v-model="filters.q" type="search" placeholder="搜索学校或通知标题" @input="onSearch" /><button v-if="filters.q" type="button" aria-label="清空搜索" @click="filters.q=''; changeFilters()"><X :size="15" /></button></label>
      <div class="filter-select"><Filter :size="16" /><select v-model="filters.discipline" aria-label="学科分类" @change="changeFilters"><option>全部</option><option>理工类</option><option>经管类</option><option>文法类</option><option>医农类</option></select></div>
      <div class="filter-select"><select v-model="filters.deadline_status" aria-label="截止状态" @change="changeFilters"><option>报名中</option><option>待确认</option><option>已截止</option><option>全部</option></select></div>
      <div class="filter-select sort-select"><select v-model="filters.sort" aria-label="通知排序方式" @change="changeFilters"><option value="deadline_asc">截止最近</option><option value="deadline_desc">截止最远</option><option value="synced_desc">最近同步</option></select></div>
      <button class="favorite-filter" type="button" :class="{ active: filters.favorite_only }" @click="filters.favorite_only=!filters.favorite_only; changeFilters()"><Star :size="15" :fill="filters.favorite_only ? 'currentColor' : 'none'" />我的关注</button>
      <div class="view-switch" aria-label="通知显示方式"><button type="button" :class="{ active: viewMode === 'timeline' }" title="时间线" @click="setView('timeline')"><Rows3 :size="16" /></button><button type="button" :class="{ active: viewMode === 'list' }" title="紧凑列表" @click="setView('list')"><LayoutList :size="16" /></button></div>
      <button class="clear-button" type="button" @click="clearFilters">重置</button>
    </div>

    <div v-if="loading && !notices.length" class="timeline-skeleton"><i v-for="n in 4" :key="n"></i></div>
    <NoticeTimeline v-else-if="viewMode === 'timeline'" :notices="notices" :adding-id="addingId" :favorite-id="favoriteId" @add="addApplication" @favorite="toggleFavorite" />
    <div v-else-if="notices.length" class="notice-table-wrap">
      <table class="notice-table">
        <thead><tr><th>院校与项目</th><th>学科</th><th>截止日期</th><th>状态</th><th>操作</th></tr></thead>
        <tbody><tr v-for="notice in notices" :key="notice.id">
          <td><strong>{{ notice.school }}</strong><span>{{ notice.title }}</span><small>同步于 {{ formatDate(notice.synced_at) }}</small></td>
          <td><span class="discipline-tag">{{ notice.discipline }}</span></td>
          <td>{{ formatDate(notice.deadline) }}</td>
          <td><span class="deadline-pill">{{ noticeDeadlineMeta(notice.deadline).label }}</span></td>
          <td><div class="table-actions"><button type="button" :class="{ active: notice.is_favorite }" :disabled="favoriteId === notice.id" title="收藏" @click="toggleFavorite(notice)"><Star :size="15" :fill="notice.is_favorite ? 'currentColor' : 'none'" /></button><a v-if="notice.source_url" :href="notice.source_url" target="_blank" rel="noopener noreferrer" title="通知原文"><ArrowUpRight :size="15" /></a><button type="button" :disabled="notice.is_applied || addingId === notice.id" title="加入申请" @click="addApplication(notice)"><BookmarkPlus :size="15" />{{ notice.is_applied ? '已加入' : '加入' }}</button></div></td>
        </tr></tbody>
      </table>
    </div>
    <div v-else class="empty-state"><span>空</span><h3>{{ filters.favorite_only ? '还没有收藏通知' : '没有找到符合条件的通知' }}</h3><p>{{ filters.favorite_only ? '点击通知右上角的星标即可加入关注。' : '试试调整筛选条件或清空搜索关键词。' }}</p></div>
    <AppPagination :page="filters.page" :total-pages="totalPages" :total="total" @change="changePage" />
  </section>
</template>
