<script setup>
import { ChevronLeft, ChevronRight } from '@lucide/vue'
import { computed } from 'vue'

const props = defineProps({ page: Number, totalPages: Number, total: Number })
const emit = defineEmits(['change'])
const pages = computed(() => {
  const start = Math.max(1, Math.min(props.page - 2, props.totalPages - 4))
  const end = Math.min(props.totalPages, start + 4)
  return Array.from({ length: Math.max(0, end - start + 1) }, (_, index) => start + index)
})
</script>

<template>
  <nav v-if="totalPages > 1" class="pagination" aria-label="通知分页">
    <span>共 {{ total }} 条 · 第 {{ page }} / {{ totalPages }} 页</span>
    <div>
      <button type="button" :disabled="page <= 1" aria-label="上一页" @click="emit('change', page - 1)"><ChevronLeft :size="16" /></button>
      <button v-for="item in pages" :key="item" type="button" :class="{ active: item === page }" @click="emit('change', item)">{{ item }}</button>
      <button type="button" :disabled="page >= totalPages" aria-label="下一页" @click="emit('change', page + 1)"><ChevronRight :size="16" /></button>
    </div>
  </nav>
</template>
