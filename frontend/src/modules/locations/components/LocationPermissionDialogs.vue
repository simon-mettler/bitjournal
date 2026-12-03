<script setup lang="ts">
import { computed } from 'vue'
import Dialog from '@/shared/ui/components/Dialog.vue'
import Button from '@/shared/ui/components/Button.vue'
import { devicePlatform } from '@/shared/lib/geolocation'
import { LAYERS } from '../layers'
import type { CurrentLocation } from '../useCurrentLocation'

const props = defineProps<{
  current: CurrentLocation
}>()

const { primerOpen, deniedOpen, answerPrimer } = props.current

const steps = computed(() => {
  switch (devicePlatform()) {
    case 'ios':
      return 'Open Settings, go to Privacy & Security, then Location Services. Make sure it is on, then find Safari Websites and choose "While Using the App" or "Ask Next Time". Then come back and try again.'
    case 'android':
      return 'Tap the lock or settings icon next to the address bar, open Permissions and allow Location. If you installed bitjournal as an app, long-press its icon, open App info, then Permissions, and allow Location. Then come back and try again.'
    default:
      return 'Click the icon on the left of the address bar, open the site settings and allow Location for this site. Then try again.'
  }
})
</script>

<template>
  <Dialog
    v-model:open="primerOpen"
    :layer="LAYERS.permission"
    title="Use your location?"
    description="bitjournal can set this event's location to where you are right now. Your device will ask for permission next."
  >
    <p class="note">
      Your position is only read when you tap the button. It is not tracked in the background, and
      it is only saved with the event if you choose it.
    </p>
    <template #footer>
      <Button variant="secondary" @click="answerPrimer(false)">Not now</Button>
      <Button variant="primary" @click="answerPrimer(true)">Continue</Button>
    </template>
  </Dialog>

  <Dialog
    v-model:open="deniedOpen"
    :layer="LAYERS.permission"
    title="Location access is off"
    description="bitjournal can't read your position because access was denied. You can still pick a place on the map or search for it."
  >
    <p class="note">{{ steps }}</p>
    <template #footer>
      <Button variant="primary" @click="deniedOpen = false">Got it</Button>
    </template>
  </Dialog>
</template>

<style scoped>
.note {
  margin: 0;
  color: var(--color-text-light);
  font-size: var(--font-size-sm);
  line-height: 1.5;
}
</style>
