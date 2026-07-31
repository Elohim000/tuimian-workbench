<script setup>
import { AlertTriangle, X } from '@lucide/vue'

defineProps({
  title: { type: String, default: '确认操作' },
  message: { type: String, required: true },
  confirmText: { type: String, default: '确认' },
  danger: { type: Boolean, default: false },
  busy: { type: Boolean, default: false },
})
defineEmits(['confirm', 'cancel'])
</script>

<template>
  <div class="modal-backdrop confirm-backdrop" @click.self="$emit('cancel')">
    <section class="confirm-dialog" role="alertdialog" aria-modal="true" :aria-label="title">
      <button class="confirm-close" type="button" aria-label="关闭" @click="$emit('cancel')"><X :size="18" /></button>
      <div class="confirm-symbol" :class="{ danger }"><AlertTriangle :size="22" /></div>
      <p class="eyebrow">请确认</p>
      <h2>{{ title }}</h2>
      <p>{{ message }}</p>
      <div class="modal-actions">
        <button class="outline-button" type="button" :disabled="busy" @click="$emit('cancel')">取消</button>
        <button class="primary-button" :class="{ 'danger-button': danger }" type="button" :disabled="busy" @click="$emit('confirm')">{{ busy ? '处理中…' : confirmText }}</button>
      </div>
    </section>
  </div>
</template>
