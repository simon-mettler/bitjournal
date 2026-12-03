<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { Map as MapLibreMap, Marker as MapLibreMarker, StyleSpecification } from 'maplibre-gl'
import { roundPoint } from '../format'
import { withPlaces } from '../mapStyle'
import type { LatLng } from '../types'

const LOAD_TIMEOUT = 20_000
const PLACES_TIMEOUT = 5_000

const props = defineProps<{
  styleUrl: string
  placesStyleUrl: string
  center: LatLng | null
  zoom: number
  marker: LatLng | null
}>()

const emit = defineEmits<{
  pick: [point: LatLng]
  failed: []
}>()

const el = ref<HTMLElement | null>(null)
let map: MapLibreMap | null = null
let pin: MapLibreMarker | null = null
let disposed = false
let loadTimer: number | undefined

function showMarker() {
  if (!map || !pin) return
  if (props.marker) {
    pin.setLngLat([props.marker.longitude, props.marker.latitude]).addTo(map)
  } else {
    pin.remove()
  }
}

let styleRequest = 0

async function fetchStyle(url: string): Promise<StyleSpecification | null> {
  try {
    const response = await fetch(url, { signal: AbortSignal.timeout(PLACES_TIMEOUT) })
    return response.ok ? await response.json() : null
  } catch (err) {
    console.warn('map places unavailable', err)
    return null
  }
}

async function applyStyle() {
  const request = ++styleRequest
  const places = props.placesStyleUrl ? await fetchStyle(props.placesStyleUrl) : null
  if (request !== styleRequest || !map) return
  map.setStyle(props.styleUrl, {
    diff: false,
    transformStyle: places ? (_, next) => withPlaces(next, places) : undefined,
  })
}

onMounted(async () => {
  let maplibre: typeof import('maplibre-gl')
  try {
    let workerUrl: string
    ;[maplibre, { default: workerUrl }] = await Promise.all([
      import('maplibre-gl'),
      import('maplibre-gl/dist/maplibre-gl-worker.mjs?url'),
      import('maplibre-gl/dist/maplibre-gl.css'),
    ])
    maplibre.setWorkerUrl(workerUrl)
  } catch (err) {
    console.error(err)
    emit('failed')
    return
  }
  if (disposed || !el.value) return

  map = new maplibre.Map({
    container: el.value,
    center: props.center ? [props.center.longitude, props.center.latitude] : [10, 30],
    zoom: props.zoom,
    minZoom: 1,
    maxZoom: 19,
    dragRotate: false,
    pitchWithRotate: false,
    attributionControl: { compact: false },
  })
  map.touchZoomRotate.disableRotation()
  map.addControl(new maplibre.NavigationControl({ showCompass: false }), 'top-right')

  const element = document.createElement('div')
  element.className = 'bj-map-pin'
  pin = new maplibre.Marker({ element, draggable: true })
  pin.on('dragend', () => {
    const { lng, lat } = pin!.getLngLat()
    emit('pick', roundPoint({ latitude: lat, longitude: lng }))
  })

  map.on('click', (event) => {
    emit('pick', roundPoint({ latitude: event.lngLat.lat, longitude: event.lngLat.lng }))
  })

  let loaded = false
  loadTimer = window.setTimeout(() => {
    if (!loaded) emit('failed')
  }, LOAD_TIMEOUT)
  map.on('load', () => {
    loaded = true
    window.clearTimeout(loadTimer)
  })
  map.on('error', (event) => {
    console.warn('map error', event.error)
    if (!loaded && !('sourceId' in event)) emit('failed')
  })

  showMarker()
  await applyStyle()
})

watch(() => props.marker, showMarker, { deep: true })
watch(() => [props.styleUrl, props.placesStyleUrl], applyStyle)

function focus(point: LatLng, zoom = 16) {
  map?.flyTo({
    center: [point.longitude, point.latitude],
    zoom: Math.max(map.getZoom(), zoom),
    essential: true,
  })
}

defineExpose({ focus })

onBeforeUnmount(() => {
  disposed = true
  window.clearTimeout(loadTimer)
  pin?.remove()
  map?.remove()
  map = null
  pin = null
})
</script>

<template>
  <div ref="el" class="location-map" role="application" aria-label="Map" />
</template>

<style scoped>
.location-map {
  position: absolute;
  inset: 0;
}

.location-map :deep(.maplibregl-canvas-container.maplibregl-interactive) {
  cursor: crosshair;
}

.location-map :deep(.maplibregl-ctrl-top-right) {
  top: var(--spacing-sm);
  right: var(--spacing-sm);
}

.location-map :deep(.maplibregl-ctrl-attrib) {
  font-size: 11px;
}
</style>

<style>
.bj-map-pin {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--color-primary);
  border: 3px solid #fff;
  box-shadow:
    0 0 0 2px color-mix(in srgb, var(--color-primary) 40%, transparent),
    0 2px 8px rgb(0 0 0 / 35%);
  cursor: grab;
}
</style>
