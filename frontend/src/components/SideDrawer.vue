<script setup>
import { X } from '@lucide/vue'
defineProps({ title: String, eyebrow: String })
defineEmits(['close'])
</script>

<template>
  <div class="drawer-backdrop" @click.self="$emit('close')">
    <aside class="side-drawer" role="dialog" aria-modal="true" :aria-label="title">
      <header>
        <div><p class="eyebrow">{{ eyebrow }}</p><h2>{{ title }}</h2></div>
        <button class="icon-button" type="button" aria-label="关闭详情" @click="$emit('close')"><X :size="20" /></button>
      </header>
      <div class="drawer-body"><slot /></div>
    </aside>
  </div>
</template>
