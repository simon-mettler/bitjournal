<script setup lang="ts">
import { computed, ref } from 'vue'
import { LocateFixed } from '@lucide/vue'
import IconButton from '@/shared/ui/components/IconButton.vue'
import Spinner from '@/shared/ui/components/Spinner.vue'
import { useInstanceStore } from '@/modules/instance/store'
import { useTheme } from '@/shared/lib/useTheme'
import LocationMap from './LocationMap.vue'
import LocationPermissionDialogs from './LocationPermissionDialogs.vue'
import { useCurrentLocation } from '../useCurrentLocation'
import type { LatLng } from '../types'

defineProps<{
  center: LatLng | null
  zoom: number
  marker: LatLng | null
}>()

const emit = defineEmits<{
  pick: [point: LatLng]
}>()

const instance = useInstanceStore()
const current = useCurrentLocation()
const mapRef = ref<{ focus: (point: LatLng, zoom?: number) => void } | null>(null)
const mapFailed = ref(false)

const { resolvedTheme } = useTheme()
const darkStyleUrl = computed(() =>
  resolvedTheme.value === 'dark' ? instance.mapStyleUrlDark : '',
)

function focus(point: LatLng) {
  mapRef.value?.focus(point)
}

async function locate() {
  const position = await current.locate()
  if (!position) return
  emit('pick', position)
  focus(position)
}

defineExpose({ focus })
</script>

<template>
  <div class="map-panel">
    <div v-if="instance.mapStyleUrl" class="map-area">
      <LocationMap
        v-if="!mapFailed"
        ref="mapRef"
        :style-url="darkStyleUrl || instance.mapStyleUrl"
        :places-style-url="darkStyleUrl ? instance.mapStyleUrl : ''"
        :center="center"
        :zoom="zoom"
        :marker="marker"
        @pick="emit('pick', $event)"
        @failed="mapFailed = true"
      />
      <p v-else class="map-failed" role="alert">
        The map couldn't be loaded. Check your connection, or go back and search for a place.
      </p>

      <IconButton
        variant="float"
        class="map-locate"
        aria-label="Use my current location"
        :disabled="current.locating.value"
        @click="locate"
      >
        <Spinner v-if="current.locating.value" :size="22" />
        <LocateFixed v-else :size="22" />
      </IconButton>
    </div>

    <div class="card" :class="{ alone: !instance.mapStyleUrl }">
      <p v-if="current.error.value" class="error" role="alert">{{ current.error.value }}</p>
      <slot />
    </div>
  </div>

  <LocationPermissionDialogs :current="current" />
</template>

<style scoped>
.map-panel {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.map-area {
  position: relative;
  flex: 1;
  min-height: 140px;
}

.map-failed {
  margin: var(--spacing-xl) var(--spacing-md);
  text-align: center;
  color: var(--color-text-light);
}

.map-locate {
  position: absolute;
  top: var(--spacing-sm);
  left: var(--spacing-sm);
  z-index: 2;
}

.card {
  flex-shrink: 0;
  min-height: 112px;
  display: flex;
  justify-content: flex-end;
  flex-direction: column;
  gap: var(--spacing-sm);
  padding: var(--spacing-md) var(--spacing-md) calc(var(--spacing-md) + env(safe-area-inset-bottom));
  background: var(--color-surface);
  box-shadow: var(--shadow-footer);
}

.card.alone {
  justify-content: flex-start;
  box-shadow: none;
}

.error {
  margin: 0;
  color: var(--color-danger);
  font-size: var(--font-size-sm);
}

.card :deep(.card-actions) {
  display: flex;
  gap: var(--spacing-sm);
}

.card :deep(.card-actions > *) {
  flex: 1;
}
</style>
