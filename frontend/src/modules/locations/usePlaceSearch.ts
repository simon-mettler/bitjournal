import { computed, onScopeDispose, ref, watch } from 'vue'
import { isCancel } from 'axios'
import { searchPlaces } from './api'
import { sameCoordinates } from './format'
import { matchingPlaces } from './placeLists'
import { useLocationsStore } from './store'
import type { LatLng, PlaceResult } from './types'

const MIN_QUERY = 2
const MAX_SAVED_MATCHES = 8
const DEBOUNCE_MS = 300

/** Searching for a place: among the saved ones at once, with the geocoder after a pause. */
export function usePlaceSearch(options: { enabled: () => boolean; near: () => LatLng | null }) {
  const locations = useLocationsStore()

  const query = ref('')
  const results = ref<PlaceResult[]>([])
  const searching = ref(false)
  const failed = ref(false)
  let timer: ReturnType<typeof setTimeout> | undefined
  let abort: AbortController | null = null

  const trimmed = computed(() => query.value.trim())
  const active = computed(() => trimmed.value.length >= MIN_QUERY)
  const savedMatches = computed(() =>
    matchingPlaces(locations.places, trimmed.value).slice(0, MAX_SAVED_MATCHES),
  )
  const newResults = computed(() =>
    results.value.filter(
      (result) => !savedMatches.value.some((place) => sameCoordinates(place, result)),
    ),
  )

  function cancel() {
    clearTimeout(timer)
    abort?.abort()
    searching.value = false
  }

  async function run() {
    const controller = new AbortController()
    abort = controller
    try {
      const { data } = await searchPlaces(trimmed.value, options.near(), controller.signal)
      if (!controller.signal.aborted) results.value = data.results
    } catch (err) {
      if (!isCancel(err)) failed.value = true
    } finally {
      if (!controller.signal.aborted) searching.value = false
    }
  }

  watch(query, () => {
    cancel()
    results.value = []
    failed.value = false
    if (!active.value || !options.enabled()) return
    searching.value = true
    timer = setTimeout(() => void run(), DEBOUNCE_MS)
  })

  function reset() {
    cancel()
    query.value = ''
    results.value = []
    failed.value = false
  }

  onScopeDispose(cancel)

  return { query, active, searching, failed, results, savedMatches, newResults, reset, cancel }
}
