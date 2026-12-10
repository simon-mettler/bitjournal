import { describe, expect, it } from 'vitest'
import type { Signal } from '@/modules/signals/types'
import { canStack } from './compatibility'

const signals = (...types: Signal['type'][]) => types.map((type) => ({ type }) as Signal)

describe('canStack', () => {
  it('mixes tallies, ranges and values', () => {
    expect(canStack(signals('tally', 'range', 'value'))).toBe(true)
  })

  it('keeps durations among themselves', () => {
    expect(canStack(signals('duration', 'duration'))).toBe(true)
    expect(canStack(signals('duration', 'value'))).toBe(false)
    expect(canStack(signals('tally', 'duration'))).toBe(false)
  })

  it('allows a single signal or none', () => {
    expect(canStack(signals('duration'))).toBe(true)
    expect(canStack([])).toBe(true)
  })
})
