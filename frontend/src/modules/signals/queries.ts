import { computed } from 'vue'
import { useQuery } from '@pinia/colada'
import { queryKeys } from '@/shared/lib/queryCache'
import { getSignals } from './api'

/** All of the user's signals, cached across views. */
export function useSignalsQuery() {
  const query = useQuery({
    key: queryKeys.signals,
    query: async () => (await getSignals()).data,
  })
  const signals = computed(() => query.data.value ?? [])

  return { ...query, signals }
}
