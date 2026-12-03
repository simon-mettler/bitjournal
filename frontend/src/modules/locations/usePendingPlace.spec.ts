import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { effectScope } from 'vue'
import { reversePlace } from './api'
import { usePendingPlace } from './usePendingPlace'

vi.mock('./api', () => ({ reversePlace: vi.fn() }))

const point = { latitude: 47.3769, longitude: 8.5417 }
const saved = { id: 'a', name: 'Home', latitude: 47.37, longitude: 8.54 }

function setup() {
  return effectScope().run(() => usePendingPlace(() => true))!
}

describe('usePendingPlace', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.mocked(reversePlace)
      .mockReset()
      .mockResolvedValue({ data: { result: { ...point, name: 'Looked up', detail: '' } } } as never)
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('names a new point', async () => {
    const place = setup()
    place.pick(point)
    expect(place.resolving.value).toBe(true)

    await vi.runAllTimersAsync()

    expect(place.pending.value?.name).toBe('Looked up')
    expect(place.resolving.value).toBe(false)
  })

  it('keeps a name the user typed', async () => {
    const place = setup()
    place.pick(point)
    place.pending.value!.name = 'Mine'
    place.keepName()

    await vi.runAllTimersAsync()

    expect(place.pending.value?.name).toBe('Mine')
  })

  it('drops a waiting lookup when something else is selected', async () => {
    const place = setup()
    place.pick(point)
    place.show(saved)

    await vi.runAllTimersAsync()

    expect(reversePlace).not.toHaveBeenCalled()
    expect(place.resolving.value).toBe(false)
    expect(place.pending.value?.name).toBe('Home')
  })
})
