<script setup>
defineProps({ index: String, label: String, value: [String, Number], detail: String, tone: { type: String, default: 'ink' } })
</script>

<template>
  <article class="stat-card" :class="`stat-card--${tone}`">
    <span class="stat-index">{{ index }}</span>
    <p>{{ label }}</p>
    <strong>{{ value }}</strong>
    <small>{{ detail }}</small>
  </article>
</template>

