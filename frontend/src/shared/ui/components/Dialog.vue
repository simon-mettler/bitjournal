<script setup lang="ts">
import {
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
  DialogTrigger,
} from 'reka-ui'
import { X } from '@lucide/vue'

defineProps<{
  title: string
  description?: string
  hideClose?: boolean
  noAutoFocus?: boolean
  layer?: number
}>()

const open = defineModel<boolean>('open', { default: false })
</script>

<template>
  <DialogRoot v-model:open="open">
    <DialogTrigger v-if="$slots.trigger" as-child>
      <slot name="trigger" />
    </DialogTrigger>
    <DialogPortal>
      <DialogOverlay class="dialog-overlay" :style="layer ? { zIndex: layer } : undefined" />
      <DialogContent
        class="dialog-content"
        :style="layer ? { zIndex: layer + 1 } : undefined"
        @open-auto-focus="noAutoFocus && $event.preventDefault()"
      >
        <DialogTitle class="dialog-title">
          {{ title }}
        </DialogTitle>
        <DialogDescription v-if="description" class="dialog-description">
          {{ description }}
        </DialogDescription>

        <div class="dialog-body">
          <slot />
        </div>

        <div class="dialog-footer">
          <slot name="footer" />
        </div>

        <DialogClose v-if="!hideClose" class="dialog-close" aria-label="Close">
          <X />
        </DialogClose>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped>
.dialog-overlay {
  z-index: 10;
  backdrop-filter: var(--backdrop-blur);
  position: fixed;
  inset: 0;
  animation: overlayShow 700ms cubic-bezier(0.16, 1, 0.3, 1);
  overflow: hidden;
  overscroll-behavior: contain;
  touch-action: none;
}

.dialog-content {
  --input-color-background: var(--color-surface-muted);
  --input-shadow: none;
  z-index: 11;
  background-color: var(--dialog-color-background);
  backdrop-filter: var(--glass-filter-overlay);
  border-radius: var(--dialog-radius);
  box-shadow: var(--shadow-lg);
  position: fixed;
  top: calc(var(--visual-viewport-offset-top) + var(--visual-viewport-height) / 2);
  left: 50%;
  transform: translate(-50%, -50%);
  width: 83vw;
  max-width: 450px;
  max-height: calc(
    var(--visual-viewport-height) - 2 * var(--spacing-md) - 2 * var(--dialog-padding)
  );
  padding: var(--dialog-padding);
  display: flex;
  flex-direction: column;
  animation: contentShow 600ms cubic-bezier(0.16, 1, 0.3, 1);
}

.dialog-body {
  display: flex;
  flex-direction: column;
  gap: var(--spacing-md);
  overflow-y: auto;
  overscroll-behavior: contain;
  min-height: 0;
  padding: 4px;
  margin: -4px;
}

.dialog-title {
  margin: 0 0 var(--spacing-md) 0;
  font-weight: var(--font-weight-bold);
  color: var(--color-primary);
  font-size: var(--font-size-h1);
}

.dialog-description {
  margin: 0 0 var(--spacing-md) 0;
  color: var(--color-text);
  font-size: var(--font-size-base);
}

.dialog-footer {
  display: flex;
  margin-top: var(--dialog-padding);
  gap: var(--spacing-sm);
}

.dialog-footer > :deep(*) {
  flex: 1 1 0;
  min-width: 0;
}

.dialog-close {
  font-family: inherit;
  border-radius: 100%;
  height: 40px;
  width: 40px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--color-text);
  position: absolute;
  top: var(--dialog-padding);
  right: var(--dialog-padding);
  background: none;
  border: none;
  cursor: pointer;
}

@keyframes overlayShow {
  from {
    opacity: 0;
  }

  to {
    opacity: 1;
  }
}

@keyframes contentShow {
  from {
    opacity: 0;
    transform: translate(-50%, -50%) scale(0.5);
  }

  to {
    opacity: 1;
    transform: translate(-50%, -50%) scale(1);
  }
}
</style>
