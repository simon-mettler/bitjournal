import type { LayerSpecification, StyleSpecification } from 'maplibre-gl'

const PLACE_SOURCE_LAYERS = ['poi', 'aerodrome_label']
const TEXT_COLOR = '#d5dbea'
const TRANSIT_TEXT_COLOR = '#a8d4ff'
const HALO_COLOR = '#28324a'

function sourceLayer(layer: LayerSpecification): string {
  return 'source-layer' in layer ? (layer['source-layer'] ?? '') : ''
}

function sourceUrl(style: StyleSpecification, id: string): string | undefined {
  const source = style.sources[id]
  return source && 'url' in source ? source.url : undefined
}

// Returns the dark style with the place labels of the light one, recolored.
export function withPlaces(
  dark: StyleSpecification,
  light: StyleSpecification,
): StyleSpecification {
  if (dark.layers.some((layer) => sourceLayer(layer) === 'poi')) return dark
  if (JSON.stringify(dark.sprite) !== JSON.stringify(light.sprite)) return dark

  const places: LayerSpecification[] = []
  for (const layer of light.layers) {
    if (layer.type !== 'symbol' || !PLACE_SOURCE_LAYERS.includes(sourceLayer(layer))) continue
    const url = sourceUrl(light, layer.source)
    const source = Object.keys(dark.sources).find((id) => url && sourceUrl(dark, id) === url)
    if (!source || dark.layers.some((other) => other.id === layer.id)) continue
    places.push({
      ...layer,
      source,
      paint: {
        ...layer.paint,
        'text-color': layer.id.includes('transit') ? TRANSIT_TEXT_COLOR : TEXT_COLOR,
        'text-halo-color': HALO_COLOR,
      },
    })
  }

  const found = dark.layers.findIndex((layer) => sourceLayer(layer) === 'place')
  const at = found < 0 ? dark.layers.length : found
  return { ...dark, layers: [...dark.layers.slice(0, at), ...places, ...dark.layers.slice(at)] }
}
