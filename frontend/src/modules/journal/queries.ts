import { toValue, type MaybeRefOrGetter } from 'vue'
import { useQuery, useQueryCache } from '@pinia/colada'
import { queryKeys } from '@/shared/lib/queryCache'
import { cursorOf, getEvents, type GetEventsParams } from '@/modules/events/api'
import type { Event } from '@/modules/events/types'

export interface JournalList {
  events: Event[]
  nextCursor: string | null
}

export async function fetchJournal(
  params: GetEventsParams,
  keepCount = 0,
  signal?: AbortSignal,
): Promise<JournalList> {
  const { data } = await getEvents(params)
  let events = data.results
  let nextCursor = cursorOf(data.next)
  while (nextCursor && events.length < keepCount) {
    signal?.throwIfAborted()
    const more = await getEvents({ ...params, cursor: nextCursor })
    events = [...events, ...more.data.results]
    nextCursor = cursorOf(more.data.next)
  }
  return { events, nextCursor }
}

/**
 * The unfiltered journal, cached. Filtered lists are not cached. `enabled` keeps a hidden view
 * from reading the server when the window gets focus.
 */
export function useJournalQuery(enabled: MaybeRefOrGetter<boolean> = true) {
  const cache = useQueryCache()
  const query = useQuery({
    key: queryKeys.journal,
    enabled: () => toValue(enabled),
    query: ({ entry, signal }) => {
      const loaded = (entry.state.value.data as JournalList | undefined)?.events.length
      return fetchJournal({}, loaded, signal)
    },
  })

  const cached = () => cache.getQueryData<JournalList>(queryKeys.journal)

  async function loadMore() {
    const before = cached()
    if (!before?.nextCursor) return
    const { data } = await getEvents({ cursor: before.nextCursor })
    if (cached() !== before) return
    cache.setQueryData(queryKeys.journal, {
      events: [...before.events, ...data.results],
      nextCursor: cursorOf(data.next),
    })
  }

  function remove(id: string) {
    const list = cached()
    if (!list) return
    cache.cancelQueries({ key: queryKeys.journal })
    cache.setQueryData(queryKeys.journal, {
      ...list,
      events: list.events.filter((event) => event.id !== id),
    })
  }

  function invalidate() {
    void cache.invalidateQueries({ key: queryKeys.journal }, false)
  }

  return { ...query, loadMore, remove, invalidate }
}
