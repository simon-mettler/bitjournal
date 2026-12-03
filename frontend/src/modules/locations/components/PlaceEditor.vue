<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { isAxiosError } from 'axios'
import { Trash2 } from '@lucide/vue'
import Button from '@/shared/ui/components/Button.vue'
import AlertDialog from '@/shared/ui/components/AlertDialog.vue'
import { useToast } from '@/shared/lib/useToast'
import MapPanel from './MapPanel.vue'
import PlaceNameField from './PlaceNameField.vue'
import PlaceSheet from './PlaceSheet.vue'
import { formatEventCount, roundPoint, sameCoordinates } from '../format'
import { LAYERS } from '../layers'
import { useLocationsStore } from '../store'
import type { LatLng, PlaceChanges, SavedPlace } from '../types'

const props = defineProps<{
  placeId: string | null
}>()

const emit = defineEmits<{
  saved: [place: SavedPlace]
  removed: [id: string]
}>()

const open = defineModel<boolean>('open', { default: false })

const locations = useLocationsStore()
const toaster = useToast()

const place = computed(() => locations.byId(props.placeId ?? undefined))
const name = ref('')
const favorite = ref(false)
const point = ref<LatLng | null>(null)
const start = ref<LatLng | null>(null)
const saving = ref(false)
const confirmOpen = ref(false)

const moved = computed(
  () => !!place.value && !!point.value && !sameCoordinates(place.value, point.value),
)

const usage = computed(() => {
  const count = place.value?.event_count ?? 0
  if (count === 0) return 'Not used by any event yet.'
  if (moved.value) return `${formatEventCount(count)} will show the new position.`
  return `Used by ${formatEventCount(count)}. Changes apply to all of them.`
})

const deleteDescription = computed(() => {
  const count = place.value?.event_count ?? 0
  const effect =
    count > 0 ? `It is removed from ${formatEventCount(count)}. The events themselves stay. ` : ''
  return `${effect}This can't be undone.`
})

watch(
  open,
  (isOpen) => {
    if (!isOpen || !place.value) return
    name.value = place.value.name
    favorite.value = place.value.is_favorite
    point.value = { latitude: place.value.latitude, longitude: place.value.longitude }
    start.value = point.value
  },
  { immediate: true },
)

function failureMessage(err: unknown, fallback: string) {
  const detail = isAxiosError(err) ? (err.response?.data as { detail?: unknown })?.detail : null
  return typeof detail === 'string' ? detail : fallback
}

async function save() {
  const before = place.value
  if (!before || !point.value || saving.value) return
  const changes: PlaceChanges = {}
  if (name.value.trim() !== before.name) changes.name = name.value.trim()
  if (favorite.value !== before.is_favorite) changes.is_favorite = favorite.value
  if (moved.value) Object.assign(changes, point.value)
  if (Object.keys(changes).length === 0) {
    open.value = false
    return
  }
  saving.value = true
  try {
    emit('saved', await locations.update(before.id, changes))
    open.value = false
  } catch (err) {
    console.error(err)
    toaster.toast({
      description: failureMessage(err, 'Could not save the place.'),
      variant: 'danger',
    })
  } finally {
    saving.value = false
  }
}

async function remove() {
  const id = props.placeId
  if (!id) return
  try {
    await locations.remove(id)
    open.value = false
    emit('removed', id)
  } catch (err) {
    console.error(err)
    toaster.toast({ description: 'Could not delete the place.', variant: 'danger' })
  }
}
</script>

<template>
  <PlaceSheet
    v-model:open="open"
    title="Edit place"
    :layer="LAYERS.editor"
    @open-auto-focus="$event.preventDefault()"
  >
    <MapPanel
      v-if="place && point"
      :center="start"
      :zoom="16"
      :marker="point"
      @pick="point = roundPoint($event)"
    >
      <p class="card-text" aria-live="polite">{{ usage }}</p>
      <PlaceNameField v-model="name" :favorite="favorite" @toggle-favorite="favorite = !favorite" />
      <div class="card-actions">
        <Button variant="secondary" :disabled="saving" @click="confirmOpen = true">
          <template #icon><Trash2 /></template>
          Delete
        </Button>
        <Button variant="primary" :disabled="saving" :aria-busy="saving" @click="save">
          {{ saving ? 'Saving…' : 'Save' }}
        </Button>
      </div>
    </MapPanel>
  </PlaceSheet>

  <AlertDialog
    v-model:open="confirmOpen"
    :layer="LAYERS.confirm"
    title="Delete this place?"
    :description="deleteDescription"
    confirm-text="Delete"
    @confirm="remove"
  />
</template>

<style scoped>
.card-text {
  margin: 0 12px;
  color: var(--color-text-light);
  font-size: var(--font-size-sm);
}

.card-actions {
  margin-top: var(--spacing-sm);
}
</style>
