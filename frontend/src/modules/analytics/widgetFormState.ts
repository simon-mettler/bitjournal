import type { AnalyticsWidget, WidgetConfig, WidgetTimeframe, WidgetType } from './types'
import type { AnalyticsWidgetPayload } from './api'
import { widgetDefinition } from './widgetRegistry'

export interface WidgetFormState {
  type: WidgetType
  title: string
  signalIds: string[]
  config: WidgetConfig
  timeframe: WidgetTimeframe
  periodStart: string | undefined
  days: number
}

export function defaultWidgetFormState(type: WidgetType = 'value'): WidgetFormState {
  return {
    type,
    title: '',
    signalIds: [],
    config: widgetDefinition(type).defaultConfig(),
    timeframe: 'this_week',
    periodStart: undefined,
    days: 7,
  }
}

export function widgetToFormState(widget: AnalyticsWidget): WidgetFormState {
  return {
    type: widget.type,
    title: widget.title,
    signalIds: widget.signals.map((signal) => signal.id),
    config: { ...widget.config },
    timeframe: widget.timeframe,
    periodStart: widget.period_start ?? undefined,
    days: widget.days ?? 7,
  }
}

export function formStateToPayload(state: WidgetFormState): AnalyticsWidgetPayload {
  return {
    type: state.type,
    title: state.title.trim(),
    signal_ids: state.signalIds,
    config: state.config,
    timeframe: state.timeframe,
    period_start: state.periodStart ?? null,
    days: state.days ?? null,
  } as AnalyticsWidgetPayload
}
