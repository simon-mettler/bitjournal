<script setup lang="ts">
import Button from '@/shared/ui/components/Button.vue'
import { useLocationsStore } from '../store'

const locations = useLocationsStore()
</script>

<template>
  <div class="load-error" role="alert">
    <p>Couldn't load your places.</p>
    <Button variant="secondary" @click="locations.load()">Try again</Button>
  </div>
</template>

<style scoped>
.load-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--spacing-md);
  padding: var(--spacing-md) var(--spacing-xs);
  color: var(--color-text-light);
  font-size: var(--font-size-sm);
  text-align: center;
}

.load-error p {
  margin: 0;
}
</style>
