<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import {
  Download, ExternalLink, FileText, Image, LoaderCircle, Minus,
  Sheet, ShieldCheck, X, ZoomIn,
} from '@lucide/vue'
import { api } from '../api'

const props = defineProps({ file: { type: Object, required: true } })
const emit = defineEmits(['close'])

const TEXT_EXTENSIONS = new Set(['.txt', '.md'])
const SHEET_EXTENSIONS = new Set(['.xlsx', '.csv'])
const state = ref('loading')
const errorMessage = ref('')
const operationError = ref('')
const opening = ref(false)
const textContent = ref('')
const zoom = ref(1)
const pdfPageCount = ref(0)
const pdfContainer = ref(null)
const docxContainer = ref(null)
const imageUrl = ref('')
const workbook = shallowRef(null)
const xlsx = shallowRef(null)
const sheetNames = ref([])
const activeSheet = ref('')
const sheetRows = ref([])
const sheetTruncated = ref(false)
const documentBuffer = shallowRef(null)
const pdfDocument = shallowRef(null)
let renderSequence = 0

const extension = computed(() => props.file.extension?.toLowerCase() || '')
const mode = computed(() => {
  if (extension.value === '.pdf') return 'pdf'
  if (extension.value === '.docx') return 'docx'
  if (SHEET_EXTENSIONS.has(extension.value)) return 'sheet'
  if (TEXT_EXTENSIONS.has(extension.value)) return 'text'
  if (['.png', '.jpg', '.jpeg'].includes(extension.value)) return 'image'
  return 'unsupported'
})
const modeLabel = computed(() => ({
  pdf: 'PDF 文档', docx: 'Word 文档', sheet: '电子表格', text: '文本预览',
  image: '图片预览', unsupported: '外部文件',
}[mode.value]))
const wordCount = computed(() => textContent.value.trim() ? textContent.value.trim().split(/\s+/).length : 0)
const characterCount = computed(() => textContent.value.length)
const columnLabels = computed(() => sheetRows.value[0]?.map((_, index) => spreadsheetColumn(index)) || [])

function spreadsheetColumn(index) {
  let value = index + 1
  let label = ''
  while (value) {
    value -= 1
    label = String.fromCharCode(65 + value % 26) + label
    value = Math.floor(value / 26)
  }
  return label
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

function revokeImageUrl() {
  if (imageUrl.value) URL.revokeObjectURL(imageUrl.value)
  imageUrl.value = ''
}

function decodeText(buffer) {
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(buffer)
  } catch {
    try { return new TextDecoder('gb18030').decode(buffer) }
    catch { return new TextDecoder('utf-8').decode(buffer) }
  }
}

function sanitizeDocxOutput(container) {
  container.querySelectorAll('script, iframe, object, embed').forEach((element) => element.remove())
  container.querySelectorAll('a').forEach((anchor) => {
    const href = anchor.getAttribute('href') || ''
    if (!/^(https?:|mailto:)/i.test(href)) anchor.removeAttribute('href')
    else { anchor.target = '_blank'; anchor.rel = 'noopener noreferrer' }
  })
  container.querySelectorAll('img').forEach((image) => {
    const source = image.getAttribute('src') || ''
    if (!/^(data:|blob:)/i.test(source)) image.removeAttribute('src')
  })
}

