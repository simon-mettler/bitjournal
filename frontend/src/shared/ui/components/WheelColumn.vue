<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'

const props = defineProps<{
  min: number
  max: number
  label: string
}>()

const model = defineModel<number>({ required: true })

const ITEM_HEIGHT = 40
const VISIBLE = 5
const RENDER_RADIUS = 3
// Time constant of the momentum: the wheel coasts about `v * TAU` items after release.
const TAU = 225

const count = computed(() => props.max - props.min + 1)

function valueAt(index: number) {
  return props.min + (((index % count.value) + count.value) % count.value)
}

function indexFor(value: number, near: number) {
  const offset = value - props.min
  const base = Math.round((near - offset) / count.value)
  return offset + base * count.value
}

// Position of the wheel in items. Unbounded: the list repeats forever.
const pos = ref(indexFor(model.value, 0))
const current = computed(() => Math.round(pos.value))

const items = computed(() =>
  Array.from({ length: RENDER_RADIUS * 2 + 1 }, (_, i) => {
    const index = current.value - RENDER_RADIUS + i
    const distance = index - pos.value
    return {
      index,
      value: valueAt(index),
      style: {
        transform: `translateY(${distance * ITEM_HEIGHT}px) rotateX(${distance * -18}deg)`,
        opacity: Math.max(0.12, 1 - Math.abs(distance) * 0.38),
      },
      selected: index === current.value,
    }
  }),
)

watch(current, () => {
  const value = valueAt(current.value)
  if (value !== model.value) model.value = value
})

watch(model, (value) => {
  if (value === valueAt(current.value)) return
  stopAnimation()
  pos.value = indexFor(value, pos.value)
})

let frame = 0
function stopAnimation() {
  cancelAnimationFrame(frame)
  frame = 0
}

function animateTo(target: number, duration: number) {
  stopAnimation()
  const from = pos.value
  if (target === from) return
  const start = performance.now()
  const step = (now: number) => {
    const t = Math.min(1, (now - start) / duration)
    const eased = 1 - Math.pow(1 - t, 3)
    pos.value = from + (target - from) * eased
    frame = t < 1 ? requestAnimationFrame(step) : 0
  }
  frame = requestAnimationFrame(step)
}

function glideBy(velocity: number) {
  // velocity in items per ms; coast, then settle on a whole item
  const target = Math.round(pos.value + velocity * TAU)
  const distance = Math.abs(target - pos.value)
  animateTo(target, Math.min(1400, Math.max(220, 220 + distance * 45)))
}

// --- pointer dragging (touch, mouse, pen) ---
let dragging = false
let moved = false
let lastY = 0
let samples: { y: number; t: number }[] = []

function onPointerDown(event: PointerEvent) {
  if (event.pointerType === 'mouse' && event.button !== 0) return
  stopAnimation()
  dragging = true
  moved = false
  lastY = event.clientY
  samples = [{ y: event.clientY, t: performance.now() }]
}

function onPointerMove(event: PointerEvent) {
  if (!dragging) return
  const dy = event.clientY - lastY
  if (!moved) {
    if (Math.abs(dy) < 3) return
    moved = true
    // capture only once dragging, so a plain tap still reaches the item's click handler
    ;(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId)
  }
  lastY = event.clientY
  pos.value -= dy / ITEM_HEIGHT
  const now = performance.now()
  samples.push({ y: event.clientY, t: now })
  samples = samples.filter((s) => now - s.t < 100)
}

function onPointerUp(event: PointerEvent) {
  if (!dragging) return
  dragging = false
  const el = event.currentTarget as HTMLElement
  if (el.hasPointerCapture(event.pointerId)) el.releasePointerCapture(event.pointerId)
  if (!moved) return // a tap: the item's own click handler takes over
  const now = performance.now()
  const first = samples[0]
  const idle = now - (samples.at(-1)?.t ?? now)
  const dt = first ? now - first.t : 0
  const velocity = first && dt > 0 && idle < 80 ? -(event.clientY - first.y) / dt / ITEM_HEIGHT : 0
  glideBy(velocity)
}

function onItemClick(index: number) {
  if (moved) return
  animateTo(index, 260)
}

// --- mouse wheel / trackpad ---
let wheelTarget = 0
let wheelAccumulator = 0
function onWheel(event: WheelEvent) {
  event.preventDefault()
  wheelAccumulator += event.deltaY
  if (Math.abs(wheelAccumulator) < ITEM_HEIGHT * 0.6) return
  const steps =
    Math.sign(wheelAccumulator) * Math.max(1, Math.round(Math.abs(wheelAccumulator) / ITEM_HEIGHT))
  wheelAccumulator = 0
  wheelTarget = (frame ? wheelTarget : current.value) + steps
  animateTo(wheelTarget, 200)
}

function onKeydown(event: KeyboardEvent) {
  const step = event.key === 'ArrowUp' ? -1 : event.key === 'ArrowDown' ? 1 : 0
  if (!step) return
  event.preventDefault()
  animateTo(current.value + step, 160)
}

onBeforeUnmount(stopAnimation)
</script>

<template>
  <div
    class="wheel"
    :style="{ '--item-height': `${ITEM_HEIGHT}px`, '--visible': VISIBLE }"
    role="spinbutton"
    tabindex="0"
    :aria-label="label"
    :aria-valuemin="min"
    :aria-valuemax="max"
    :aria-valuenow="model"
    @pointerdown="onPointerDown"
    @pointermove="onPointerMove"
    @pointerup="onPointerUp"
    @pointercancel="onPointerUp"
    @wheel="onWheel"
    @keydown="onKeydown"
  >
    <div class="wheel-highlight" aria-hidden="true" />
    <div class="wheel-items">
      <div
        v-for="item in items"
        :key="item.index"
        class="wheel-item"
        :class="{ selected: item.selected }"
        :style="item.style"
        @click="onItemClick(item.index)"
      >
        {{ String(item.value).padStart(2, '0') }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.wheel {
  position: relative;
  flex: 1;
  height: calc(var(--item-height) * var(--visible));
  overflow: hidden;
  mask-image: linear-gradient(transparent, #000 30%, #000 70%, transparent);
  touch-action: none;
  user-select: none;
  cursor: grab;
  outline: none;
}

.wheel:active {
  cursor: grabbing;
}

.wheel-highlight {
  position: absolute;
  inset-inline: 0;
  top: calc(var(--item-height) * 2);
  height: var(--item-height);
  border-radius: var(--radius-sm);
  background-color: var(--color-primary-soft);
  pointer-events: none;
}

.wheel-items {
  position: absolute;
  inset: 0;
  perspective: 400px;
}

.wheel-item {
  position: absolute;
  inset-inline: 0;
  top: calc(var(--item-height) * 2);
  display: flex;
  align-items: center;
  justify-content: center;
  height: var(--item-height);
  font-size: 1.375rem;
  font-variant-numeric: tabular-nums;
  color: var(--color-text-light);
  will-change: transform;
}

.wheel-item.selected {
  color: var(--color-text);
  font-weight: 600;
}

.wheel:focus-visible {
  border-radius: var(--radius-sm);
  box-shadow: inset 0 0 0 2px var(--color-focus);
}
</style>
