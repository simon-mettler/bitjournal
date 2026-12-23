import { computed } from 'vue'
import { useQuery, useQueryCache } from '@pinia/colada'
import { queryKeys } from '@/shared/lib/queryCache'
import { boardWritesIdle } from '@/shared/lib/boardWriteQueue'
import { getBoards } from './api'
import type { Board } from './types'

/** All of the user's boards, cached across views. */
export function useBoardsQuery() {
  const cache = useQueryCache()
  const query = useQuery({
    key: queryKeys.boards,
    query: async ({ signal }) => {
      await boardWritesIdle()
      signal.throwIfAborted()
      return (await getBoards()).data
    },
  })

  const boards = computed<Board[]>({
    get: () => query.data.value ?? [],
    set: (list) => {
      cache.setQueryData(queryKeys.boards, list)
      void cache.invalidateQueries({ key: queryKeys.boards })
    },
  })

  return { ...query, boards }
}