async function loadDocument() {
  renderSequence += 1
  revokeImageUrl()
  state.value = 'loading'
  errorMessage.value = ''
  operationError.value = ''
  textContent.value = ''
  workbook.value = null
  pdfDocument.value = null
  sheetRows.value = []
  zoom.value = 1

  if (mode.value === 'unsupported') {
    state.value = 'ready'
    return
  }

  try {
    const response = await fetch(`/api/material-files/${props.file.id}/content`, { cache: 'no-store' })
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}))
      throw new Error(payload.detail || `文件读取失败（${response.status}）`)
    }
    const blob = await response.blob()
    documentBuffer.value = await blob.arrayBuffer()

    if (mode.value === 'text') {
      textContent.value = decodeText(documentBuffer.value)
      state.value = 'ready'
    } else if (mode.value === 'image') {
      imageUrl.value = URL.createObjectURL(blob)
      state.value = 'ready'
    } else if (mode.value === 'sheet') {
      xlsx.value = await import('xlsx')
      workbook.value = xlsx.value.read(documentBuffer.value, { type: 'array', cellStyles: true })
      sheetNames.value = workbook.value.SheetNames
      selectSheet(sheetNames.value[0])
      state.value = 'ready'
    } else if (mode.value === 'docx') {
      state.value = 'ready'
      await nextTick()
      const { renderAsync } = await import('docx-preview')
      docxContainer.value.replaceChildren()
      await renderAsync(documentBuffer.value, docxContainer.value, null, {
        breakPages: true,
        ignoreLastRenderedPageBreak: false,
        renderAltChunks: false,
        useBase64URL: true,
      })
      sanitizeDocxOutput(docxContainer.value)
    } else if (mode.value === 'pdf') {
      const [{ getDocument, GlobalWorkerOptions }, worker] = await Promise.all([
        import('pdfjs-dist'),
        import('pdfjs-dist/build/pdf.worker.min.mjs?url'),
      ])
      GlobalWorkerOptions.workerSrc = worker.default
      pdfDocument.value = await getDocument({ data: new Uint8Array(documentBuffer.value) }).promise
      pdfPageCount.value = pdfDocument.value.numPages
      state.value = 'ready'
      await nextTick()
      await renderPdf()
    }
  } catch (error) {
    errorMessage.value = error.message || '暂时无法读取这个文件'
    state.value = 'error'
  }
}

async function renderPdf() {
  if (!pdfDocument.value || !pdfContainer.value) return
  const sequence = ++renderSequence
  pdfContainer.value.replaceChildren()
  for (let pageNumber = 1; pageNumber <= pdfDocument.value.numPages; pageNumber += 1) {
    if (sequence !== renderSequence) return
    const page = await pdfDocument.value.getPage(pageNumber)
    const viewport = page.getViewport({ scale: 1.15 * zoom.value })
    const frame = document.createElement('figure')
    const canvas = document.createElement('canvas')
    const caption = document.createElement('figcaption')
    const ratio = window.devicePixelRatio || 1
    canvas.width = Math.floor(viewport.width * ratio)
    canvas.height = Math.floor(viewport.height * ratio)
    canvas.style.width = `${viewport.width}px`
    canvas.style.height = `${viewport.height}px`
    caption.textContent = `${pageNumber} / ${pdfDocument.value.numPages}`
    frame.append(canvas, caption)
    pdfContainer.value.append(frame)
    const context = canvas.getContext('2d')
    await page.render({ canvasContext: context, viewport, transform: ratio === 1 ? null : [ratio, 0, 0, ratio, 0, 0] }).promise
  }
}

async function changeZoom(amount) {
  zoom.value = Math.min(1.8, Math.max(.65, Number((zoom.value + amount).toFixed(2))))
  if (mode.value === 'pdf') await renderPdf()
}

function selectSheet(name) {
  activeSheet.value = name
  const worksheet = workbook.value.Sheets[name]
  const range = xlsx.value.utils.decode_range(worksheet['!ref'] || 'A1:H20')
  const rowCount = Math.min(Math.max(range.e.r + 1, 20), 200)
  const columnCount = Math.min(Math.max(range.e.c + 1, 8), 50)
  sheetTruncated.value = range.e.r + 1 > rowCount || range.e.c + 1 > columnCount
  sheetRows.value = Array.from({ length: rowCount }, (_, row) =>
    Array.from({ length: columnCount }, (_, column) => {
      const cell = worksheet[xlsx.value.utils.encode_cell({ r: row, c: column })]
      if (!cell) return ''
      if (cell.f) return `=${cell.f}`
      return cell.v ?? ''
    }),
  )
}

async function openExternally() {
  opening.value = true
  operationError.value = ''
  try { await api.post(`/api/material-files/${props.file.id}/open`, {}) }
  catch (error) { operationError.value = error.message }
  finally { opening.value = false }
}

function requestClose() {
  emit('close')
}

function handleKeydown(event) {
  if (event.key === 'Escape') requestClose()
}

watch(() => props.file.id, loadDocument)
onMounted(() => { window.addEventListener('keydown', handleKeydown); loadDocument() })
onBeforeUnmount(() => { window.removeEventListener('keydown', handleKeydown); revokeImageUrl(); renderSequence += 1 })
</script>

