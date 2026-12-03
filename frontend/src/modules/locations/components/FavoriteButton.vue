<script setup lang="ts">
import { Star } from '@lucide/vue'
import IconButton from '@/shared/ui/components/IconButton.vue'

const props = defineProps<{
  favorite: boolean
  name?: string
  size?: 'lg' | 'sm'
  disabled?: boolean
}>()

const emit = defineEmits<{
  toggle: []
}>()

function label() {
  const subject = props.name ? `${props.name} ` : ''
  return props.favorite ? `Remove ${subject}from favorites` : `Add ${subject}to favorites`
}
</script>

<template>
  <IconButton
    variant="secondary"
    :size="size"
    :disabled="disabled"
    :aria-label="label()"
    :aria-pressed="favorite"
    @click="emit('toggle')"
  >
    <Star
      :size="20"
      :fill="favorite ? 'currentColor' : 'none'"
      :style="favorite ? { color: 'var(--color-warn)' } : undefined"
    />
  </IconButton>
</template>
