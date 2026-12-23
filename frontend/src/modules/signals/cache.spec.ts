import { useQueryCache } from '@pinia/colada'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'

import { queryKeys } from '@/shared/lib/queryCache'
import { cacheCreatedSignal, cacheDeletedSignal, cacheUpdatedSignal } from './cache'
import type { Board } from '@/modules/boards/types'
import type { Signal } from './types'

const signal = (id: string, name = id) => ({ id, name }) as Signal
const board = (...signals: Signal[]) =>
  ({ id: 'b', board_signals: signals.map((s, order) => ({ signal: s, order })) }) as Board

const names = () =>
  useQueryCache()
    .getQueryData<Signal[]>(queryKeys.signals)
    ?.map((s) => s.name)
const boardNames = () =>
  useQueryCache()
    .getQueryData<Board[]>(queryKeys.boards)?.[0]
    ?.board_signals.map((bs) => bs.signal.name)

describe('signal cache', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  function fill() {
    const cache = useQueryCache()
    cache.setQueryData(queryKeys.signals, [signal('a'), signal('b')])
    cache.setQueryData(queryKeys.boards, [board(signal('a'), signal('b'))])
  }

  it('adds a created signal to the list', () => {
    fill()
    cacheCreatedSignal(signal('c'))
    expect(names()).toEqual(['a', 'b', 'c'])
    expect(boardNames()).toEqual(['a', 'b'])
  })

  it('updates a signal in the list and in boards', () => {
    fill()
    cacheUpdatedSignal(signal('a', 'renamed'))
    expect(names()).toEqual(['renamed', 'b'])
    expect(boardNames()).toEqual(['renamed', 'b'])
  })

  it('removes a deleted signal from the list and from boards', () => {
    fill()
    cacheDeletedSignal('a')
    expect(names()).toEqual(['b'])
    expect(boardNames()).toEqual(['b'])
  })

  it('does not make up a list that was never loaded', () => {
    cacheCreatedSignal(signal('c'))
    expect(names()).toBeUndefined()
  })
})
