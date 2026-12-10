import { describe, expect, it } from 'vitest'
import { hiddenStatsWidgets, reorderVisible, visibleStatsWidgets } from './statsWidgets'
import type { StatsLayout, StatsWidgetKey } from './types'

const layout: StatsLayout = {
  order: ['total', 'daily_average', 'timeseries', 'heatmap'],
  hidden: ['daily_average'],
  customized: true,
}

describe('stats widgets', () => {
  it('splits the layout into visible and hidden widgets, in order', () => {
    expect(visibleStatsWidgets(layout)).toEqual(['total', 'timeseries', 'heatmap'])
    expect(hiddenStatsWidgets(layout)).toEqual(['daily_average'])
  })

  it('keeps hidden widgets in place when the visible ones are rearranged', () => {
    expect(reorderVisible(layout, ['heatmap', 'total', 'timeseries'])).toEqual([
      'heatmap',
      'daily_average',
      'total',
      'timeseries',
    ])
  })

  it('does not show widgets this version does not know, but keeps them', () => {
    const newer = { ...layout, order: ['streak' as StatsWidgetKey, ...layout.order] }
    expect(visibleStatsWidgets(newer)).toEqual(['total', 'timeseries', 'heatmap'])
    expect(reorderVisible(newer, ['timeseries', 'total', 'heatmap'])[0]).toBe('streak')
  })
})
