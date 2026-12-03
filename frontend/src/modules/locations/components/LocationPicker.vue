<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Clock, LocateFixed, Map as MapIcon, MapPin, Trash2 } from '@lucide/vue'
import Button from '@/shared/ui/components/Button.vue'
import InputText from '@/shared/ui/components/InputText.vue'
import Spinner from '@/shared/ui/components/Spinner.vue'
import { useIsTabletUp } from '@/shared/lib/useBreakpoint'
import { useInstanceStore } from '@/modules/instance/store'
import LocationPermissionDialogs from './LocationPermissionDialogs.vue'
import LocationRow from './LocationRow.vue'
import MapPanel from './MapPanel.vue'
import PlaceEditor from './PlaceEditor.vue'
import PlaceNameField from './PlaceNameField.vue'
import PlaceSheet from './PlaceSheet.vue'
import PlacesLoadError from './PlacesLoadError.vue'
import SectionTitle from './SectionTitle.vue'
import {
  distanceMeters,
  formatCoordinates,
  formatEventCount,
  formatPlaceLabel,
  sameCoordinates,
  toDraftPlace,
} from '../format'
import { LAYERS } from '../layers'
import { nearbyPlace } from '../placeLists'
import { useLocationsStore } from '../store'
import { useCurrentLocation } from '../useCurrentLocation'
import { usePendingPlace } from '../usePendingPlace'
import { usePlaceSearch } from '../usePlaceSearch'
import { useToggleFavorite } from '../useToggleFavorite'
import type { DraftPlace, LatLng, PlaceResult, SavedPlace } from '../types'

const props = defineProps<{
  location: DraftPlace | null
}>()

const emit = defineEmits<{
  select: [location: DraftPlace | null]
}>()

const open = defineModel<boolean>('open', { default: false })

const instance = useInstanceStore()
const locations = useLocationsStore()
const isTabletUp = useIsTabletUp()
const current = useCurrentLocation()
const saveFavorite = useToggleFavorite()

const mode = ref<'list' | 'map'>('list')
const searchEl = ref<{ focus: () => void } | null>(null)
const mapRef = ref<{ focus: (point: LatLng) => void } | null>(null)

const canSearch = computed(() => instance.geocodingEnabled)
const canUseMap = computed(() => !!instance.mapStyleUrl)

// A point to start from when there is none yet: the search ranks around it, the map opens there.
const knownPoint = computed<LatLng | null>(
  () =>
    props.location ?? locations.favorites[0] ?? locations.recents[0] ?? locations.places[0] ?? null,
)

const selected = computed(() => (props.location ? locations.find(props.location) : undefined))
const favorites = computed(() => locations.favorites.filter((p) => p.id !== selected.value?.id))
const recents = computed(() => locations.recents.filter((p) => p.id !== selected.value?.id))

const search = usePlaceSearch({ enabled: () => canSearch.value, near: () => knownPoint.value })
const { query, active: isSearching, searching, results, savedMatches, newResults } = search
const searchFailed = search.failed

const point = usePendingPlace(() => canSearch.value)
const { pending, resolving } = point
const mapStart = ref<{ center: LatLng | null; zoom: number }>({ center: null, zoom: 1.6 })

const saved = computed(() => (pending.value ? locations.find(pending.value) : undefined))
const shown = computed(() => saved.value ?? pending.value)

const nearby = computed(() =>
  pending.value && !pending.value.id && !saved.value
    ? nearbyPlace(locations.places, pending.value)
    : null,
)

const nearbyDistance = computed(() =>
  nearby.value && pending.value ? Math.round(distanceMeters(nearby.value, pending.value)) : 0,
)

function enterMap() {
  const center = shown.value ?? knownPoint.value
  mapStart.value = { center, zoom: shown.value ? 16 : center ? 12 : 1.6 }
  mode.value = 'map'
}

function useNearby() {
  const place = nearby.value
  if (!place) return
  point.show(place)
  mapRef.value?.focus(place)
}

async function useMyLocation() {
  const position = await current.locate()
  if (!position) return
  point.pick(position)
  enterMap()
}

function chooseMap() {
  point.clear()
  if (props.location) return showSelected()
  enterMap()
}

function choose(place: DraftPlace) {
  emit('select', toDraftPlace(place))
  open.value = false
}

function chooseResult(result: PlaceResult) {
  point.show(result)
  if (canUseMap.value) enterMap()
  else confirm()
}

function confirm() {
  const place = pending.value
  if (!place) return
  choose(saved.value ?? { ...place, name: place.name.trim() })
}

function showSelected() {
  if (!props.location) return
  point.show(props.location)
  enterMap()
}

function removeLocation() {
  emit('select', null)
  open.value = false
}

