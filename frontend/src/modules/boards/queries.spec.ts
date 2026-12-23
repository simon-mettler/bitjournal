import { PiniaColada } from '@pinia/colada'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

const getBoards = vi.fn()
vi.mock('./api', () => ({ getBoards: () => getBoards() }))

import { enqueueBoardWrite } from '@/shared/lib/boardWriteQueue'
import { clearQueryCache, coladaOptions, STALE_TIME } from '@/shared/lib/queryCache'
import { useBoardsQuery } from './queries'
import type { Board } from './types'

const board = (id: string, name = id): Board => ({
  id,
  name,
  order: 0,
  board_signals: [],
  created_at: '',
})
const respond = (...boards: Board[]) => getBoards.mockResolvedValue({ data: boards })

let pinia: Pinia

// A view using the boards, like the tracking page.
async function openView() {
  let query!: ReturnType<typeof useBoardsQuery>
  const View = defineComponent({
    setup() {
      query = useBoardsQuery()
      return () => h('div')
    },
  })
  const wrapper = mount(View, { global: { plugins: [pinia, [PiniaColada, coladaOptions]] } })
  await flushPromises()
  return { wrapper, query, names: () => query.boards.value.map((b) => b.name) }
}

describe('boards query', () => {
  beforeEach(() => {
    pinia = createPinia()
    setActivePinia(pinia)
    getBoards.mockReset()
    vi.useFakeTimers()
  })
  afterEach(() => vi.useRealTimers())

  it('does not request again within the stale time', async () => {
    respond(board('a'))
    const first = await openView()
    first.wrapper.unmount()

    await vi.advanceTimersByTimeAsync(STALE_TIME - 1000)
    const second = await openView()

    expect(second.names()).toEqual(['a'])
    expect(second.query.isPending.value).toBe(false)
    expect(getBoards).toHaveBeenCalledTimes(1)
  })

  it('shows the cached list and refreshes it after the stale time', async () => {
    respond(board('a'))
    const first = await openView()
    first.wrapper.unmount()

    await vi.advanceTimersByTimeAsync(STALE_TIME + 1000)
    respond(board('a'), board('b'))
    const second = await openView()

    expect(second.names()).toEqual(['a', 'b'])
    expect(getBoards).toHaveBeenCalledTimes(2)
  })

  it('shows a local change at once and reads the server only after the write', async () => {
    respond(board('a'))
    const view = await openView()

    let finishWrite!: () => void
    view.query.boards.value = [board('a', 'renamed')]
    void enqueueBoardWrite(() => new Promise<void>((resolve) => (finishWrite = resolve)))
    await flushPromises()

    expect(view.names()).toEqual(['renamed'])
    expect(getBoards).toHaveBeenCalledTimes(1)

    respond(board('a', 'renamed'))
    finishWrite()
    await flushPromises()

    expect(getBoards).toHaveBeenCalledTimes(2)
    expect(view.names()).toEqual(['renamed'])
  })

  it('goes back to the server state when a write fails', async () => {
    respond(board('a'))
    const view = await openView()

    view.query.boards.value = [board('a', 'not saved')]
    await enqueueBoardWrite(() => Promise.reject(new Error('offline'))).catch(() => {})
    await flushPromises()

    expect(view.names()).toEqual(['a'])
  })

  it('ignores a response that was on its way when the list changed', async () => {
    respond(board('a'))
    const view = await openView()

    let answerOld!: (res: { data: Board[] }) => void
    getBoards.mockReturnValueOnce(new Promise((resolve) => (answerOld = resolve)))
    void view.query.refetch()
    await flushPromises()

    respond(board('a', 'new'))
    view.query.boards.value = [board('a', 'new')]
    answerOld({ data: [board('a', 'old')] })
    await flushPromises()

    expect(view.names()).toEqual(['new'])
  })

  it('forgets the boards when the cache is cleared', async () => {
    respond(board('a'))
    const first = await openView()
    first.wrapper.unmount()

    clearQueryCache()
    respond(board('other user'))
    const second = await openView()

    expect(second.names()).toEqual(['other user'])
    expect(getBoards).toHaveBeenCalledTimes(2)
  })
})