<template>
  <div class="document-workspace" role="dialog" aria-modal="true" :aria-label="`文档工作区：${file.original_name}`">
    <header class="workspace-header">
      <div class="workspace-brand"><span><FileText :size="19" /></span><div><p>DOCUMENT STUDIO</p><strong>文档工作区</strong></div></div>
      <div class="workspace-title"><strong>{{ file.original_name }}</strong><span>{{ modeLabel }} · {{ formatSize(file.size_bytes) }} · 只读预览</span></div>
      <div class="workspace-actions">
        <div v-if="mode === 'pdf' || mode === 'image'" class="zoom-control">
          <button type="button" aria-label="缩小" @click="changeZoom(-.1)"><Minus :size="15" /></button><span>{{ Math.round(zoom * 100) }}%</span><button type="button" aria-label="放大" @click="changeZoom(.1)"><ZoomIn :size="15" /></button>
        </div>
        <a :href="`/api/material-files/${file.id}/download`" title="下载原文件"><Download :size="16" /></a>
        <button type="button" title="使用系统应用打开" :disabled="opening" @click="openExternally"><ExternalLink :size="16" /></button>
        <button type="button" title="关闭工作区" @click="requestClose"><X :size="19" /></button>
      </div>
    </header>

    <div class="workspace-statusbar">
      <span><i></i>安全预览模式 · 原文件不会被修改</span>
      <span v-if="mode === 'pdf'">{{ pdfPageCount }} 页</span>
      <span v-else-if="mode === 'text'">{{ characterCount }} 字符 · {{ wordCount }} 词</span>
      <span v-else><ShieldCheck :size="13" />文件保存在本机</span>
    </div>
    <div v-if="operationError" class="workspace-alert" role="alert"><span>{{ operationError }}</span><button type="button" aria-label="关闭错误提示" @click="operationError = ''"><X :size="14" /></button></div>

    <main class="workspace-canvas" :class="`workspace-canvas--${mode}`">
      <div v-if="state === 'loading'" class="workspace-message"><LoaderCircle class="spin" :size="30" /><strong>正在打开文档</strong><p>解析过程完全在本机完成，请稍候…</p></div>
      <div v-else-if="state === 'error'" class="workspace-message workspace-message--error"><FileText :size="34" /><strong>文档未能打开</strong><p>{{ errorMessage }}</p><button type="button" @click="loadDocument">重新加载</button></div>
      <template v-else>
        <div v-if="mode === 'pdf'" ref="pdfContainer" class="pdf-document"></div>
        <div v-else-if="mode === 'docx'" ref="docxContainer" class="docx-document"></div>
        <div v-else-if="mode === 'image'" class="image-document"><img :src="imageUrl" :alt="file.original_name" :style="{ width: `${zoom * 100}%` }" /></div>
        <div v-else-if="mode === 'text'" class="text-document">
          <div class="text-gutter"><span v-for="line in textContent.split('\n').length" :key="line">{{ line }}</span></div>
          <pre :aria-label="`${file.original_name} 内容`">{{ textContent }}</pre>
        </div>
        <div v-else-if="mode === 'sheet'" class="sheet-document">
          <div class="sheet-tabs"><button v-for="name in sheetNames" :key="name" type="button" :class="{ active: name === activeSheet }" @click="selectSheet(name)"><Sheet :size="13" />{{ name }}</button><span v-if="sheetTruncated">大型工作表仅显示前 200 行、50 列</span></div>
          <div class="sheet-grid-wrap"><table><thead><tr><th></th><th v-for="label in columnLabels" :key="label">{{ label }}</th></tr></thead><tbody><tr v-for="(row, rowIndex) in sheetRows" :key="rowIndex"><th>{{ rowIndex + 1 }}</th><td v-for="(cell, columnIndex) in row" :key="columnIndex"><span>{{ cell }}</span></td></tr></tbody></table></div>
        </div>
        <div v-else class="workspace-message workspace-message--unsupported"><div class="unsupported-mark"><Image v-if="extension === '.zip'" :size="32" /><FileText v-else :size="32" /></div><strong>该格式暂不支持内部解析</strong><p>旧版 DOC、XLS 和压缩包需要使用系统应用打开；文件仍可正常定位与下载。</p><button type="button" @click="openExternally"><ExternalLink :size="15" />使用系统应用打开</button></div>
      </template>
    </main>
  </div>
</template>

