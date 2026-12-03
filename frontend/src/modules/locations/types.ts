export interface LatLng {
  latitude: number
  longitude: number
}

export interface PlaceResult extends LatLng {
  name: string
  detail: string
}

export interface Place extends LatLng {
  id: string
  name: string
  is_favorite: boolean
}

export interface SavedPlace extends Place {
  event_count: number
  last_used_at: string | null
  created_at: string
}

export interface DraftPlace extends LatLng {
  id?: string
  name: string
}

export type NewPlace = LatLng & { name: string; is_favorite?: boolean }

export type PlaceChanges = Partial<Pick<Place, 'name' | 'latitude' | 'longitude' | 'is_favorite'>>
