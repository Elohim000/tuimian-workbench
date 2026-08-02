<script setup>
import { computed } from 'vue'
import { ArrowUpRight, BookmarkPlus, CalendarClock, Star } from '@lucide/vue'
import { formatDate, noticeDeadlineMeta } from '../utils/date'

const props = defineProps({ notices: { type: Array, default: () => [] }, addingId: Number, favoriteId: Number })
defineEmits(['add', 'favorite'])

const groups = computed(() => {
  const grouped = new Map()
  props.notices.forEach((notice) => {
    const key = formatDate(notice.deadline)
    if (!grouped.has(key)) grouped.set(key, [])
    grouped.get(key).push(notice)
  })
  return [...grouped.entries()].map(([date, items]) => ({ date, items }))
})

const dayMeta = noticeDeadlineMeta
</script>

<template>
  <div v-if="groups.length" class="timeline">
    <section v-for="group in groups" :key="group.date" class="timeline-group" :class="`timeline-group--${dayMeta(group.date).tone}`">
      <div class="timeline-date">
        <span>{{ dayMeta(group.date).month }}</span>
        <strong>{{ dayMeta(group.date).label }}</strong>
      </div>
      <div class="timeline-node" aria-hidden="true"><span></span></div>
      <div class="timeline-cards">
        <article v-for="notice in group.items" :key="notice.id" class="notice-card">
          <div class="notice-topline">
            <span class="discipline-tag">{{ notice.discipline }}</span>
            <button class="favorite-button" type="button" :class="{ active: notice.is_favorite }" :disabled="favoriteId === notice.id" :aria-label="notice.is_favorite ? '取消收藏' : '收藏通知'" @click="$emit('favorite', notice)"><Star :size="16" :fill="notice.is_favorite ? 'currentColor' : 'none'" /></button>
          </div>
          <h3>{{ notice.school }}</h3>
          <p>{{ notice.title }}</p>
          <div class="notice-actions">
            <div><a v-if="notice.source_url" :href="notice.source_url" target="_blank" rel="noopener noreferrer" class="text-link">通知原文 <ArrowUpRight :size="15" /></a><span v-else class="muted-link"><CalendarClock :size="15" /> 来源未确认</span><small>同步于 {{ formatDate(notice.synced_at) }}</small></div>
            <button type="button" class="bookmark-button" :disabled="addingId === notice.id || notice.is_applied" @click="$emit('add', notice)">
              <BookmarkPlus :size="16" /> {{ notice.is_applied ? '已加入' : addingId === notice.id ? '加入中' : '加入申请' }}
            </button>
          </div>
        </article>
      </div>
    </section>
  </div>
  <div v-else class="empty-state">
    <span>空</span><h3>没有找到符合条件的通知</h3><p>试试调整筛选条件或清空搜索关键词。</p>
  </div>
</template>
