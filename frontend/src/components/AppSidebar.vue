<script setup>
import { LayoutDashboard, Newspaper, ClipboardList, UserRound, FolderCheck, DatabaseBackup } from '@lucide/vue'
import appIcon from '../assets/app-icon.png'
import { selectSidebarQuote } from '../data/quotes'

const quote = selectSidebarQuote()

const navItems = [
  { to: '/', label: '总览', caption: '今日节奏', icon: LayoutDashboard },
  { to: '/notices', label: '保研通知', caption: '发现机会', icon: Newspaper },
  { to: '/applications', label: '我的申请', caption: '推进进度', icon: ClipboardList },
  { to: '/profile', label: '个人档案', caption: '通用信息', icon: UserRound },
  { to: '/materials', label: '材料清单', caption: '准备状态', icon: FolderCheck },
  { to: '/backup', label: '数据与备份', caption: '妥善留存', icon: DatabaseBackup },
]
</script>

<template>
  <aside class="sidebar">
    <div class="brand-block">
      <img class="brand-seal" :src="appIcon" alt="" />
      <div>
        <strong>推免申请工作台</strong>
        <span>TUIMIAN WORKBENCH</span>
      </div>
    </div>
    <nav class="side-nav" aria-label="主导航">
      <RouterLink v-for="item in navItems" :key="item.to" :to="item.to" class="nav-item">
        <component :is="item.icon" :size="19" :stroke-width="1.8" />
        <span><b>{{ item.label }}</b><small>{{ item.caption }}</small></span>
      </RouterLink>
    </nav>
    <div class="sidebar-note">
      <span>沿途一语</span>
      <p>{{ quote.text }}</p>
      <cite v-if="quote.source">—— {{ quote.source }}</cite>
    </div>
  </aside>

  <nav class="mobile-nav" aria-label="移动端导航">
    <RouterLink v-for="item in navItems" :key="item.to" :to="item.to">
      <component :is="item.icon" :size="20" />
      <span>{{ item.label.replace('保研', '').replace('个人', '') }}</span>
    </RouterLink>
  </nav>
</template>
