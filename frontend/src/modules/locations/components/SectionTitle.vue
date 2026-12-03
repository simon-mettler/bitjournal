<template>
  <h2 class="section-title"><slot /></h2>
</template>

<style scoped>
.section-title {
  margin: 0 0 var(--spacing-xs) var(--spacing-sm);
  font-size: var(--font-size-sm);
  font-weight: var(--font-weight-medium);
  color: var(--color-text-light);
}
</style>
