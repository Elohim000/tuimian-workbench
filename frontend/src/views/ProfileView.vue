<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { BookOpen, GraduationCap, Languages, Microscope, Save, Target } from '@lucide/vue'
import { api } from '../api'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import { useWorkspaceStore } from '../stores/workspace'

const workspace = useWorkspaceStore()
const saving = ref(false)
const loaded = ref(false)
const savedSnapshot = ref('')
const activeSection = ref('basic')
const showLeaveConfirm = ref(false)
let pendingNavigation = null
let sectionObserver = null
const editableFields = [
  'name', 'phone', 'email', 'university', 'college', 'major', 'grade', 'graduation_year',
  'gpa', 'gpa_scale', 'rank', 'cohort_size', 'cet4', 'cet6', 'ielts', 'toefl',
  'target_major', 'target_direction', 'target_region', 'research', 'competitions', 'honors',
]
const form = reactive(Object.fromEntries(editableFields.map((key) => [key, ''])))

const sections = [
  { id: 'basic', number: '01', title: '基础信息', icon: GraduationCap },
  { id: 'academic', number: '02', title: '学业表现', icon: BookOpen },
  { id: 'language', number: '03', title: '英语能力', icon: Languages },
  { id: 'target', number: '04', title: '目标方向', icon: Target },
  { id: 'experience', number: '05', title: '经历摘要', icon: Microscope },
]
const fieldLabels = { name: '姓名', phone: '手机号', email: '邮箱', university: '本科学校', college: '学院', major: '专业', grade: '年级', graduation_year: '毕业年份', gpa: 'GPA', rank: '专业排名', cet6: 'CET-6', target_major: '目标专业', target_direction: '研究方向', research: '科研经历' }
const completenessFields = Object.keys(fieldLabels)
const editablePayload = () => Object.fromEntries(editableFields.map((key) => [key, form[key]]))
const currentSnapshot = computed(() => JSON.stringify(editablePayload()))
const dirty = computed(() => loaded.value && savedSnapshot.value !== currentSnapshot.value)
const completeness = computed(() => Math.round(completenessFields.filter((key) => String(form[key] || '').trim()).length / completenessFields.length * 100))
const missingFields = computed(() => completenessFields.filter((key) => !String(form[key] || '').trim()).map((key) => fieldLabels[key]))

async function load() {
  try { Object.assign(form, await api.get('/api/profile')); loaded.value = true; savedSnapshot.value = currentSnapshot.value; await nextTick(); observeSections() }
  catch (error) { workspace.notify(error.message, 'error') }
}

async function save() {
  saving.value = true
  try { Object.assign(form, await api.put('/api/profile', editablePayload())); savedSnapshot.value = currentSnapshot.value; workspace.notify('个人档案已保存') }
  catch (error) { workspace.notify(error.message, 'error') }
  finally { saving.value = false }
}

function observeSections() {
  sectionObserver?.disconnect()
  sectionObserver = new IntersectionObserver((entries) => { const visible = entries.filter((entry) => entry.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0]; if (visible) activeSection.value = visible.target.id }, { rootMargin: '-15% 0px -65% 0px', threshold: [0, .25, .6] })
  sections.forEach((section) => { const element = document.getElementById(section.id); if (element) sectionObserver.observe(element) })
}
function beforeUnload(event) { if (!dirty.value) return; event.preventDefault(); event.returnValue = '' }
function confirmLeave() { showLeaveConfirm.value = false; const next = pendingNavigation; pendingNavigation = null; next?.() }
function cancelLeave() { showLeaveConfirm.value = false; const next = pendingNavigation; pendingNavigation = null; next?.(false) }

onBeforeRouteLeave((to, from, next) => { if (!dirty.value) next(); else { pendingNavigation = next; showLeaveConfirm.value = true } })

onMounted(() => { window.addEventListener('beforeunload', beforeUnload); load() })
onBeforeUnmount(() => { window.removeEventListener('beforeunload', beforeUnload); sectionObserver?.disconnect() })
</script>

