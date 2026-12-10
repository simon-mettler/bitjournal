<script setup lang="ts">
import { computed } from 'vue'
import ToggleGroup from '@/shared/ui/components/ToggleGroup.vue'
import SettingField from '@/modules/analytics/components/settings/SettingField.vue'

const show = defineModel<boolean>({ required: true })

const options = [
  { value: 'on' as const, label: 'Show' },
  { value: 'off' as const, label: 'Hide' },
]

const model = computed({
  get: () => (show.value ? 'on' : 'off'),
  set: (value: 'on' | 'off') => (show.value = value === 'on'),
})
</script>

<template>
  <SettingField label="Average line">
    <ToggleGroup v-model="model" :options="options" />
  </SettingField>
</template>
