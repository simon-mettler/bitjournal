<script setup lang="ts">
// The surface of the picker and the place editor:
// the whole screen on a phone, a dialog on larger ones.
import {
  DialogClose,
  DialogContent,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
} from 'reka-ui'
import { ArrowLeft, X } from '@lucide/vue'
import IconButton from '@/shared/ui/components/IconButton.vue'

defineProps<{
  title: string
  layer: number
  back?: boolean
}>()

const emit = defineEmits<{
  back: []
  openAutoFocus: [event: Event]
}>()

const open = defineModel<boolean>('open', { default: false })
</script>

<template>
  <DialogRoot v-model:open="open">
    <DialogPortal>
      <DialogOverlay class="sheet-overlay" :style="{ zIndex: layer }" />
      <DialogContent
        class="sheet"
        :style="{ zIndex: layer + 1 }"
        :aria-describedby="undefined"
        @open-auto-focus="emit('openAutoFocus', $event)"
      >
        <header class="sheet-header">
          <IconButton
            v-if="back"
            variant="tertiary"
            aria-label="Back to places"
            @click="emit('back')"
          >
            <ArrowLeft :size="22" />
          </IconButton>
          <DialogTitle class="sheet-title">{{ title }}</DialogTitle>
          <DialogClose as-child>
            <IconButton variant="tertiary" aria-label="Close"><X :size="22" /></IconButton>
          </DialogClose>
        </header>
        <slot />
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped>
.sheet-overlay {
  position: fixed;
  inset: 0;
  backdrop-filter: var(--backdrop-blur);
  animation: overlayShow 700ms cubic-bezier(0.16, 1, 0.3, 1);
  overflow: hidden;
  overscroll-behavior: contain;
  touch-action: none;
}

@keyframes overlayShow {
  from {
    opacity: 0;
  }

  to {
    opacity: 1;
  }
}

.sheet {
  --input-color-background: var(--color-surface-muted);
  --input-shadow: none;
  position: fixed;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background-color: var(--color-surface);
  color: var(--color-text);
  box-shadow: var(--shadow-lg);
  top: var(--visual-viewport-offset-top, 0px);
  left: 0;
  right: 0;
  height: var(--visual-viewport-height, 100dvh);
  padding-top: env(safe-area-inset-top);
}

@media (min-width: 768px) {
  .sheet {
    top: calc(var(--visual-viewport-offset-top, 0px) + var(--visual-viewport-height, 100dvh) / 2);
    left: 50%;
    right: auto;
    width: 520px;
    height: min(720px, calc(var(--visual-viewport-height, 100dvh) - 2 * var(--spacing-lg)));
    transform: translate(-50%, -50%);
    border-radius: var(--dialog-radius);
    padding-top: 0;
  }
}

.sheet-header {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: var(--spacing-sm);
  padding: var(--spacing-sm) var(--spacing-sm) var(--spacing-sm) var(--spacing-md);
}

.sheet-title {
  flex: 1;
  margin: 0;
  font-size: 1.25rem;
  font-weight: var(--font-weight-bold);
  color: var(--color-primary);
}
</style>