<style scoped>
.document-workspace { position: fixed; z-index: 180; inset: 0; display: flex; flex-direction: column; color: var(--ink); background: #dfe3e2; animation: studio-in .22s ease both; }
.workspace-header { min-height: 72px; flex: 0 0 auto; display: grid; grid-template-columns: 220px minmax(0, 1fr) auto; align-items: center; color: #fff; background: var(--ink); border-bottom: 1px solid rgba(255,255,255,.12); box-shadow: 0 7px 30px rgba(13,28,41,.2); }
.workspace-brand { height: 100%; display: flex; align-items: center; gap: 10px; padding: 0 22px; border-right: 1px solid rgba(255,255,255,.12); }
.workspace-brand > span { width: 34px; height: 34px; display: grid; place-items: center; color: #fff; border: 1px solid rgba(255,255,255,.3); }
.workspace-brand p { margin: 0 0 3px; color: #d99a90; font-size: 8px; letter-spacing: .18em; }
.workspace-brand strong { font: 700 15px/1.2 var(--font-display); letter-spacing: .08em; }
.workspace-title { min-width: 0; padding: 0 22px; text-align: center; }
.workspace-title strong, .workspace-title span { display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.workspace-title strong { font: 600 14px/1.3 var(--font-display); }
.workspace-title span { margin-top: 4px; color: rgba(255,255,255,.5); font-size: 9px; }
.workspace-actions { height: 100%; display: flex; align-items: center; gap: 7px; padding: 0 18px; }
.workspace-actions > button, .workspace-actions > a { width: 37px; height: 37px; display: grid; place-items: center; border: 1px solid rgba(255,255,255,.2); color: #fff; background: transparent; cursor: pointer; }
.workspace-actions > button:hover, .workspace-actions > a:hover { background: rgba(255,255,255,.1); border-color: rgba(255,255,255,.45); }
.zoom-control { height: 37px; display: flex; align-items: center; border: 1px solid rgba(255,255,255,.2); }
.zoom-control button { width: 31px; align-self: stretch; display: grid; place-items: center; color: #fff; border: 0; background: transparent; cursor: pointer; }
.zoom-control span { width: 46px; color: rgba(255,255,255,.65); font-size: 9px; text-align: center; }
.workspace-statusbar { min-height: 35px; flex: 0 0 auto; display: flex; justify-content: space-between; align-items: center; padding: 0 23px; color: #63717a; background: var(--paper); border-bottom: 1px solid #cfd5d3; font-size: 9px; letter-spacing: .03em; }
.workspace-statusbar span { display: inline-flex; align-items: center; gap: 7px; }
.workspace-statusbar i { width: 6px; height: 6px; border-radius: 50%; background: var(--green); box-shadow: 0 0 0 3px rgba(57,113,95,.12); }
.workspace-alert { min-height: 38px; flex: 0 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 8px 22px; color: #8d332b; background: #f7e5e1; border-bottom: 1px solid #e4b5ae; font-size: 10px; }
.workspace-alert button { width: 25px; height: 25px; display: grid; place-items: center; color: inherit; border: 0; background: transparent; cursor: pointer; }
.workspace-canvas { min-height: 0; flex: 1; position: relative; overflow: auto; }
.workspace-message { min-height: 100%; display: grid; place-content: center; justify-items: center; padding: 40px; color: #77838a; text-align: center; }
.workspace-message strong { margin-top: 17px; color: var(--ink); font: 700 19px/1.3 var(--font-display); }
.workspace-message p { max-width: 470px; margin: 7px 0 19px; font-size: 11px; line-height: 1.7; }
.workspace-message button { min-height: 37px; padding: 0 15px; display: inline-flex; align-items: center; gap: 7px; color: #fff; background: var(--ink); border: 0; cursor: pointer; }
.workspace-message--error { color: var(--red); }
.pdf-document { min-width: fit-content; display: grid; justify-items: center; gap: 26px; padding: 36px 42px 65px; }
.pdf-document :deep(figure) { margin: 0; position: relative; background: #fff; box-shadow: 0 8px 30px rgba(25,40,49,.18); }
.pdf-document :deep(canvas) { display: block; }
.pdf-document :deep(figcaption) { position: absolute; right: 0; bottom: -20px; color: #738087; font: 9px/1 var(--font-mono); }
.docx-document { min-width: 720px; padding: 34px 20px 70px; }
.docx-document :deep(.docx-wrapper) { padding: 0 !important; background: transparent !important; }
.docx-document :deep(section.docx) { margin: 0 auto 28px !important; box-shadow: 0 8px 30px rgba(25,40,49,.16) !important; }
.image-document { min-height: 100%; display: grid; place-items: start center; padding: 36px; }
.image-document img { max-width: none; height: auto; background: #fff; box-shadow: 0 8px 32px rgba(25,40,49,.18); transition: width .18s ease; }
.text-document { width: min(1040px, calc(100% - 52px)); min-height: calc(100% - 54px); margin: 27px auto; display: grid; grid-template-columns: 52px 1fr; background: #fffefa; border: 1px solid #ccd2cf; box-shadow: 0 12px 40px rgba(25,40,49,.1); }
.text-gutter { padding: 31px 13px; display: flex; flex-direction: column; align-items: flex-end; color: #a3aaa9; background: #f2f1eb; border-right: 1px solid #dddcd4; font: 12px/1.85 var(--font-mono); user-select: none; }
.text-document pre { min-height: calc(100vh - 190px); margin: 0; padding: 29px 34px; overflow: auto; color: #263b49; background: transparent; font: 14px/1.85 var(--font-mono); white-space: pre-wrap; overflow-wrap: anywhere; tab-size: 2; }
.sheet-document { height: 100%; display: flex; flex-direction: column; background: #f7f8f6; }
.sheet-tabs { min-height: 42px; flex: 0 0 auto; display: flex; align-items: center; gap: 3px; padding: 6px 14px 0; background: #e8ebe8; border-bottom: 1px solid #cbd1cf; }
.sheet-tabs button { align-self: stretch; min-width: 100px; padding: 0 15px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; border: 1px solid transparent; border-bottom: 0; color: #69767c; background: transparent; font-size: 10px; cursor: pointer; }
.sheet-tabs button.active { color: var(--ink); background: #fff; border-color: #cbd1cf; }
.sheet-tabs span { margin-left: auto; color: var(--amber); font-size: 9px; }
.sheet-grid-wrap { min-height: 0; flex: 1; overflow: auto; }
.sheet-grid-wrap table { border-collapse: separate; border-spacing: 0; background: #fff; font-size: 10px; }
.sheet-grid-wrap th { position: sticky; z-index: 2; top: 0; min-width: 92px; height: 27px; color: #718087; background: #edf0ed; border-right: 1px solid #d6dbd8; border-bottom: 1px solid #ccd2cf; font-weight: 600; }
.sheet-grid-wrap th:first-child { left: 0; z-index: 4; min-width: 42px; }
.sheet-grid-wrap tbody th { left: 0; min-width: 42px; }
.sheet-grid-wrap td { min-width: 92px; height: 29px; padding: 0; border-right: 1px solid #e0e3e0; border-bottom: 1px solid #e0e3e0; }
.sheet-grid-wrap td span { min-height: 29px; display: flex; align-items: center; padding: 0 7px; color: #30444f; white-space: nowrap; }
.unsupported-mark { width: 70px; height: 70px; display: grid; place-items: center; color: var(--ink-2); background: var(--paper); border: 1px solid #cbd1cf; box-shadow: 8px 8px 0 rgba(23,50,77,.06); }
.spin { animation: studio-spin .8s linear infinite; }
@keyframes studio-spin { to { transform: rotate(360deg); } }
@keyframes studio-in { from { opacity: 0; transform: scale(.99); } }
@media (max-width: 900px) {
  .workspace-header { grid-template-columns: minmax(0, 1fr) auto; }
  .workspace-brand { display: none; }
  .workspace-title { text-align: left; }
  .workspace-actions { padding-left: 0; }
  .workspace-actions > a, .zoom-control { display: none; }
}
@media (max-width: 600px) {
  .workspace-header { min-height: 64px; }
  .workspace-title span, .workspace-actions > button[title="使用系统应用打开"] { display: none; }
  .workspace-statusbar { padding: 0 12px; }
  .workspace-statusbar span:last-child { display: none; }
  .text-document { width: 100%; min-height: 100%; margin: 0; border: 0; grid-template-columns: 42px 1fr; }
  .text-document pre { padding: 23px 18px; }
}
</style>
