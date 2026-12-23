import { useQueryCache, type PiniaColadaOptions } from '@pinia/colada'

export const STALE_TIME = 60 * 1000

export const coladaOptions: PiniaColadaOptions = {
  queryOptions: { staleTime: STALE_TIME, gcTime: false },
}

export const queryKeys = {
  signals: ['signals'],
  boards: ['boards'],
  journal: ['journal'],
}

export function clearQueryCache() {
  const cache = useQueryCache()
  for (const entry of cache.getEntries()) {
    cache.setEntryState(entry, { status: 'pending', data: undefined, error: null })
    cache.invalidate(entry)
  }
}
