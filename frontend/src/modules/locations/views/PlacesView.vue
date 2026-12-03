<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { MapPin } from '@lucide/vue'
import AppShellHeader from '@/shared/ui/layout/AppShellHeader.vue'
import Header from '@/shared/ui/components/Header.vue'
import InputText from '@/shared/ui/components/InputText.vue'
import LocationRow from '../components/LocationRow.vue'
import PlaceEditor from '../components/PlaceEditor.vue'
import PlacesLoadError from '../components/PlacesLoadError.vue'
import SectionTitle from '../components/SectionTitle.vue'
import { formatCoordinates, formatEventCount, formatPlaceLabel } from '../format'
import { matchingPlaces } from '../placeLists'
import { useLocationsStore } from '../store'
import { useToggleFavorite } from '../useToggleFavorite'
import type { SavedPlace } from '../types'

const locations = useLocationsStore()
const toggleFavorite = useToggleFavorite()

const search = ref('')
const editorOpen = ref(false)
const editorPlaceId = ref<string | null>(null)

const sections = computed(() => {
  const matches = matchingPlaces(locations.places, search.value)
  return [
    { title: 'Favorites', places: matches.filter((place) => place.is_favorite) },
    { title: 'Other places', places: matches.filter((place) => !place.is_favorite) },
  ].filter((section) => section.places.length > 0)
})

function subtitle(place: SavedPlace) {
  const count = formatEventCount(place.event_count)
  return place.name ? `${count} · ${formatCoordinates(place)}` : count
}

function edit(place: SavedPlace) {
  editorPlaceId.value = place.id
  editorOpen.value = true
}

onMounted(() => void locations.load())
</script>

<template>
  <AppShellHeader>
    <Header heading="Places" />
  </AppShellHeader>

  <div class="places">
    <InputText v-model="search" placeholder="Search places..." />

    <PlacesLoadError v-if="locations.loadFailed" />

    <section v-for="section in sections" :key="section.title">
      <SectionTitle>{{ section.title }}</SectionTitle>
      <ul class="list">
        <li v-for="place in section.places" :key="place.id">
          <LocationRow
            :icon="MapPin"
            :title="formatPlaceLabel(place)"
            :subtitle="subtitle(place)"
            :favorite="place.is_favorite"
            @select="edit(place)"
            @toggle-favorite="toggleFavorite(place)"
          />
        </li>
      </ul>
    </section>

    <p v-if="locations.loaded && !locations.places.length" class="empty">
      No places yet. Set a location on an event and it shows up here.
    </p>
    <p v-else-if="locations.places.length && !sections.length" class="empty">No places found.</p>
  </div>

  <PlaceEditor v-model:open="editorOpen" :place-id="editorPlaceId" />
</template>

<style scoped>
.places {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-lg);
  padding: var(--padding-app);
}

.list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--spacing-sm);
}

.list li {
  --input-color-background: var(--color-surface-muted);
  padding: var(--spacing-xs);
  border-radius: var(--input-radius);
  background-color: var(--color-surface);
  box-shadow: var(--shadow-card);
}

.empty {
  margin: 0;
  padding: var(--spacing-md) var(--spacing-xs);
  color: var(--input-color-label);
  font-size: var(--font-size-sm);
  text-align: center;
}
</style>
