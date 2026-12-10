<script setup lang="ts">
import { computed, ref } from 'vue'
import { format } from 'echarts/core'
import Chart from '@/shared/ui/components/Chart.vue'
import { chartColors, signalColor } from '@/modules/analytics/chartColors'
import { averageLineSeries, categoryAxis, tooltipStyle } from '@/modules/analytics/chartOptions'
import {
  durationAxisScale,
  formatDurationAxisLabel,
  formatNumber,
  formatStatValue,
  parseIsoDate,
} from '@/modules/analytics/format'
import { tooltipBesidePointer } from '@/modules/analytics/tooltipPosition'
import type { StackedTimeseries } from '@/modules/analytics/types'
import type { Signal } from '@/modules/signals/types'
import type { EChartsOption } from 'echarts'

const props = defineProps<{
  signals: Signal[] // in the order of the stack, the first at the bottom
  timeseries: StackedTimeseries
  height?: number
}>()

// Used when signals share a colour, which is the user's choice per signal.
const FALLBACK_COLORS = [
  '#f59e0b',
  '#7c3aed',
  '#10b981',
  '#ef4444',
  '#0ea5e9',
  '#ec4899',
  '#84cc16',
]

const parts = computed(() => {
  const used = new Set<string>()
  return props.signals.flatMap((signal) => {
    const series = props.timeseries.series.find((s) => s.signal_id === signal.id)
    if (!series) return []
    let color = signalColor(signal)
    if (used.has(color.toLowerCase())) {
      color = FALLBACK_COLORS.find((c) => !used.has(c)) ?? color
    }
    used.add(color.toLowerCase())
    return [{ signal, series, color }]
  })
})

// Parts hidden by clicking the legend. They are left out of the chart, the sums and the axis.
const hidden = ref(new Set<string>())

const visibleParts = computed(() => parts.value.filter((part) => !hidden.value.has(part.signal.id)))

function toggle(signalId: string) {
  const next = new Set(hidden.value)
  if (!next.delete(signalId)) next.add(signalId)
  hidden.value = next
}

const shortDateFormat = new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric' })
const formatShortDate = (value: string) => shortDateFormat.format(parseIsoDate(value))

const isWeekly = computed(() => props.timeseries.step === 'week')
const trendName = computed(() => (isWeekly.value ? '4-week avg' : '7-day avg'))
const trend = computed(() => (hidden.value.size === 0 ? props.timeseries.total_trend : null))

const steps = computed(() =>
  props.timeseries.points.map((point, index) => {
    const present = visibleParts.value.flatMap((part) => part.series.values[index] ?? [])
    const range = isWeekly.value
      ? `${formatShortDate(point.start)} - ${formatShortDate(point.end)}`
      : point.start
    return {
      label: point.partial ? `${range} (incomplete)` : range,
      axisLabel: formatShortDate(point.start),
      partial: point.partial,
      sum: present.length ? present.reduce((a, b) => a + b, 0) : null,
    }
  }),
)

const formatTotal = computed(() => {
  const unit = (signal: Signal) => `${signal.type}:${signal.value_config?.unit ?? ''}`
  const first = props.signals[0]
  return props.signals.every((signal) => unit(signal) === unit(first))
    ? (value: number) => formatStatValue(first, value)
    : formatNumber
})
const tooltipRow = (dot: string, name: string, value: string, bold = true) =>
  `<div style="display:flex;gap:12px;justify-content:space-between"><span>${dot}${format.encodeHTML(name)}</span>${
    bold ? `<b>${value}</b>` : value
  }</div>`