async function toggleFavorite(draft: DraftPlace) {
  const place = await saveFavorite(draft)
  if (place && props.location && !props.location.id && sameCoordinates(props.location, place)) {
    emit('select', toDraftPlace(place))
  }
}

// Editing a saved place

const editorOpen = ref(false)
const editorPlaceId = ref<string | null>(null)

function editPlace(place: SavedPlace) {
  if (pending.value && saved.value?.id === place.id) pending.value.id = place.id
  editorPlaceId.value = place.id
  editorOpen.value = true
}

function onPlaceSaved(place: SavedPlace) {
  if (pending.value?.id !== place.id) return
  point.show(place)
  mapRef.value?.focus(place)
}

function onPlaceRemoved(id: string) {
  if (pending.value?.id === id) point.clear()
  if (props.location?.id === id) emit('select', null)
}

watch(
  open,
  (isOpen) => {
    if (!isOpen) {
      search.cancel()
      point.cancelLookup()
      editorOpen.value = false
      return
    }
    search.reset()
    point.clear()
    current.error.value = ''
    mode.value = 'list'
    void locations.load()
  },
  { immediate: true },
)

function onOpenAutoFocus(event: Event) {
  event.preventDefault()
  if (isTabletUp.value && mode.value === 'list') searchEl.value?.focus()
}
</script>

<template>
  <PlaceSheet
    v-model:open="open"
    :title="mode === 'map' ? 'Pick on map' : 'Location'"
    :layer="LAYERS.picker"
    :back="mode === 'map'"
    @back="mode = 'list'"
    @open-auto-focus="onOpenAutoFocus"
  >
    <!-- LIST -->
    <div v-if="mode === 'list'" class="picker-list">
      <InputText
        ref="searchEl"
        v-model="query"
        type="search"
        :placeholder="canSearch ? 'Search for a place or address' : 'Search saved places'"
        enterkeyhint="search"
        autocomplete="off"
        autocapitalize="off"
        spellcheck="false"
        aria-label="Search for a place"
      />

      <PlacesLoadError v-if="locations.loadFailed" />

      <template v-if="!isSearching">
        <div class="quick-actions">
          <Button variant="tertiary" :disabled="current.locating.value" @click="useMyLocation">
            <template #icon>
              <Spinner v-if="current.locating.value" />
              <LocateFixed v-else />
            </template>
            {{ current.locating.value ? 'Locating…' : 'My location' }}
          </Button>
          <Button v-if="canUseMap" variant="tertiary" @click="chooseMap">
            <template #icon><MapIcon /></template>
            Choose on map
          </Button>
        </div>
        <p v-if="current.error.value" class="message" role="alert">{{ current.error.value }}</p>

        <section v-if="location" class="section">
          <SectionTitle>Selected</SectionTitle>
          <LocationRow
            :title="formatPlaceLabel(selected ?? location)"
            :subtitle="formatCoordinates(selected ?? location)"
            :favorite="!!selected?.is_favorite"
            :editable="!!selected"
            selected
            @select="canUseMap ? showSelected() : (open = false)"
            @edit="selected && editPlace(selected)"
            @toggle-favorite="toggleFavorite(selected ?? location)"
          />
        </section>

        <section v-if="favorites.length" class="section">
          <SectionTitle>Favorites</SectionTitle>
          <LocationRow
            v-for="place in favorites"
            :key="place.id"
            :icon="MapPin"
            :title="formatPlaceLabel(place)"
            :subtitle="place.name ? formatCoordinates(place) : ''"
            :favorite="true"
            editable
            @select="choose(place)"
            @edit="editPlace(place)"
            @toggle-favorite="toggleFavorite(place)"
          />
        </section>

        <section v-if="recents.length" class="section">
          <SectionTitle>Recent</SectionTitle>
          <LocationRow
            v-for="place in recents"
            :key="place.id"
            :icon="Clock"
            :title="formatPlaceLabel(place)"
            :subtitle="place.name ? formatCoordinates(place) : ''"
            :favorite="false"
            editable
            @select="choose(place)"
            @edit="editPlace(place)"
            @toggle-favorite="toggleFavorite(place)"
          />
        </section>

        <p
          v-if="!location && !favorites.length && !recents.length && !locations.loadFailed"
          class="hint"
        >
          Places you use and favorite show up here, ready for the next event.
        </p>
      </template>

      <template v-else>
        <section v-if="savedMatches.length" class="section">
          <SectionTitle>Your places</SectionTitle>
          <LocationRow
            v-for="place in savedMatches"
            :key="place.id"
            :icon="place.is_favorite ? MapPin : Clock"
            :title="formatPlaceLabel(place)"
            :subtitle="formatCoordinates(place)"
            :favorite="place.is_favorite"
            editable
            @select="choose(place)"
            @edit="editPlace(place)"
            @toggle-favorite="toggleFavorite(place)"
          />
        </section>

        <section v-if="canSearch" class="section" aria-live="polite">
          <SectionTitle>Search results</SectionTitle>
          <p v-if="searching" class="hint"><Spinner :size="16" /> Searching…</p>
          <p v-else-if="searchFailed" class="message" role="alert">
            Search isn't available right now.
            <template v-if="canUseMap">You can still pick a place on the map.</template>
          </p>
          <p v-else-if="!newResults.length" class="hint">
            {{ results.length ? 'No other places found.' : 'No places found.' }}
          </p>
          <LocationRow
            v-for="result in newResults"
            :key="`${result.latitude},${result.longitude},${result.name}`"
            :icon="MapPin"
            :title="result.name"
            :subtitle="result.detail"
            :favorite="!!locations.find(result)?.is_favorite"
            @select="chooseResult(result)"
            @toggle-favorite="toggleFavorite(result)"
          />
        </section>
        <p v-else-if="!savedMatches.length && !locations.loadFailed" class="hint">
          No saved places match.
        </p>
      </template>
    </div>
    <footer v-if="mode === 'list' && location" class="picker-footer">
      <Button variant="secondary" @click="removeLocation">
        <template #icon><Trash2 /></template>
        Remove location from event
      </Button>
    </footer>

    <!-- MAP -->
    <MapPanel
      v-if="mode === 'map'"
      ref="mapRef"
      :center="mapStart.center"
      :zoom="mapStart.zoom"
      :marker="shown"
      @pick="point.pick"
    >
      <template v-if="pending">
        <div v-if="nearby" class="nearby" role="status">
          <span class="nearby-icon"><MapPin :size="20" /></span>
          <span class="nearby-text">
            <span class="nearby-title">Near “{{ formatPlaceLabel(nearby) }}”</span>
            <span class="nearby-subtitle">Your saved place, {{ nearbyDistance }} m away</span>
          </span>
          <Button variant="primary" @click="useNearby">Use it</Button>
        </div>

        <template v-if="saved">
          <LocationRow
            :title="formatPlaceLabel(saved)"
            :subtitle="`Saved place · ${formatEventCount(saved.event_count)}`"
            :favorite="saved.is_favorite"
            editable
            selected
            @select="confirm"
            @edit="editPlace(saved)"
            @toggle-favorite="toggleFavorite(saved)"
          />
        </template>
        <template v-else>
          <PlaceNameField
            v-model="pending.name"
            :favorite="false"
            :loading="resolving"
            @typed="point.keepName()"
            @toggle-favorite="toggleFavorite(pending)"
          />
        </template>
      </template>

      <div class="card-actions">
        <Button :variant="nearby ? 'secondary' : 'primary'" :disabled="!pending" @click="confirm">
          Use this location
        </Button>
      </div>
    </MapPanel>
  </PlaceSheet>

  <PlaceEditor
    v-model:open="editorOpen"
    :place-id="editorPlaceId"
    @saved="onPlaceSaved"
    @removed="onPlaceRemoved"
  />

  <LocationPermissionDialogs :current="current" />
