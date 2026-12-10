<script setup lang="ts">
import { ref, type Ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { Check, ChevronLeft, ChevronRight, Pencil, X } from '@lucide/vue'
import { today, getLocalTimeZone, type CalendarDate } from '@internationalized/date'
import AppShellHeader from '@/shared/ui/layout/AppShellHeader.vue'
import Header from '@/shared/ui/components/Header.vue'
import StatValue from '@/modules/analytics/components/StatValue.vue'
import IconButton from '@/shared/ui/components/IconButton.vue'
import Button from '@/shared/ui/components/Button.vue'
import AddTile from '@/shared/ui/components/AddTile.vue'
import ToggleGroup from '@/shared/ui/components/ToggleGroup.vue'
import Select from '@/shared/ui/components/Select.vue'
import TimeseriesChart from '@/modules/analytics/components/TimeseriesChart.vue'
import DayOfWeekChart from '@/modules/analytics/components/DayOfWeekChart.vue'
import HeatmapChart from '@/modules/analytics/components/HeatmapChart.vue'
import WidgetFrame from '@/modules/analytics/components/WidgetFrame.vue'
import WidgetGrid from '@/modules/analytics/components/WidgetGrid.vue'
import { getSignal } from '@/modules/signals/api'
import { getSignalStats, resetStatsLayout, saveStatsLayout } from '@/modules/analytics/api'
import {
  STATS_WIDGETS,
  hiddenStatsWidgets,
  reorderVisible,
  visibleStatsWidgets,
} from '@/modules/analytics/statsWidgets'
import { calculationOptions, countsEmptyDaysAsZero } from '@/modules/analytics/calculations'
import { formatStatParts, formatPeriodRange, shiftPeriod } from '@/modules/analytics/format'
import { useToast } from '@/shared/lib/useToast'
import { enqueueBoardWrite } from '@/shared/lib/boardWriteQueue'
import { useSignalStatsUiStore } from '@/modules/analytics/store/signalStatsUiStore'
import type { Signal } from '@/modules/signals/types'
import type { SignalStats, StatsLayout, StatsWidgetKey } from '@/modules/analytics/types'

const route = useRoute()
const router = useRouter()
const toaster = useToast()

const chartTypeOptions = [
  { value: 'bar' as const, label: 'Bar' },
  { value: 'line' as const, label: 'Line' },
]

const timeframeOptions = [
  { value: 'week', label: 'Week' },
  { value: 'month', label: 'Month' },
  { value: 'quarter', label: 'Quarter' },
  { value: 'year', label: 'Year' },
]

const signalStatsUiStore = useSignalStatsUiStore()
const { timeframe, chartType, calculations } = storeToRefs(signalStatsUiStore)
const anchorDate = ref<CalendarDate>(today(getLocalTimeZone())) as Ref<CalendarDate>

const signalId = route.params.id as string
const signal = ref<Signal | null>(null)
const stats = ref<SignalStats | null>(null)

const chosenCalculation = computed(() => calculations.value[signalId])

const calculationModel = computed({
  get: () => chosenCalculation.value ?? stats.value?.calculation ?? 'total',
  set: (value) => (calculations.value[signalId] = value),
})

const isNextDisabled = computed(() => {
  if (!stats.value) return true
  return today(getLocalTimeZone()).toString() < stats.value.period.end
})

async function loadSignal() {
  try {
    const { data } = await getSignal(signalId)
    signal.value = data
  } catch (err) {
    console.error(err)
    toaster.toast({ description: 'Failed to load signal', variant: 'danger' })
  }
}

let statsRequest = 0

async function loadStats({ refreshLayout = false } = {}) {
  const request = ++statsRequest
  try {
    const { data } = await getSignalStats(signalId, {
      timeframe: timeframe.value,
      periodStart: anchorDate.value.toString(),
      calculation: chosenCalculation.value,
    })
    if (request !== statsRequest) return
    stats.value = data
    // later responses may be older than changes still being saved
    if (refreshLayout || !layout.value) layout.value = data.layout
  } catch (err) {
    if (request !== statsRequest) return
    console.error(err)
    toaster.toast({ description: 'Failed to load signal stats', variant: 'danger' })
  }
}

// WIDGETS

const editing = ref(false)
const layout = ref<StatsLayout | null>(null)
let layoutRevision = 0

const visibleWidgets = computed<StatsWidgetKey[]>({
  get: () => (layout.value ? visibleStatsWidgets(layout.value) : []),
  set: (visible) => {
    if (layout.value) layout.value.order = reorderVisible(layout.value, visible)
  },
})
const hiddenWidgets = computed(() => (layout.value ? hiddenStatsWidgets(layout.value) : []))
const showsCharts = computed(() => visibleWidgets.value.some((key) => STATS_WIDGETS[key].wide))

function persistLayout() {
  if (!layout.value) return
  layout.value.customized = true
  layoutRevision++
  const payload = { order: [...layout.value.order], hidden: [...layout.value.hidden] }
  enqueueBoardWrite(() => saveStatsLayout(signalId, payload)).catch(() => {
    toaster.toast({ description: 'Could not save the layout.', variant: 'danger' })
    void loadStats({ refreshLayout: true })
  })
}

function hideWidget(key: StatsWidgetKey) {
  if (!layout.value) return
  layout.value.hidden = [...layout.value.hidden, key]
  persistLayout()
}

function showWidget(key: StatsWidgetKey) {
  if (!layout.value) return
  layout.value.hidden = layout.value.hidden.filter((hidden) => hidden !== key)
  persistLayout()
}

async function resetLayout() {
  const revision = ++layoutRevision
  try {
    const { data } = await enqueueBoardWrite(() => resetStatsLayout(signalId))
    if (revision === layoutRevision) layout.value = data
  } catch {
    toaster.toast({ description: 'Could not reset the layout.', variant: 'danger' })
  }
}

function widgetTitle(key: StatsWidgetKey) {
  return STATS_WIDGETS[key].title + (key === 'heatmap' ? heatmapTitleNote.value : '')
}

const heatmapTitleNote = computed(() => {
  if (stats.value?.calculation !== 'daily_average' || !signal.value) return ''
  if (signal.value.summary_method === 'total') return ' (total)'
  return countsEmptyDaysAsZero(signal.value) ? ' (logged entries only)' : ''
})

function tileParts(signal: Signal, value: number | null) {
  return value === null ? [{ text: '–' }] : formatStatParts(signal, value)
}

function goToPreviousPeriod() {
  anchorDate.value = shiftPeriod(anchorDate.value, timeframe.value, -1)
}

function goToNextPeriod() {
  if (isNextDisabled.value) return
  anchorDate.value = shiftPeriod(anchorDate.value, timeframe.value, 1)
}

watch([timeframe, anchorDate, chosenCalculation], () => loadStats())

onMounted(() => {
  void loadSignal()
  void loadStats()
})
</script>

<template>
  <AppShellHeader>
    <Header
      :heading="editing ? 'Edit stats' : (signal?.name ?? 'Signal stats')"
      :style="{ '--header-color-heading': editing ? undefined : signal?.color }"
    >
      <template #actions>
        <div class="header-buttons">
          <IconButton
            v-if="editing"
            variant="primary"
            aria-label="Done editing"
            @click="editing = false"
          >
            <Check />
          </IconButton>
          <IconButton
            v-else-if="layout"
            variant="tertiary"
            aria-label="Edit stats"
            @click="editing = true"
          >
            <Pencil />
          </IconButton>
          <IconButton variant="tertiary" aria-label="Close" @click="router.back()">
            <X />
          </IconButton>
        </div>
      </template>
    </Header>
  </AppShellHeader>

  <div class="signal-stats-content">
    <div class="stats-controls">
      <div class="period-controls">
        <Select
          v-model="timeframe"
          :options="timeframeOptions"
          variant="float"
          class="timeframe-select"
        />
        <div class="period-nav">
          <IconButton
            variant="tertiary"
            size="sm"
            aria-label="Previous period"
            @click="goToPreviousPeriod"
          >
            <ChevronLeft />
          </IconButton>
          <span class="period-range">{{ stats ? formatPeriodRange(stats.period) : '' }}</span>
          <IconButton
            variant="tertiary"
            size="sm"
            aria-label="Next period"
            :disabled="isNextDisabled"
            @click="goToNextPeriod"
          >
            <ChevronRight />
          </IconButton>
        </div>
      </div>

      <div v-if="signal && stats && showsCharts" class="calculation-switch">
        <span class="stats-label">Charts show</span>
        <ToggleGroup v-model="calculationModel" :options="calculationOptions(signal)" />
      </div>
    </div>

    <p v-if="!signal || !stats || !layout" class="stats-section">Loading...</p>
    <template v-else>
      <WidgetGrid v-model:items="visibleWidgets" :editing="editing" @sorted="persistLayout">
        <WidgetFrame
          v-for="key in visibleWidgets"
          :key="key"
          :title="widgetTitle(key)"
          :editing="editing"
          :wide="STATS_WIDGETS[key].wide"
        >
          <template #actions>
            <IconButton
              v-if="editing"
              variant="tertiary"
              size="sm"
              :aria-label="`Hide ${STATS_WIDGETS[key].title}`"
              @click="hideWidget(key)"
            >
              <X />
            </IconButton>
            <ToggleGroup
              v-else-if="key === 'timeseries'"
              v-model="chartType"
              :options="chartTypeOptions"
            />
          </template>

          <TimeseriesChart
            v-if="key === 'timeseries'"
            :signal="signal"
            :timeseries="stats.timeseries"
            :calculation="stats.calculation"
            :chart-type="chartType"
          />
          <DayOfWeekChart
            v-else-if="key === 'day_of_week'"
            :signal="signal"
            :calculation="stats.calculation"
            :day-of-week="stats.day_of_week"
          />
          <HeatmapChart
            v-else-if="key === 'heatmap'"
            :signal="signal"
            :calculation="stats.calculation"
            :heatmap="stats.heatmap"
          />
          <StatValue v-else class="stat-tile-value" :parts="tileParts(signal, stats[key])" />
        </WidgetFrame>
      </WidgetGrid>

      <div v-if="editing" class="stats-section">
        <template v-if="hiddenWidgets.length > 0">
          <span class="stats-label">Hidden</span>
          <div class="hidden-widgets">
            <AddTile
              v-for="key in hiddenWidgets"
              :key="key"
              :aria-label="`Show ${STATS_WIDGETS[key].title}`"
              @click="showWidget(key)"
            >
              {{ STATS_WIDGETS[key].title }}
            </AddTile>
          </div>
        </template>
        <Button v-if="layout.customized" variant="secondary" @click="resetLayout">
          Reset to default
        </Button>
      </div>
      <div v-else-if="visibleWidgets.length === 0" class="stats-section empty-state">
        <p>All widgets are hidden.</p>
        <Button variant="primary" @click="editing = true">Edit stats</Button>
      </div>
    </template>
  </div>
</template>

<style scoped>
.signal-stats-content {
  padding-bottom: var(--spacing-lg);
  min-height: 100%;
  box-sizing: border-box;
}

.header-buttons {
  display: inline-flex;
  gap: var(--spacing-xs);
}

.stats-controls,
.stats-section {
  padding: 0 var(--padding-app);
}

.stats-controls {
  margin-bottom: 24px;
}

.period-controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin: 8px 0 24px 0;
}

.timeframe-select {
  width: auto;
  flex-shrink: 0;
}

.period-nav {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 6px;
  border-radius: var(--radius-xl);
  background-color: var(--color-surface);
  box-shadow: var(--shadow-interact);
}

.period-range {
  text-align: center;
  font-size: var(--font-size-sm);
  color: var(--input-color-label);
}

.calculation-switch {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
}

.stats-label {
  font-size: var(--font-size-sm);
  font-weight: var(--font-weight-bold);
  letter-spacing: 0.06em;
  color: var(--input-color-label);
}

.stat-tile-value {
  font-size: var(--font-size-h1);
  font-weight: var(--font-weight-bold);
  color: var(--color-text);
}

.hidden-widgets {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 12px;
  margin: 8px 0 var(--spacing-lg);
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  text-align: center;
  color: var(--input-color-label);
}

.empty-state p {
  margin: 0;
}
</style>
