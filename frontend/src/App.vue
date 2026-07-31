<script setup>
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import AppSidebar from './components/AppSidebar.vue'
import { useWorkspaceStore } from './stores/workspace'

const route = useRoute()
const workspace = useWorkspaceStore()
const dateLabel = new Intl.DateTimeFormat('zh-CN', { month: 'long', day: 'numeric', weekday: 'long' }).format(new Date())
const pageMeta = computed(() => route.meta)
onMounted(() => workspace.loadDashboard().catch(() => {}))
</script>

<template>
  <div class="app-frame">
    <div class="paper-grain" aria-hidden="true"></div>
    <AppSidebar />
    <main class="main-stage">
      <header class="page-header">
        <div>
          <p class="eyebrow">{{ pageMeta.eyebrow }}</p>
          <h1>{{ pageMeta.title }}</h1>
        </div>
        <div class="date-stamp">
          <span>推免日历</span>
          <strong>{{ dateLabel }}</strong>
        </div>
      </header>
      <RouterView v-slot="{ Component }">
        <Transition name="page" mode="out-in">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </main>
    <Transition name="toast">
      <div v-if="workspace.toast" class="toast" :class="`toast--${workspace.toast.tone}`" role="status">
        <i></i>{{ workspace.toast.message }}
      </div>
    </Transition>
  </div>
</template>