<template>
  <section class="profile-page page-enter">
    <div v-if="loaded" class="profile-status"><span>档案完整度</span><strong>{{ completeness }}%</strong></div>
    <div v-if="loaded && missingFields.length" class="profile-missing"><strong>建议继续补充</strong><span>{{ missingFields.slice(0, 5).join('、') }}{{ missingFields.length > 5 ? `等 ${missingFields.length} 项` : '' }}</span></div>
    <form v-if="loaded" class="profile-form" @submit.prevent="save">
      <nav class="profile-index" aria-label="档案章节">
        <a v-for="section in sections" :key="section.id" :href="`#${section.id}`" :class="{ active: activeSection === section.id }"><span>{{ section.number }}</span>{{ section.title }}</a>
      </nav>
      <div class="profile-sections">
        <section id="basic" class="form-section">
          <header><GraduationCap :size="21" /><div><span>01</span><h2>基础信息</h2></div></header>
          <div class="field-grid cols-3"><label><span>姓名</span><input v-model="form.name" placeholder="你的姓名" /></label><label><span>手机号</span><input v-model="form.phone" type="tel" inputmode="tel" pattern="1[3-9][0-9]{9}" placeholder="选填，11 位大陆手机号" /></label><label><span>邮箱</span><input v-model="form.email" type="email" placeholder="选填，常用联系邮箱" /></label><label><span>本科学校</span><input v-model="form.university" placeholder="例如：西安交通大学" /></label><label><span>学院</span><input v-model="form.college" placeholder="所在学院" /></label><label><span>专业</span><input v-model="form.major" placeholder="本科专业" /></label><label><span>年级</span><input v-model="form.grade" placeholder="例如：2023级" /></label><label><span>预计毕业年份</span><input v-model="form.graduation_year" inputmode="numeric" placeholder="2027" /></label></div>
        </section>
        <section id="academic" class="form-section">
          <header><BookOpen :size="21" /><div><span>02</span><h2>学业表现</h2></div></header>
          <div class="field-grid"><label><span>当前 GPA</span><input v-model="form.gpa" placeholder="例如：3.76" /></label><label><span>GPA 满分</span><input v-model="form.gpa_scale" placeholder="例如：4.3" /></label><label><span>专业排名</span><input v-model="form.rank" inputmode="numeric" placeholder="例如：5" /></label><label><span>专业总人数</span><input v-model="form.cohort_size" inputmode="numeric" placeholder="例如：120" /></label></div>
        </section>
        <section id="language" class="form-section">
          <header><Languages :size="21" /><div><span>03</span><h2>英语能力</h2></div></header>
          <div class="field-grid cols-4"><label><span>CET-4</span><input v-model="form.cet4" placeholder="分数" /></label><label><span>CET-6</span><input v-model="form.cet6" placeholder="分数" /></label><label><span>IELTS</span><input v-model="form.ielts" placeholder="可留空" /></label><label><span>TOEFL</span><input v-model="form.toefl" placeholder="可留空" /></label></div>
        </section>
        <section id="target" class="form-section">
          <header><Target :size="21" /><div><span>04</span><h2>目标方向</h2></div></header>
          <div class="field-grid cols-3"><label><span>目标专业</span><input v-model="form.target_major" placeholder="例如：控制科学与工程" /></label><label><span>研究方向</span><input v-model="form.target_direction" placeholder="例如：机器人与智能系统" /></label><label><span>意向地区</span><input v-model="form.target_region" placeholder="例如：长三角、北京" /></label></div>
        </section>
        <section id="experience" class="form-section">
          <header><Microscope :size="21" /><div><span>05</span><h2>经历摘要</h2></div></header>
          <label><span>科研经历</span><textarea v-model="form.research" rows="4" placeholder="项目名称、承担工作、结果或产出"></textarea></label><label><span>竞赛经历</span><textarea v-model="form.competitions" rows="3" placeholder="竞赛名称、奖项、个人贡献"></textarea></label><label><span>荣誉奖项</span><textarea v-model="form.honors" rows="3" placeholder="奖学金、荣誉称号等"></textarea></label>
        </section>
        <div class="form-save-bar" :class="{ dirty }"><p>{{ dirty ? '有尚未保存的修改' : `最后更新：${form.updated_at?.replace('T', ' ') || '尚未保存'}` }}</p><button class="primary-button" type="submit" :disabled="saving || !dirty"><Save :size="17" />{{ saving ? '保存中' : dirty ? '保存档案' : '已保存' }}</button></div>
      </div>
    </form>
    <div v-else class="loading-page"><i></i><p>正在打开个人档案…</p></div>
    <ConfirmDialog v-if="showLeaveConfirm" title="尚未保存修改" message="离开当前页面会丢失尚未保存的档案修改。" confirm-text="放弃并离开" danger @cancel="cancelLeave" @confirm="confirmLeave" />
  </section>
</template>
