<script setup lang="ts">
import { computed } from 'vue'
import StackedChart from '@/modules/analytics/components/StackedChart.vue'
import WidgetMeta from '@/modules/analytics/components/WidgetMeta.vue'
import { CALCULATION_LABELS } from '@/modules/analytics/calculations'
import { formatWidgetTimeframe } from '@/modules/analytics/format'
import type {
  AnalyticsWidgetOf,
  AnalyticsWidgetValue,
  StackedTimeseries,
} from '@/modules/analytics/types'

const props = defineProps<{
  widget: AnalyticsWidgetOf<'stacked'>
  data?: AnalyticsWidgetValue
}>()

const stack = computed<StackedTimeseries | null>(() => {
  const timeseries = props.data?.timeseries
  return timeseries && 'series' in timeseries ? timeseries : null
})
</script>

<template>
  <p v-if="data?.count === 0" class="widget-chart-placeholder">No entries in this period</p>
  <p v-else-if="!stack" class="widget-chart-placeholder">…</p>
  <StackedChart v-else :signals="widget.signals" :timeseries="stack" :height="220" />
  <WidgetMeta>{{ CALCULATION_LABELS.total }} · {{ formatWidgetTimeframe(widget) }}</WidgetMeta>
</template>

<style scoped>
.widget-chart-placeholder {
  height: 220px;
  margin: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--input-color-label);
}
</style>
