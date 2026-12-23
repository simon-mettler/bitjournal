import { useQueryCache } from '@pinia/colada'
import { queryKeys } from '@/shared/lib/queryCache'
import type { Board, BoardSignal } from '@/modules/boards/types'
import type { Signal } from './types'

function applySignalChange(
  changeList: (signals: Signal[]) => Signal[],
  changeBoardSignals: (boardSignals: BoardSignal[]) => BoardSignal[] = (same) => same,
) {
  const cache = useQueryCache()

  const signals = cache.getQueryData<Signal[]>(queryKeys.signals)
  if (signals) cache.setQueryData(queryKeys.signals, changeList(signals))

  const boards = cache.getQueryData<Board[]>(queryKeys.boards)
  if (boards) {
    cache.setQueryData(
      queryKeys.boards,
      boards.map((board) => ({
        ...board,
        board_signals: changeBoardSignals(board.board_signals),
      })),
    )
  }

  void cache.invalidateQueries({ key: queryKeys.signals })
  void cache.invalidateQueries({ key: queryKeys.boards })
}

export function cacheCreatedSignal(created: Signal) {
  applySignalChange((signals) => [...signals, created])
}

export function cacheUpdatedSignal(updated: Signal) {
  applySignalChange(
    (signals) => signals.map((s) => (s.id === updated.id ? updated : s)),
    (boardSignals) =>
      boardSignals.map((bs) => (bs.signal.id === updated.id ? { ...bs, signal: updated } : bs)),
  )
}

export function cacheDeletedSignal(id: string) {
  applySignalChange(
    (signals) => signals.filter((s) => s.id !== id),
    (boardSignals) => boardSignals.filter((bs) => bs.signal.id !== id),
  )
}