function tooltipText(index: number): string {
  const step = steps.value[index]
  if (!step) return ''
  const dot = (color: string) =>
    `<span style="display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:6px;background:${color}"></span>`
  const rows = visibleParts.value
    .map((part) => {
      const value = part.series.values[index]
      return tooltipRow(
        dot(part.color),
        part.signal.name,
        value == null ? '–' : formatStatValue(part.signal, value),
      )
    })
    .reverse()
  const sum = step.sum === null ? '–' : formatTotal.value(step.sum)
  rows.push(
    `<div style="border-top:1px solid currentColor;margin-top:3px">${tooltipRow('', 'Total', sum)}</div>`,
  )
  const average = trend.value?.[index]
  if (average != null) {
    rows.push(tooltipRow('', trendName.value, formatTotal.value(average), false))
  }
  return `${step.label}${rows.join('')}`
}

const isDuration = computed(() => props.signals[0]?.type === 'duration')

const yAxis = computed<EChartsOption['yAxis']>(() => {
  const top = Math.max(
    0,
    ...steps.value.map((s) => s.sum ?? 0),
    ...(trend.value ?? []).map((v) => v ?? 0),
  )
  const scale = isDuration.value ? durationAxisScale(top) : null
  return {
    type: 'value',
    splitLine: { lineStyle: { color: chartColors.gridLine } },
    axisLabel: {
      color: chartColors.axisLabel,
      formatter: scale ? (value: number) => formatDurationAxisLabel(value) : undefined,
    },
    ...(scale && { max: scale.max, interval: scale.interval }),
  }
})

const option = computed<EChartsOption>(() => ({
  tooltip: {
    trigger: 'axis',
    position: tooltipBesidePointer,
    formatter: (params) => tooltipText((Array.isArray(params) ? params[0] : params).dataIndex),
    ...tooltipStyle,
  },
  grid: {
    left: 0,
    right: 16,
    top: 16,
    bottom: 8,
    outerBoundsMode: 'same',
    outerBoundsContain: 'axisLabel',
  },
  xAxis: categoryAxis(
    steps.value.map((s) => s.label),
    (index) => steps.value[index].axisLabel,
  ),
  yAxis: yAxis.value,
  series: [
    ...visibleParts.value.map(({ signal, series, color }) => ({
      name: signal.name,
      type: 'bar' as const,
      stack: 'stack',
      barMaxWidth: 24,
      data: series.values.map((value, index) => ({
        value,
        itemStyle: steps.value[index]?.partial ? { opacity: 0.45 } : undefined,
      })),
      itemStyle: {
        color,
        borderColor: chartColors.surface,
        borderWidth: steps.value.length <= 31 ? 0.5 : 0,
      },
    })),
    ...(trend.value ? [averageLineSeries(trendName.value, trend.value)] : []),
  ],
}))
</script>

<template>
  <Chart :option="option" :height="height" />
  <ul class="legend">
    <li v-for="part in parts" :key="part.signal.id">
      <button
        type="button"
        class="legend-item"
        :class="{ off: hidden.has(part.signal.id) }"
        :aria-pressed="!hidden.has(part.signal.id)"
        :title="hidden.has(part.signal.id) ? 'Show' : 'Hide'"
        @click="toggle(part.signal.id)"
      >
        <span class="swatch" :style="{ backgroundColor: part.color }" />
        {{ part.signal.name }}
      </button>
    </li>
    <li v-if="trend">
      <span class="dash" />
      {{ trendName }}
    </li>
  </ul>
</template>

<style scoped>
.legend {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 4px 14px;
  margin: 0;
  padding: 0 var(--spacing-sm);
  list-style: none;
  font-size: var(--font-size-sm);
  color: var(--chart-axis-label);
}

.legend li {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.legend-item {
  all: unset;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.legend-item:focus-visible {
  box-shadow: var(--input-shadow-focus);
}

.legend-item.off {
  opacity: 0.45;
}

.legend-item.off .swatch {
  background-color: var(--chart-axis-label) !important;
}

.swatch {
  flex-shrink: 0;
  width: 10px;
  height: 10px;
  border-radius: 2px;
}

.dash {
  flex-shrink: 0;
  width: 14px;
  border-top: 2px dashed var(--chart-category-label);
}
</style>
