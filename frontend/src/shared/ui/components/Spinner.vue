<script setup lang="ts">
import { LoaderCircle } from '@lucide/vue'
</script>

<template>
  <LoaderCircle class="spinner" />
</template>

<style scoped>
.spinner {
  animation: spin 900ms linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .spinner {
    animation-duration: 3s;
  }
}
</style>
