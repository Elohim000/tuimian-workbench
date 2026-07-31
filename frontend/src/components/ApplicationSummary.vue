<script setup>
import { ArrowUpRight, CalendarDays } from '@lucide/vue'
import { applicationDeadlineMeta, formatDate } from '../utils/date'
defineProps({ item: { type: Object, required: true }, compact: Boolean })
defineEmits(['open'])

const deadlineMeta = applicationDeadlineMeta
</script>

<template>
  <article class="application-summary" :class="{ compact }" tabindex="0" role="button" @click="$emit('open', item)" @keydown.enter="$emit('open', item)">
    <header><span class="school-mark">{{ item.school.slice(0, 1) }}</span><div><h3>{{ item.school }}</h3><p>{{ item.title }}</p></div><span class="status-chip">{{ item.status }}</span></header>
    <div class="application-summary-meta"><span :class="`deadline-tone--${deadlineMeta(item.deadline).tone}`"><CalendarDays :size="14" />{{ deadlineMeta(item.deadline).text }}</span><small>更新于 {{ formatDate(item.updated_at) }}</small></div>
    <p class="application-note">{{ item.note || '尚未记录下一步行动' }}</p>
    <footer><span>打开申请详情</span><ArrowUpRight :size="15" /></footer>
  </article>
</template>