</template>

<style scoped>
/* LIST */

.picker-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  display: flex;
  flex-direction: column;
  gap: var(--spacing-md);
  padding: 5px var(--spacing-md) calc(var(--spacing-md) + env(safe-area-inset-bottom));
}

.quick-actions {
  display: flex;
  gap: var(--spacing-sm);
}

.quick-actions > * {
  flex: 1;
  min-width: 0;
}

.section {
  display: flex;
  flex-direction: column;
}

.hint,
.message {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm);
  margin: 0;
  padding: 0 var(--spacing-sm);
  font-size: var(--font-size-sm);
  color: var(--color-text-light);
}

.message {
  color: var(--color-danger);
}

.picker-footer {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  padding: var(--spacing-md) var(--spacing-md) calc(var(--spacing-md) + env(safe-area-inset-bottom));
  box-shadow: var(--shadow-footer);
}

.nearby {
  display: flex;
  align-items: center;
  gap: var(--spacing-sm);
  padding: var(--spacing-sm) var(--spacing-sm) var(--spacing-sm) var(--spacing-md);
  border-radius: var(--input-radius);
  background: var(--color-primary-soft);
}

.nearby-icon {
  display: inline-flex;
  color: var(--color-primary);
}

.nearby-text {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.nearby-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: var(--font-weight-bold);
}

.nearby-subtitle {
  color: var(--color-text-light);
  font-size: var(--font-size-sm);
}
</style>
