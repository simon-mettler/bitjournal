<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ChevronDown, ChevronUp, Plus } from '@lucide/vue'
import IconButton from '@/shared/ui/components/IconButton.vue'
import InputText from '@/shared/ui/components/InputText.vue'
import InputNumber from '@/shared/ui/components/InputNumber.vue'
import SignalChip from '@/shared/ui/components/SignalChip.vue'
import Select from '@/shared/ui/components/Select.vue'
import SignalPickerDialog from '@/modules/signals/components/SignalPickerDialog.vue'
import { getSignals } from '@/modules/signals/api'
import type { Signal } from '@/modules/signals/types'
import type { WidgetTimeframe } from '@/modules/analytics/types'
import type { WidgetFormState } from '@/modules/analytics/widgetFormState'
import {
  WIDGET_TIMEFRAME_LABELS,
  earlierQuarterOptions,
  earlierYearOptions,
} from '@/modules/analytics/format'
import { defaultCalculation } from '@/modules/analytics/calculations'
import { canStack } from '@/modules/analytics/compatibility'
import { widgetDefinition } from '@/modules/analytics/widgetRegistry'
import { useFormValidation } from '@/shared/lib/useFormValidation'
import { required, maxLength, when } from '@/shared/lib/validators'

const form = defineModel<WidgetFormState>({ required: true })

const signals = ref<Signal[]>([])

const definition = computed(() => widgetDefinition(form.value.type))
const isStack = computed(() => definition.value.maxSignals > 1)

const selectedSignals = computed(() =>
  form.value.signalIds.flatMap((id) => signals.value.find((s) => s.id === id) ?? []),
)
const canAddSignal = computed(() => form.value.signalIds.length < definition.value.maxSignals)

function addSignals(added: Signal[]) {
  form.value.signalIds.push(...added.map((s) => s.id))
}

function removeSignal(id: string) {
  form.value.signalIds = form.value.signalIds.filter((signalId) => signalId !== id)
}

function moveSignal(index: number, by: -1 | 1) {
  const ids = [...form.value.signalIds]
  ;[ids[index], ids[index + by]] = [ids[index + by], ids[index]]
  form.value.signalIds = ids
}

function disabledReason(signal: Signal, picked: Signal[]): string | null {
  if (!isStack.value || canStack([...selectedSignals.value, ...picked, signal])) return null
  return 'Durations only stack with durations'
}

const quarterOptions = earlierQuarterOptions()
const yearOptions = earlierYearOptions()

const timeframeOptions = computed(() =>
  Object.entries(WIDGET_TIMEFRAME_LABELS)
    .filter(([value]) => !definition.value.excludedTimeframes.includes(value as WidgetTimeframe))
    .map(([value, label]) => ({ value, label })),
)

const timeframeModel = computed({
  get: () => form.value.timeframe,
  set: (value: string) => {
    form.value.timeframe = value as WidgetTimeframe
    form.value.periodStart = undefined
  },
})

const needsPeriodStart = () => form.value.timeframe === 'quarter' || form.value.timeframe === 'year'
const needsDays = () => form.value.timeframe === 'last_days'

const { errors, validateField, validateAll } = useFormValidation(
  {
    title: () => form.value.title,
    signals: () => form.value.signalIds,
    periodStart: () => form.value.periodStart,
    days: () => form.value.days,
  },
  {
    title: [required('Title is required'), maxLength(100, '100 characters or fewer')],
    signals: [
      (ids: string[]) =>
        ids.length >= definition.value.minSignals ||
        (definition.value.minSignals > 1
          ? `Select at least ${definition.value.minSignals} signals`
          : 'Select a signal'),
    ],
    periodStart: [when(needsPeriodStart, required('Select a period'))],
    days: [
      when(needsDays, required('Enter a number of days')),
      when(needsDays, (v) => v >= 1 || 'At least 1 day'),
    ],
  },
)

// Picking a signal preselects its calculation. A saved widget keeps its own: the form is mounted
// with its signals already set, so this only runs for a change.
watch(
  () => form.value.signalIds[0],
  (id) => {
    const signal = signals.value.find((s) => s.id === id)
    if (signal && 'calculation' in form.value.config) {
      form.value.config.calculation = defaultCalculation(signal)
    }
  },
)

