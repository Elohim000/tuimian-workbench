<script setup>
import { computed, onMounted } from 'vue'
import { ArrowRight, CalendarClock, FolderCheck, Newspaper, RefreshCw } from '@lucide/vue'
import StatCard from '../components/StatCard.vue'
import { useWorkspaceStore } from '../stores/workspace'
import { normalizeDate } from '../utils/date'

const workspace = useWorkspaceStore()
const dashboard = computed(() => workspace.dashboard)
const materialPercent = computed(() => {
  const metrics = dashboard.value?.metrics
  return metrics?.materials_total ? Math.round(metrics.materials_done / metrics.materials_total * 100) : 0
})
const actionGroups = computed(() => {
  const actions = dashboard.value?.actions || {}
  return [
    { key: 'today', label: '今日截止', caption: '必须立即确认', tone: 'danger', items: actions.today || [] },
    { key: 'three_days', label: '三日内', caption: '优先推进', tone: 'warning', items: actions.three_days || [] },
    { key: 'overdue', label: '逾期未结束', caption: '更新真实结果', tone: 'danger', items: actions.overdue || [] },
    { key: 'unknown', label: '日期未确认', caption: '回官网核对', tone: 'unknown', items: actions.unknown || [] },
  ]
})

onMounted(() => workspace.loadDashboard().catch((e) => workspace.notify(e.message, 'error')))
</script>

<template>
  <section v-if="dashboard" class="dashboard page-enter">
    <div class="command-hero">
      <div><span class="folio">2026 · 推免申请工作台</span><h2>今天先处理，<em>{{ dashboard.action_count }}</em> 个关键节点。</h2><p>通知提供机会，工作台负责把截止日期变成下一步行动。</p></div>
      <RouterLink to="/notices" class="primary-button">发现新机会 <ArrowRight :size="17" /></RouterLink>
    </div>

    <article class="action-center panel">
      <header class="panel-header"><div><span class="section-number">01</span><div><p class="eyebrow">今日安排</p><h2>今日行动</h2></div></div><RouterLink to="/applications">管理全部申请 <ArrowRight :size="15" /></RouterLink></header>
      <div class="action-grid">
        <section v-for="group in actionGroups" :key="group.key" class="action-lane" :class="`action-lane--${group.tone}`">
          <header><div><strong>{{ group.label }}</strong><span>{{ group.caption }}</span></div><b>{{ group.items.length }}</b></header>
          <RouterLink v-for="item in group.items.slice(0, 3)" :key="item.id" :to="`/applications?open=${item.id}`"><span>{{ item.school }}</span><small>{{ item.title }}</small><ArrowRight :size="14" /></RouterLink>
          <p v-if="!group.items.length">目前没有待处理项目</p>
          <RouterLink v-if="group.items.length > 3" to="/applications" class="lane-more">另有 {{ group.items.length - 3 }} 项 →</RouterLink>
        </section>
      </div>
    </article>

    <div class="stat-grid compact-stats">
      <StatCard index="01" label="公开通知" :value="dashboard.metrics.notices" detail="已整理通知总量" />
      <StatCard index="02" label="我的关注" :value="dashboard.metrics.favorites" detail="候选机会" tone="blue" />
      <StatCard index="03" label="我的申请" :value="dashboard.metrics.applications" detail="已加入工作台" tone="red" />
      <StatCard index="04" label="七日临期" :value="dashboard.metrics.urgent" detail="建议优先处理" tone="amber" />
    </div>

    <div class="dashboard-grid">
      <article class="panel deadline-panel">
        <header class="panel-header"><div><span class="section-number">02</span><div><p class="eyebrow">未来七日</p><h2>近期截止</h2></div></div><RouterLink to="/applications">查看全部 <ArrowRight :size="15" /></RouterLink></header>
        <div v-if="dashboard.urgent.length" class="urgent-list"><RouterLink v-for="item in dashboard.urgent" :key="item.id" :to="`/applications?open=${item.id}`" class="urgent-row"><div class="urgent-day"><strong>{{ normalizeDate(item.deadline)?.day || '—' }}</strong><span>{{ normalizeDate(item.deadline)?.month || '—' }}月</span></div><div><h3>{{ item.school }}</h3><p>{{ item.title }}</p></div><span class="status-chip">{{ item.status }}</span></RouterLink></div>
        <div v-else class="mini-empty"><CalendarClock :size="28" /><p>暂无七日内截止的申请</p></div>
      </article>

      <aside class="dashboard-aside">
        <article class="panel material-progress"><p class="eyebrow">材料进度</p><div class="progress-head"><FolderCheck :size="22" /><strong>{{ materialPercent }}%</strong></div><h3>通用材料完成度</h3><div class="progress-track"><span :style="{ width: `${materialPercent}%` }"></span></div><p>{{ dashboard.metrics.materials_done }} / {{ dashboard.metrics.materials_total }} 项已完成</p><RouterLink to="/materials">检查材料清单 <ArrowRight :size="15" /></RouterLink></article>
        <article class="sync-card"><div><Newspaper :size="20" /><span>通知更新状态</span></div><strong>{{ dashboard.sync?.status === 'success' ? '通知已更新' : dashboard.metrics.notices ? '已有通知可用' : '等待首次同步' }}</strong><p>{{ dashboard.sync?.created_at?.replace('T', ' ') || '尚无同步记录' }}</p><button type="button" :disabled="workspace.loading" @click="workspace.syncNotices().then(() => workspace.loadDashboard()).catch(() => {})"><RefreshCw :size="15" :class="{ spinning: workspace.loading }" />{{ workspace.loading ? '同步中' : '立即同步' }}</button></article>
      </aside>
    </div>
  </section>
  <div v-else class="loading-page"><i></i><p>正在整理今日申请节奏…</p></div>
</template>
