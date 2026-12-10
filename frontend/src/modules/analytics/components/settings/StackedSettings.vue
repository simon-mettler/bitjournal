<script setup lang="ts">
import AverageLineSetting from '@/modules/analytics/components/settings/AverageLineSetting.vue'
import type { StackedWidgetConfig } from '@/modules/analytics/types'

const config = defineModel<StackedWidgetConfig>({ required: true })
</script>

<template>
  <AverageLineSetting v-model="config.show_average" />
</template>
