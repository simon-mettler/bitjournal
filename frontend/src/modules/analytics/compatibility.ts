import type { Signal } from '@/modules/signals/types'

export function canStack(signals: Signal[]): boolean {
  return new Set(signals.map((signal) => signal.type === 'duration')).size <= 1
}
