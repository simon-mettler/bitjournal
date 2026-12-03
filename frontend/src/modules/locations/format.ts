import type { DraftPlace, LatLng } from './types'

const EARTH_RADIUS_M = 6_371_000

export function roundCoordinate(value: number) {
  return Math.round(value * 1e6) / 1e6
}

export function roundPoint(point: LatLng): LatLng {
  return { latitude: roundCoordinate(point.latitude), longitude: roundCoordinate(point.longitude) }
}

export function sameCoordinates(a: LatLng, b: LatLng) {
  return (
    roundCoordinate(a.latitude) === roundCoordinate(b.latitude) &&
    roundCoordinate(a.longitude) === roundCoordinate(b.longitude)
  )
}

/** "47.3769, 8.5417" */
export function formatCoordinates(point: LatLng) {
  return `${point.latitude.toFixed(4)}, ${point.longitude.toFixed(4)}`
}

export function formatPlaceLabel(place: LatLng & { name: string }) {
  return place.name.trim() || formatCoordinates(place)
}

export function formatEventCount(count: number) {
  if (count === 0) return 'No events'
  return count === 1 ? '1 event' : `${count} events`
}

/** Strips a place down to what an event draft keeps. */
export function toDraftPlace({ id, name, latitude, longitude }: DraftPlace): DraftPlace {
  return { id, name, latitude, longitude }
}

/** How an event payload names its place: by id if saved, else as a point. */
export function toEventPlace({ id, name, latitude, longitude }: DraftPlace) {
  return id ? { id } : { name, latitude, longitude }
}

export function distanceMeters(a: LatLng, b: LatLng) {
  const rad = Math.PI / 180
  const dLat = (b.latitude - a.latitude) * rad
  const dLng = (b.longitude - a.longitude) * rad
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(a.latitude * rad) * Math.cos(b.latitude * rad) * Math.sin(dLng / 2) ** 2
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(h)))
}
