<script setup lang="ts">
import type { Component } from 'vue'
import { Check, Pencil } from '@lucide/vue'
import IconButton from '@/shared/ui/components/IconButton.vue'
import FavoriteButton from './FavoriteButton.vue'

defineProps<{
  icon?: Component
  title: string
  subtitle?: string
  favorite?: boolean
  editable?: boolean
  selected?: boolean
}>()

const emit = defineEmits<{
  select: []
  toggleFavorite: []
  edit: []
}>()
</script>

<template>
  <div class="row">
    <button
      type="button"
      class="row-main"
      :aria-current="selected || undefined"
      @click="emit('select')"
    >
      <span class="row-icon"><component :is="selected ? Check : icon" :size="20" /></span>
      <span class="row-text">
        <span class="row-title">{{ title }}</span>
        <span v-if="subtitle" class="row-subtitle">{{ subtitle }}</span>
      </span>
    </button>
    <IconButton
      v-if="editable"
      variant="secondary"
      size="sm"
      :aria-label="`Edit ${title}`"
      @click="emit('edit')"
    >
      <Pencil :size="18" />
    </IconButton>
    <FavoriteButton
      v-if="favorite !== undefined"
      :favorite="favorite"
      :name="title"
      size="sm"
      @toggle="emit('toggleFavorite')"
    />
  </div>
</template>

<style scoped>
.row {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
  padding-right: var(--spacing-sm);
}

.row-main {
  all: unset;
  box-sizing: border-box;
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: var(--spacing-md);
  padding: 10px var(--spacing-sm);
  border-radius: var(--input-radius);
  cursor: pointer;

  &:hover {
    background: var(--color-primary-soft);
  }

  &:focus-visible {
    box-shadow: var(--input-shadow-focus);
  }
}

.row-icon {
  flex-shrink: 0;
  display: inline-flex;
  color: var(--color-primary);
}

.row-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.row-title,
.row-subtitle {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-title {
  color: var(--color-text);
  font-weight: var(--font-weight-medium);
}

.row-subtitle {
  color: var(--color-text-light);
  font-size: var(--font-size-sm);
}
</style>
