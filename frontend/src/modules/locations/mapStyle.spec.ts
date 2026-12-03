import { describe, expect, it } from 'vitest'
import type { StyleSpecification } from 'maplibre-gl'
import { withPlaces } from './mapStyle'

const tiles = 'https://tiles.example.com/planet'

function style(layers: [id: string, sourceLayer: string][], source = 'map'): StyleSpecification {
  return {
    version: 8,
    sprite: 'https://tiles.example.com/sprite',
    sources: { [source]: { type: 'vector', url: tiles } },
    layers: layers.map(([id, sourceLayer]) => ({
      id,
      type: 'symbol',
      source,
      'source-layer': sourceLayer,
      paint: { 'text-color': '#666', 'text-halo-width': 1 },
    })),
  }
}

const light = style(
  [
    ['road', 'transportation_name'],
    ['poi_transit', 'poi'],
    ['airport', 'aerodrome_label'],
  ],
  'light-source',
)
const dark = style([
  ['street', 'transportation_name'],
  ['town', 'place'],
])

describe('withPlaces', () => {
  it('adds the place layers below the town names, on the dark source', () => {
    const result = withPlaces(dark, light)
    expect(result.layers.map((layer) => layer.id)).toEqual([
      'street',
      'poi_transit',
      'airport',
      'town',
    ])
    expect(result.layers[1]).toMatchObject({ source: 'map', paint: { 'text-halo-width': 1 } })
    expect(result.layers[1]?.paint).not.toMatchObject({ 'text-color': '#666' })
  })

  it('leaves a dark style with its own places alone', () => {
    const own = style([['shops', 'poi']])
    expect(withPlaces(own, light)).toBe(own)
  })

  it('adds nothing when icons or map data differ', () => {
    expect(withPlaces({ ...dark, sprite: 'https://other.example.com/sprite' }, light).layers).toBe(
      dark.layers,
    )
    const elsewhere = {
      ...dark,
      sources: { map: { type: 'vector' as const, url: 'https://other.example.com/planet' } },
    }
    expect(withPlaces(elsewhere, light).layers).toHaveLength(2)
  })
})
