<script setup lang="ts">
import { Pencil, Trash, MoreVertical, MapPin } from '@lucide/vue'
import SignalChip from '@/shared/ui/components/SignalChip.vue'
import IconButton from '@/shared/ui/components/IconButton.vue'
import DropdownMenu from '@/shared/ui/components/DropdownMenu.vue'
import { formatEventTime } from '@/modules/journal/format'
import { formatDraftEntryLabel } from '@/modules/events/format'
import { formatPlaceLabel } from '@/modules/locations/format'
import type { DropdownMenuOption } from '@/shared/ui/components/DropdownMenu.vue'
import type { Event } from '@/modules/events/types'
import { useRouter } from 'vue-router'

const router = useRouter()

const props = defineProps<{
  event: Event
}>()

const emit = defineEmits<{
  requestDelete: [event: Event]
}>()

const options: DropdownMenuOption[] = [
  {
    label: 'Edit event',
    value: 'edit-entry',
    icon: Pencil,
    onSelect: () => router.push({ name: 'track', params: { eventId: props.event.id } }),
  },
  {
    label: 'Delete event',
    value: 'delete-entry',
    icon: Trash,
    onSelect: () => emit('requestDelete', props.event),
  },
]
</script>

<template>
  <div class="journal-card">
    <div class="journal-card-top">
      <div class="journal-card-meta">
        <span class="journal-card-time">{{ formatEventTime(props.event.occurred_at) }}</span>
        <span
          v-if="props.event.place"
          class="journal-card-location"
          :title="formatPlaceLabel(props.event.place)"
        >
          <MapPin :size="14" />
          <span class="journal-card-location-name">{{ formatPlaceLabel(props.event.place) }}</span>
        </span>
      </div>

      <DropdownMenu :options="options">
        <template #trigger>
          <IconButton
            class="journal-card-menu"
            variant="tertiary"
            :aria-label="`Options for event at ${formatEventTime(props.event.occurred_at)}`"
          >
            <MoreVertical :size="18" />
          </IconButton>
        </template>
      </DropdownMenu>
    </div>

    <p v-if="props.event.note" class="journal-card-note" v-text="props.event.note" />

    <div class="journal-card-chips">
      <SignalChip
        v-for="entry in props.event.entries"
        :key="entry.signal.id"
        :signal="entry.signal"
        :value="formatDraftEntryLabel(entry)"
        clickable
        @click="router.push({ name: 'signal-stats', params: { id: entry.signal.id } })"
      />
    </div>
  </div>
</template>

<style scoped>
.journal-card {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px;
  border-radius: var(--input-radius);
  background-color: var(--color-surface);
  box-shadow: var(--shadow-card);
}

.journal-card-top {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  height: 24px;
}

.journal-card-meta {
  display: flex;
  align-items: center;
  align-self: flex-start;
  gap: 12px;
  min-width: 0;
}

.journal-card-location {
  display: flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
  color: var(--color-text-light);
  font-size: var(--font-size-sm);

  svg {
    flex-shrink: 0;
  }
}

.journal-card-location-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.journal-card-time {
  flex-shrink: 0;
  font-size: var(--font-size-base);
  font-weight: var(--font-weight-normal);
  color: var(--color-text);
}

.journal-card-menu {
  flex-shrink: 0;
  margin-top: -13px;
  margin-right: -13px;
}

.journal-card-note {
  margin: 0;
  font-size: var(--font-size-sm);
  color: var(--color-text);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.journal-card-chips {
  --input-color-background: var(--color-surface-muted);
  --input-shadow: none;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
</style>
