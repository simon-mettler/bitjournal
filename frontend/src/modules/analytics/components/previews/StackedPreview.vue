<script setup lang="ts">
// [bottom, middle, top] heights of each bar
const BARS = [
  [14, 10, 8],
  [20, 12, 10],
  [12, 16, 6],
  [24, 14, 12],
  [16, 8, 14],
  [22, 16, 10],
  [18, 12, 18],
]
const BASELINE = 66
</script>

<template>
  <svg viewBox="0 0 120 72" aria-hidden="true">
    <g v-for="(bar, index) in BARS" :key="index">
      <rect
        v-for="(height, part) in bar"
        :key="part"
        :class="`part part-${part}`"
        :x="12 + index * 14"
        :y="BASELINE - bar.slice(0, part + 1).reduce((a, b) => a + b, 0)"
        width="10"
        :height="height - 1"
      />
    </g>
    <line class="axis" x1="8" :y1="BASELINE" x2="112" :y2="BASELINE" />
  </svg>
</template>

<style scoped>
.part-0 {
  fill: var(--color-primary);
}

.part-1 {
  fill: var(--color-primary);
  opacity: 0.6;
}

.part-2 {
  fill: var(--color-primary);
  opacity: 0.3;
}

.axis {
  stroke: var(--color-surface-medium);
  stroke-opacity: 0.35;
}
</style>
