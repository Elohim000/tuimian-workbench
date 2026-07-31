import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import AppPagination from '../AppPagination.vue'
import ApplicationSummary from '../ApplicationSummary.vue'

describe('AppPagination', () => {
  it('emits the selected page and disables boundaries', async () => {
    const wrapper = mount(AppPagination, { props: { page: 2, totalPages: 6, total: 151 } })
    expect(wrapper.text()).toContain('第 2 / 6 页')
    await wrapper.findAll('button').find((button) => button.text() === '4').trigger('click')
    expect(wrapper.emitted('change')[0]).toEqual([4])
  })
})

describe('ApplicationSummary', () => {
  it('shows the unknown deadline and emits open', async () => {
    const item = { id: 1, school: '测试大学', title: '夏令营', status: '待了解', deadline: null, note: '', updated_at: '2026-07-31T10:00:00' }
    const wrapper = mount(ApplicationSummary, { props: { item } })
    expect(wrapper.text()).toContain('未确认')
    expect(wrapper.text()).toContain('尚未记录下一步行动')
    await wrapper.trigger('click')
    expect(wrapper.emitted('open')[0]).toEqual([item])
  })
})
