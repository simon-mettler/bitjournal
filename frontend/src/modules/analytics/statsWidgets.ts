import { CALCULATION_LABELS } from './calculations'
import type { StatsLayout, StatsWidgetKey } from './types'

export const STATS_WIDGETS: Record<StatsWidgetKey, { title: string; wide: boolean }> = {
  total: { title: CALCULATION_LABELS.total, wide: false },
  daily_average: { title: CALCULATION_LABELS.daily_average, wide: false },
  average: { title: 'Avg per entry', wide: false },
  timeseries: { title: 'Over time', wide: true },
  day_of_week: { title: 'By day of week', wide: true },
  heatmap: { title: 'By day & hour', wide: true },
}

function known(keys: StatsWidgetKey[]): StatsWidgetKey[] {
  return keys.filter((key) => key in STATS_WIDGETS)
}

export function visibleStatsWidgets(layout: StatsLayout): StatsWidgetKey[] {
  return known(layout.order).filter((key) => !layout.hidden.includes(key))
}

export function hiddenStatsWidgets(layout: StatsLayout): StatsWidgetKey[] {
  return known(layout.order).filter((key) => layout.hidden.includes(key))
}

export function reorderVisible(layout: StatsLayout, visible: StatsWidgetKey[]): StatsWidgetKey[] {
  const next = [...visible]
  return layout.order.map((key) => (visible.includes(key) ? next.shift()! : key))
}
