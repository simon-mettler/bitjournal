import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import { useAuthStore } from '@/modules/authentication/store'
import { createPlace, deletePlace, getPlaces, updatePlace } from './api'
import { sameCoordinates } from './format'
import { favoritePlaces, recentPlaces } from './placeLists'
import type { DraftPlace, PlaceChanges, SavedPlace } from './types'

export const useLocationsStore = defineStore('locations', () => {
  const auth = useAuthStore()
  const places = ref<SavedPlace[]>([])
  const loaded = ref(false)
  const loadFailed = ref(false)

  watch(
    () => auth.isAuthenticated,
    (signedIn) => {
      if (signedIn) return
      places.value = []
      loaded.value = false
      loadFailed.value = false
    },
  )

  const favorites = computed(() => favoritePlaces(places.value))
  const recents = computed(() => recentPlaces(places.value))

  function byId(id: string | undefined) {
    return id ? places.value.find((place) => place.id === id) : undefined
  }

  function find(draft: DraftPlace) {
    return draft.id ? byId(draft.id) : places.value.find((place) => sameCoordinates(place, draft))
  }

  function keep(place: SavedPlace) {
    const index = places.value.findIndex((p) => p.id === place.id)
    if (index === -1) places.value.push(place)
    else places.value[index] = place
    return place
  }

  async function load() {
    try {
      const { data } = await getPlaces()
      places.value = data
      loaded.value = true
      loadFailed.value = false
    } catch (err) {
      console.error(err)
      loadFailed.value = true
    }
  }

  async function update(id: string, changes: PlaceChanges) {
    const { data } = await updatePlace(id, changes)
    return keep(data)
  }

  async function remove(id: string) {
    await deletePlace(id)
    places.value = places.value.filter((place) => place.id !== id)
  }

  async function toggleFavorite(draft: DraftPlace) {
    const existing = find(draft)
    if (existing) return update(existing.id, { is_favorite: !existing.is_favorite })
    const { data } = await createPlace({
      name: draft.name.trim().slice(0, 200),
      latitude: draft.latitude,
      longitude: draft.longitude,
      is_favorite: true,
    })
    return keep(data)
  }

  return {
    places,
    loaded,
    loadFailed,
    favorites,
    recents,
    byId,
    find,
    load,
    update,
    remove,
    toggleFavorite,
  }
})
