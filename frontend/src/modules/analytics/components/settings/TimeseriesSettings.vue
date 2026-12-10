<script setup lang="ts">
import ToggleGroup from '@/shared/ui/components/ToggleGroup.vue'
import SettingField from '@/modules/analytics/components/settings/SettingField.vue'
import AverageLineSetting from '@/modules/analytics/components/settings/AverageLineSetting.vue'
import CalculationSetting from '@/modules/analytics/components/settings/CalculationSetting.vue'
import type { TimeseriesWidgetConfig, WidgetChartType } from '@/modules/analytics/types'
import type { Signal } from '@/modules/signals/types'

defineProps<{ signal?: Signal }>()
const config = defineModel<TimeseriesWidgetConfig>({ required: true })

const chartTypeOptions: { value: WidgetChartType; label: string }[] = [
  { value: 'bar', label: 'Bar' },
  { value: 'line', label: 'Line' },
]
</script>

<template>
  <CalculationSetting v-model="config.calculation" :signal="signal" />
  <SettingField label="Chart type">
    <ToggleGroup v-model="config.chart_type" :options="chartTypeOptions" />
  </SettingField>
  <AverageLineSetting v-model="config.show_average" />
</template>
