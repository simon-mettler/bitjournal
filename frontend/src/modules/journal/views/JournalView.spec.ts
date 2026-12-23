import { CalendarDate } from '@internationalized/date'
import { PiniaColada } from '@pinia/colada'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, KeepAlive, ref } from 'vue'

const getEvents = vi.fn()
vi.mock('@/modules/events/api', () => ({
  getEvents: (params: unknown) => getEvents(params),
  cursorOf: (next: string | null) => next,
  deleteEvent: vi.fn(),
}))

import { useAuthStore } from '@/modules/authentication/store'
import { SCROLL_KEY } from '@/shared/lib/useAppShellScroll'
import { coladaOptions, STALE_TIME } from '@/shared/lib/queryCache'
import { markStale } from '@/shared/lib/staleness'
import JournalView from './JournalView.vue'

// A token like the backend's, as far as the auth store reads it.
const token = (userId: string) => `h.${btoa(JSON.stringify({ user_id: userId }))}.s`

const respond = (...notes: string[]) =>
  getEvents.mockResolvedValue({
    data: {
      next: null,
      results: notes.map((note) => ({
        id: note,
        note,
        occurred_at: '2026-01-01T12:00:00Z',
        entries: [],
        place: null,
      })),
    },
  })

// The journal kept alive, as in the app shell.
async function openJournal() {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore().setAccessToken(token('1'))
  const shown = ref(true)
  const Host = defineComponent({
    setup: () => () => h(KeepAlive, null, { default: () => (shown.value ? h(JournalView) : null) }),
  })
  const wrapper = mount(Host, {
    global: {
      plugins: [pinia, [PiniaColada, coladaOptions]],
      provide: { [SCROLL_KEY as symbol]: { y: ref(0) } },
      stubs: {
        AppShellHeader: true,
        AlertDialog: true,
        Collapsible: { template: '<div><slot /></div>' },
        DatePicker: {
          emits: ['update:modelValue'],
          setup:
            (_: unknown, { emit }: { emit: (e: 'update:modelValue', v: CalendarDate) => void }) =>
            () =>
              h('button', {
                class: 'pick-date',
                onClick: () => emit('update:modelValue', new CalendarDate(2026, 1, 2)),
              }),
        },
        SignalPickerDialog: true,
        ToggleGroup: true,
        JournalEventCard: { props: ['event'], template: '<p class="note">{{ event.note }}</p>' },
      },
    },
  })
  await flushPromises()

  const show = async (visible: boolean) => {
    shown.value = visible
    await flushPromises()
  }
  const notes = () => wrapper.findAll('.note').map((note) => note.text())
  const filterByDate = async () => {
    await wrapper.find('.pick-date').trigger('click')
    await wrapper.find('.show-results-button').trigger('click')
    await flushPromises()
  }
  return { show, notes, filterByDate }
}

describe('journal view', () => {
  beforeEach(() => {
    getEvents.mockReset()
    vi.useFakeTimers()
  })
  afterEach(() => vi.useRealTimers())

  it('does not request again when reopened within the stale time', async () => {
    respond('mine')
    const view = await openJournal()

    await view.show(false)
    await view.show(true)

    expect(view.notes()).toEqual(['mine'])
    expect(getEvents).toHaveBeenCalledTimes(1)
  })

  it('refreshes when reopened after the stale time', async () => {
    respond('mine')
    const view = await openJournal()

    await view.show(false)
    respond('from another device', 'mine')
    await vi.advanceTimersByTimeAsync(STALE_TIME + 1000)
    expect(getEvents).toHaveBeenCalledTimes(1) // not while hidden
    await view.show(true)

    expect(view.notes()).toEqual(['from another device', 'mine'])
    expect(getEvents).toHaveBeenCalledTimes(2)
  })

  it('refreshes when reopened after a change', async () => {
    respond('mine')
    const view = await openJournal()

    await view.show(false)
    respond('new entry', 'mine')
    markStale('journal')
    await view.show(true)

    expect(view.notes()).toEqual(['new entry', 'mine'])
  })

  it('does not show the previous user their list after a sign-out', async () => {
    respond('first user')
    const view = await openJournal()
    await view.show(false)

    const auth = useAuthStore()
    auth.clearSession()
    respond('second user')
    auth.setAccessToken(token('2'))
    await view.show(true)

    expect(view.notes()).toEqual(['second user'])
  })

  it('does not show the previous user their filtered list after a sign-out', async () => {
    respond('first user')
    const view = await openJournal()
    respond('first user, filtered')
    await view.filterByDate()
    expect(view.notes()).toEqual(['first user, filtered'])
    await view.show(false)

    const auth = useAuthStore()
    auth.clearSession()
    respond('second user')
    auth.setAccessToken(token('2'))
    await view.show(true)

    expect(view.notes()).toEqual(['second user'])
  })
})
