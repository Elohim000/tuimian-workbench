import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import * as XLSX from 'xlsx'
import DocumentWorkspace from '../DocumentWorkspace.vue'

vi.mock('../../api', () => ({
  api: {
    post: vi.fn(),
  },
}))

const textFile = {
  id: 7,
  original_name: '个人陈述.md',
  extension: '.md',
  size_bytes: 12,
}

afterEach(() => {
  vi.clearAllMocks()
  vi.unstubAllGlobals()
})

describe('DocumentWorkspace', () => {
  it('loads text documents in read-only mode', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('初稿内容', { status: 200 })))
    const wrapper = mount(DocumentWorkspace, { props: { file: textFile } })

    await flushPromises()
    expect(wrapper.get('.text-document pre').text()).toBe('初稿内容')
    expect(wrapper.text()).toContain('安全预览模式')
    wrapper.unmount()
  })

  it('offers an external fallback for unsupported legacy formats', async () => {
    const wrapper = mount(DocumentWorkspace, {
      props: { file: { ...textFile, extension: '.doc', original_name: '旧版简历.doc' } },
    })
    await flushPromises()
    expect(wrapper.text()).toContain('该格式暂不支持内部解析')
    wrapper.unmount()
  })

  it('renders spreadsheet cells in read-only mode', async () => {
    const workbook = XLSX.utils.book_new()
    XLSX.utils.book_append_sheet(workbook, XLSX.utils.aoa_to_sheet([['姓名', '成绩'], ['小研', 92]]), '申请表')
    const bytes = XLSX.write(workbook, { type: 'array', bookType: 'xlsx' })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      blob: async () => ({ arrayBuffer: async () => bytes }),
    }))
    const wrapper = mount(DocumentWorkspace, {
      props: { file: { ...textFile, id: 9, original_name: '成绩单.xlsx', extension: '.xlsx' } },
    })

    await flushPromises()
    const cells = wrapper.findAll('.sheet-grid-wrap td span')
    expect(cells[0].text()).toBe('姓名')
    expect(cells[9].text()).toBe('92')
    wrapper.unmount()
  })
})
