import { describe, expect, it } from 'vitest'
import {
  distanceMeters,
  formatCoordinates,
  formatEventCount,
  formatPlaceLabel,
  roundCoordinate,
  sameCoordinates,
  toEventPlace,
} from './format'

describe('location format', () => {
  it('rounds to 6 decimals', () => {
    expect(roundCoordinate(47.123456789)).toBe(47.123457)
  })

  it('compares coordinates after rounding', () => {
    const a = { latitude: 1.0000001, longitude: 2 }
    expect(sameCoordinates(a, { latitude: 1, longitude: 2 })).toBe(true)
    expect(sameCoordinates(a, { latitude: 1.00001, longitude: 2 })).toBe(false)
  })

  it('labels with the name, else the coordinates', () => {
    const point = { latitude: 47.37691, longitude: 8.54172 }
    expect(formatPlaceLabel({ ...point, name: ' Home ' })).toBe('Home')
    expect(formatPlaceLabel({ ...point, name: ' ' })).toBe('47.3769, 8.5417')
    expect(formatCoordinates(point)).toBe('47.3769, 8.5417')
  })

  it('counts events', () => {
    expect([0, 1, 2].map(formatEventCount)).toEqual(['No events', '1 event', '2 events'])
  })

  it('names a saved place by id only, so an event never changes it', () => {
    const point = { name: 'Home', latitude: 1, longitude: 2 }
    expect(toEventPlace({ id: 'a', ...point })).toEqual({ id: 'a' })
    expect(toEventPlace(point)).toEqual(point)
  })

  it('measures distances', () => {
    const zurich = { latitude: 47.3769, longitude: 8.5417 }
    const bern = { latitude: 46.948, longitude: 7.4474 }
    expect(distanceMeters(zurich, zurich)).toBe(0)
    expect(distanceMeters(zurich, bern) / 1000).toBeCloseTo(95, -1)
    expect(
      distanceMeters(zurich, { latitude: zurich.latitude + 0.0005, longitude: zurich.longitude }),
    ).toBeCloseTo(55.6, 0)
  })
})
