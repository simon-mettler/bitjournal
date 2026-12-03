import { distanceMeters, formatPlaceLabel } from './format'
import type { LatLng, SavedPlace } from './types'

const RECENT_LIMIT = 10
const NEARBY_METERS = 75

function byLabel(a: SavedPlace, b: SavedPlace) {
  return formatPlaceLabel(a).localeCompare(formatPlaceLabel(b))
}

function byLastUse(a: SavedPlace, b: SavedPlace) {
  const at = (place: SavedPlace) => (place.last_used_at ? Date.parse(place.last_used_at) : 0)
  return at(b) - at(a) || byLabel(a, b)
}

export function favoritePlaces(places: SavedPlace[]) {
  return places.filter((place) => place.is_favorite).sort(byLabel)
}

/** Everything that is not a favorite, most recently used first. */
export function otherPlaces(places: SavedPlace[]) {
  return places.filter((place) => !place.is_favorite).sort(byLastUse)
}

export function recentPlaces(places: SavedPlace[]) {
  return otherPlaces(places)
    .filter((place) => place.event_count > 0)
    .slice(0, RECENT_LIMIT)
}

export function matchingPlaces(places: SavedPlace[], query: string) {
  const needle = query.trim().toLowerCase()
  return [...favoritePlaces(places), ...otherPlaces(places)].filter((place) =>
    formatPlaceLabel(place).toLowerCase().includes(needle),
  )
}

/** The closest saved place within a few steps of a point. */
export function nearbyPlace(places: SavedPlace[], point: LatLng) {
  let best: SavedPlace | null = null
  let bestDistance = NEARBY_METERS
  for (const place of places) {
    const distance = distanceMeters(place, point)
    if (distance <= bestDistance) {
      best = place
      bestDistance = distance
    }
  }
  return best
}
