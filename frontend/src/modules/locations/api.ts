import { api } from '@/shared/api'
import { markStale } from '@/shared/lib/staleness'
import type { LatLng, NewPlace, PlaceChanges, PlaceResult, SavedPlace } from './types'

function language() {
  return navigator.language?.slice(0, 2) ?? ''
}

export function searchPlaces(query: string, near?: LatLng | null, signal?: AbortSignal) {
  return api.get<{ results: PlaceResult[] }>('geocode/search/', {
    params: { q: query, lang: language(), lat: near?.latitude, lng: near?.longitude },
    signal,
  })
}

export function reversePlace(point: LatLng, signal?: AbortSignal) {
  return api.get<{ result: PlaceResult | null }>('geocode/reverse/', {
    params: { lat: point.latitude, lng: point.longitude, lang: language() },
    signal,
  })
}

export function getPlaces() {
  return api.get<SavedPlace[]>('places/')
}

export function createPlace(payload: NewPlace) {
  return api.post<SavedPlace>('places/', payload)
}

export async function updatePlace(id: string, changes: PlaceChanges) {
  const res = await api.patch<SavedPlace>(`places/${id}/`, changes)
  markStale('journal')
  return res
}

export async function deletePlace(id: string) {
  const res = await api.delete(`places/${id}/`)
  markStale('journal')
  return res
}
