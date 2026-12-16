<script setup lang="ts">
import { Pencil, MapPin, Users } from '@lucide/vue'
import Button from '@/shared/ui/components/Button.vue'
import TimeField from '@/shared/ui/components/TimeField.vue'
import DatePicker from '@/shared/ui/components/DatePicker.vue'
import SignalChip from '@/shared/ui/components/SignalChip.vue'
import IconButton from '@/shared/ui/components/IconButton.vue'
import { formatDraftEntryLabel } from '@/modules/events/format'
import { formatPlaceLabel } from '@/modules/locations/format'
import type { DraftEntry } from '@/modules/events/types'
import type { DraftPlace } from '@/modules/locations/types'
import type { DateValue } from '@internationalized/date'
import type { TimeValue } from 'reka-ui'

defineProps<{
  entries: DraftEntry[]
  location?: DraftPlace | null
  locationEnabled?: boolean
  note?: string
  participantCount?: number
  saving?: boolean
}>()

const emit = defineEmits<{
  editEntry: [entryId: string]
  removeEntry: [entryId: string]
  noteClick: []
  locationClick: []
  peopleClick: []
  cancel: []
  save: []
}>()

const date = defineModel<DateValue>('date')
const time = defineModel<TimeValue>('time')
</script>

<template>
  <div class="draft-bar">
    <div class="draft-chips">
      <span v-if="entries.length === 0" class="draft-chip-empty"
        >Select a signal to add to this event</span
      >
      <SignalChip
        v-for="entry in entries"
        :key="entry.id"
        :signal="entry.signal"
        :value="formatDraftEntryLabel(entry)"
        :clickable="entry.signal.type !== 'tally'"
        removable
        @click="emit('editEntry', entry.id)"
        @remove="emit('removeEntry', entry.id)"
      />
    </div>

    <div class="draft-controls">
      <IconButton
        v-if="locationEnabled"
        variant="secondary"
        class="draft-icon-button"
        :aria-label="
          location ? `Location: ${formatPlaceLabel(location)}. Change or remove` : 'Set location'
        "
        :title="location ? formatPlaceLabel(location) : undefined"
        @click="emit('locationClick')"
      >
        <MapPin />
        <span v-if="location" class="draft-icon-dot" aria-hidden="true" />
      </IconButton>

      <IconButton
        variant="secondary"
        class="draft-icon-button"
        :aria-label="note?.trim() ? 'Edit note' : 'Add note'"
        @click="emit('noteClick')"
      >
        <Pencil />
        <span v-if="note?.trim()" class="draft-icon-dot" aria-hidden="true" />
      </IconButton>

      <div v-if="false">
        <IconButton variant="secondary" aria-label="Tag people" @click="emit('peopleClick')">
          <Users />
          <span v-if="participantCount" class="draft-icon-badge">{{ participantCount }}</span>
        </IconButton>
      </div>

      <span class="draft-spacer" />

      <div class="draft-datetime-input">
        <DatePicker v-model="date" />
        <TimeField v-model="time" />
      </div>
    </div>

    <div class="draft-footer">
      <Button variant="secondary" :disabled="saving" @click="emit('cancel')">Cancel</Button>
      <Button
        variant="primary"
        :disabled="entries.length === 0 || saving"
        :aria-busy="saving"
        @click="emit('save')"
        >{{ saving ? 'Saving…' : 'Save event' }}</Button
      >
    </div>
  </div>
</template>

<style scoped>
.draft-bar {
  --input-color-background: var(--color-surface-muted);
  --input-shadow: none;
  position: fixed;
  bottom: 0;
  left: var(--nav-width, 0px);
  right: 0;
  margin-inline: auto;
  max-width: var(--content-max, none);
  z-index: 25;
  display: flex;
  flex-direction: column;
  gap: var(--spacing-md);
  background-color: var(--color-surface);
  border-radius: var(--radius-lg) var(--radius-lg) 0 0;
  padding: calc(var(--spacing-md) - 5px) var(--spacing-md)
    calc(var(--spacing-md) + env(safe-area-inset-bottom)) var(--spacing-md);
  box-shadow: var(--shadow-lg);
}

.draft-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 150px;
  overflow-y: auto;
  padding: 5px;
  width: 100%;
  transform: translateX(-5px);
}

.draft-chip-empty {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 36px;
  background-color: var(--color-surface-muted);
  border-radius: var(--radius-xl);
  color: var(--color-text);
}

.draft-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

.draft-icon-button {
  position: relative;
}

.draft-icon-dot {
  position: absolute;
  top: -3px;
  right: -3px;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--color-primary);
  border: 2px solid var(--color-surface);
}

.draft-icon-badge {
  position: absolute;
  top: -4px;
  right: -4px;
  min-width: 16px;
  height: 16px;
  padding: 0 3px;
  border-radius: 999px;
  background: var(--color-primary);
  color: var(--color-on-primary);
  font-size: 10px;
  font-weight: var(--font-weight-bold);
  display: flex;
  align-items: center;
  justify-content: center;
}

.draft-spacer {
  flex: 1;
}

.draft-datetime-input {
  display: flex;
  gap: var(--spacing-sm);
  align-items: center;
}

.draft-footer {
  display: flex;
  gap: var(--spacing-sm);
}

.draft-footer > :deep(*) {
  flex: 1;
}
</style>
