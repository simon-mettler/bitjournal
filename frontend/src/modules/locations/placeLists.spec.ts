import { describe, expect, it } from 'vitest'
import { favoritePlaces, matchingPlaces, nearbyPlace, recentPlaces } from './placeLists'
import type { SavedPlace } from './types'

function place(name: string, extra: Partial<SavedPlace> = {}): SavedPlace {
  return {
    id: name,
    name,
    latitude: 0,
    longitude: 0,
    is_favorite: false,
    event_count: 1,
    last_used_at: '2026-01-01T00:00:00Z',
    created_at: '2026-01-01T00:00:00Z',
    ...extra,
  }
}

const places = [
  place('Old'),
  place('New', { last_used_at: '2026-02-01T00:00:00Z' }),
  place('Unused', { event_count: 0, last_used_at: null }),
  place('Zoo', { is_favorite: true }),
  place('Home', { is_favorite: true, event_count: 0, last_used_at: null }),
]

const names = (list: SavedPlace[]) => list.map((p) => p.name)

describe('place lists', () => {
  it('sorts favorites by name', () => {
    expect(names(favoritePlaces(places))).toEqual(['Home', 'Zoo'])
  })

  it('lists used places that are no favorite as recents, newest first', () => {
    expect(names(recentPlaces(places))).toEqual(['New', 'Old'])
  })

  it('finds every saved place by name, favorites first', () => {
    expect(names(matchingPlaces(places, ' o '))).toEqual(['Home', 'Zoo', 'Old'])
    expect(names(matchingPlaces(places, 'unus'))).toEqual(['Unused'])
  })

  it('suggests only the closest place within reach', () => {
    const point = { latitude: 47, longitude: 8 }
    const close = place('Close', { latitude: 47.0002, longitude: 8 })
    const closer = place('Closer', { latitude: 47.0001, longitude: 8 })
    const far = place('Far', { latitude: 47.01, longitude: 8 })
    expect(nearbyPlace([close, closer, far], point)?.name).toBe('Closer')
    expect(nearbyPlace([far], point)).toBeNull()
  })
})
