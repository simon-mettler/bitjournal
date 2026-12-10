<script setup lang="ts">
import { GripVertical } from '@lucide/vue'

// The card of one widget inside a WidgetGrid.
defineProps<{
  title: string
  editing?: boolean // shows the drag handle
  wide?: boolean // takes the whole row, half of it on desktop
}>()
</script>

<template>
  <div class="widget-card" :class="{ editing, wide }">
    <div class="widget-top">
      <span v-if="editing" class="widget-handle" aria-hidden="true" @click.stop>
        <GripVertical :size="18" />
      </span>
      <slot name="icon" />
      <span class="widget-title">{{ title }}</span>
      <slot name="actions" />
    </div>
    <slot />
  </div>
</template>

<style scoped>
.widget-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
  padding: 10px 7px 14px 14px;
  border-radius: var(--input-radius);
  background-color: var(--color-surface);
  box-shadow: var(--shadow-card);
}

.widget-card.wide {
  grid-column: 1 / -1;
  padding-right: 14px;
}

@media (min-width: 1024px) {
  /* keep their own height next to a taller chart */
  .widget-card:not(.wide) {
    align-self: start;
  }

  .widget-card.wide {
    grid-column: span 2;
  }
}

.widget-ghost {
  opacity: 0.4;
}

.widget-top {
  display: flex;
  align-items: center;
  gap: 4px;
}

.widget-handle {
  display: inline-flex;
  padding: 8px 4px 8px 0;
  margin: -8px 0;
  color: var(--input-color-label);
  cursor: grab;
  touch-action: none;
}

.widget-handle:active {
  cursor: grabbing;
}

.widget-title {
  flex: 1;
  min-width: 0;
  font-size: var(--font-size-sm);
  font-weight: var(--font-weight-bold);
  color: var(--color-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