// The signal names are the title until the user types one.
let autoTitle = ''
function namesOf(list: Signal[]) {
  return list.map((s) => s.name).join(' + ')
}

watch(
  selectedSignals,
  (list) => {
    const title = form.value.title.trim()
    if (!title || title === autoTitle) form.value.title = namesOf(list)
    autoTitle = namesOf(list)
  },
  { flush: 'sync' },
)

onMounted(async () => {
  const { data } = await getSignals()
  signals.value = data
})

defineExpose({ validateAll, errors })
</script>

<template>
  <div class="form">
    <div class="field">
      <span class="label">{{ isStack ? 'Signals' : 'Signal' }}</span>
      <p v-if="isStack" class="hint">
        {{ definition.minSignals }} to {{ definition.maxSignals }} signals, each shown as its total.
      </p>
      <ul class="signal-list">
        <li v-for="(signal, index) in selectedSignals" :key="signal.id" class="signal-row">
          <SignalChip
            :signal="signal"
            :value="signal.name"
            removable
            @remove="removeSignal(signal.id)"
          />
          <template v-if="isStack">
            <IconButton
              variant="tertiary"
              size="sm"
              :disabled="index === 0"
              :aria-label="`Move ${signal.name} up`"
              @click="moveSignal(index, -1)"
            >
              <ChevronUp />
            </IconButton>
            <IconButton
              variant="tertiary"
              size="sm"
              :disabled="index === selectedSignals.length - 1"
              :aria-label="`Move ${signal.name} down`"
              @click="moveSignal(index, 1)"
            >
              <ChevronDown />
            </IconButton>
          </template>
        </li>
      </ul>
      <SignalPickerDialog
        v-if="canAddSignal"
        :multiple="isStack"
        :exclude-ids="form.signalIds"
        :max-select="definition.maxSignals - form.signalIds.length"
        :disabled-reason="disabledReason"
        @add="addSignals"
      >
        <template #trigger>
          <button type="button" class="add-signal-button">
            <Plus :size="14" />
            Add signal
          </button>
        </template>
      </SignalPickerDialog>
      <p v-if="errors['signals']" class="error-text">{{ errors['signals'] }}</p>
    </div>

    <InputText
      v-model="form.title"
      label="Title"
      placeholder=""
      :error="errors['title']"
      @blur="validateField('title')"
    />

    <component :is="definition.settings" v-model="form.config" :signal="selectedSignals[0]" />

    <Select v-model="timeframeModel" label="Timeframe" :options="timeframeOptions" />

    <Select
      v-if="form.timeframe === 'quarter'"
      v-model="form.periodStart"
      label="Quarter"
      :options="quarterOptions"
      placeholder="Select quarter..."
      :error="errors['periodStart']"
    />
    <Select
      v-if="form.timeframe === 'year'"
      v-model="form.periodStart"
      label="Year"
      :options="yearOptions"
      placeholder="Select year..."
      :error="errors['periodStart']"
    />
    <InputNumber
      v-if="form.timeframe === 'last_days'"
      v-model="form.days"
      label="Days back (including today)"
      :min="1"
      :step="1"
      :error="errors['days']"
      @blur="validateField('days')"
    />
  </div>
</template>

<style scoped>
.form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.field {
  display: flex;
  flex-direction: column;
}

.label {
  font-size: var(--font-size-sm);
  padding-left: 8px;
  margin-bottom: 6px;
  color: var(--input-color-label);
}

.signal-list {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--spacing-sm);
  margin: 0 0 var(--spacing-sm);
  padding: 0;
  list-style: none;
}

.signal-list:empty {
  display: none;
}

.signal-row {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
}

.hint {
  margin: 0 0 var(--spacing-sm);
  padding-left: 8px;
  font-size: var(--font-size-sm);
  color: var(--input-color-label);
}

.add-signal-button {
  all: unset;
  align-self: flex-start;
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px var(--spacing-md);
  border-radius: var(--radius-xl);
  border: 1px dashed var(--color-primary-border);
  color: var(--color-primary);
  font-size: var(--font-size-sm);
  cursor: pointer;
}

.error-text {
  margin: 0;
  padding-left: 8px;
  font-size: var(--font-size-sm);
  color: var(--color-danger);
}
</style>
