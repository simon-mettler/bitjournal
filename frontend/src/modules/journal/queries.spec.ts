import { PiniaColada } from '@pinia/colada'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

const getEvents = vi.fn()
vi.mock('@/modules/events/api', () => ({
  getEvents: (params: unknown) => getEvents(params),
  cursorOf: (next: string | null) => next,
}))

import { coladaOptions } from '@/shared/lib/queryCache'
import { useJournalQuery } from './queries'

const page = (next: string | null, ...ids: string[]) => ({
  data: { next, results: ids.map((id) => ({ id })) },
})

async function openJournal() {
  const pinia = createPinia()
  setActivePinia(pinia)
  let journal!: ReturnType<typeof useJournalQuery>
  const View = defineComponent({
    setup() {
      journal = useJournalQuery()
      return () => h('div')
    },
  })
  mount(View, { global: { plugins: [pinia, [PiniaColada, coladaOptions]] } })
  await flushPromises()
  const ids = () => journal.data.value?.events.map((e) => e.id)
  return { journal, ids }
}

describe('journal query', () => {
  beforeEach(() => getEvents.mockReset())

  it('keeps what "load more" added when it refreshes', async () => {
    getEvents.mockResolvedValueOnce(page('2', 'a', 'b'))
    const { journal, ids } = await openJournal()

    getEvents.mockResolvedValueOnce(page(null, 'c'))
    await journal.loadMore()
    expect(ids()).toEqual(['a', 'b', 'c'])

    getEvents
      .mockResolvedValueOnce(page('2', 'new', 'a'))
      .mockResolvedValueOnce(page(null, 'b', 'c'))
    await journal.refetch()

    expect(ids()).toEqual(['new', 'a', 'b', 'c'])
    expect(getEvents).toHaveBeenLastCalledWith({ cursor: '2' })
  })

  it('drops a further page that no longer follows the list', async () => {
    getEvents.mockResolvedValueOnce(page('2', 'a'))
    const { journal, ids } = await openJournal()

    let answer!: (res: ReturnType<typeof page>) => void
    getEvents.mockReturnValueOnce(new Promise((resolve) => (answer = resolve)))
    const more = journal.loadMore()
    getEvents.mockResolvedValueOnce(page('2', 'new'))
    await journal.refetch()
    answer(page(null, 'b'))
    await more

    expect(ids()).toEqual(['new'])
  })

  it('removes a deleted event, also from a response already on its way', async () => {
    getEvents.mockResolvedValueOnce(page(null, 'a', 'b'))
    const { journal, ids } = await openJournal()

    let answer!: (res: ReturnType<typeof page>) => void
    getEvents.mockReturnValueOnce(new Promise((resolve) => (answer = resolve)))
    void journal.refetch()
    journal.remove('a')
    answer(page(null, 'a', 'b'))
    await flushPromises()

    expect(ids()).toEqual(['b'])
  })
})
