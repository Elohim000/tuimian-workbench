import { createRouter, createWebHistory } from 'vue-router'
import DashboardView from './views/DashboardView.vue'
import NoticesView from './views/NoticesView.vue'
import ApplicationsView from './views/ApplicationsView.vue'
import ProfileView from './views/ProfileView.vue'
import MaterialsView from './views/MaterialsView.vue'
import BackupView from './views/BackupView.vue'

const routes = [
  { path: '/', name: 'dashboard', component: DashboardView, meta: { title: '今日总览', eyebrow: '申请节奏' } },
  { path: '/notices', name: 'notices', component: NoticesView, meta: { title: '保研通知', eyebrow: '发现机会' } },
  { path: '/applications', name: 'applications', component: ApplicationsView, meta: { title: '我的申请', eyebrow: '推进进度' } },
  { path: '/profile', name: 'profile', component: ProfileView, meta: { title: '个人档案', eyebrow: '通用信息' } },
  { path: '/materials', name: 'materials', component: MaterialsView, meta: { title: '材料清单', eyebrow: '准备状态' } },
  { path: '/backup', name: 'backup', component: BackupView, meta: { title: '数据与备份', eyebrow: '妥善留存' } },
]

export default createRouter({ history: createWebHistory(), routes })
