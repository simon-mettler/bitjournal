<script setup lang="ts" generic="T">
import { toRef, useTemplateRef } from 'vue'
import { useSortableList } from '@/shared/lib/useSortableList'

// Grid of WidgetFrames, reorderable by their drag handles while editing.
const items = defineModel<T[]>('items', { required: true })
const props = defineProps<{ editing: boolean }>()
const emit = defineEmits<{ sorted: [] }>()

const gridEl = useTemplateRef<HTMLElement>('grid')

useSortableList(gridEl, items, {
  handle: '.widget-handle',
  draggable: '.widget-card',
  ghostClass: 'widget-ghost',
  enabled: toRef(props, 'editing'),
  onSorted: () => emit('sorted'),
})
</script>

<template>
  <div ref="grid" class="widget-grid">
    <slot />
  </div>
</template>

<style scoped>
.widget-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  padding: var(--padding-app);
  padding-top: 0;
}

@media (min-width: 768px) {
  .widget-grid {
    grid-template-columns: repeat(3, 1fr);
    gap: var(--spacing-md);
  }
}

@media (min-width: 1024px) {
  .widget-grid {
    grid-template-columns: repeat(4, 1fr);
    grid-auto-flow: dense;
  }
}
</style>
