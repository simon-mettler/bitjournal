<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import Modal from '@/shared/ui/components/Dialog.vue'
import Button from '@/shared/ui/components/Button.vue'
import InputText from '@/shared/ui/components/InputText.vue'
import { DialogClose } from 'reka-ui'
import { getSignals } from '@/modules/signals/api'
import type { Signal } from '@/modules/signals/types'

const props = withDefaults(
  defineProps<{
    excludeIds?: string[]
    multiple?: boolean
    title?: string
    allowCreate?: boolean
    maxSelect?: number
    disabledReason?: (signal: Signal, picked: Signal[]) => string | null
  }>(),
  { excludeIds: () => [], multiple: true },
)
const emit = defineEmits<{ add: [signals: Signal[]]; create: [name: string] }>()

const open = ref(false)
const search = ref('')
const allSignals = ref<Signal[]>([])
const selectedIds = ref<Set<string>>(new Set())

async function loadSignals() {
  const { data } = await getSignals()
  allSignals.value = data
}

const availableSignals = computed(() =>
  allSignals.value.filter((s) => !props.excludeIds.includes(s.id)),
)

const filteredSignals = computed(() => {
  const query = search.value.trim().toLowerCase()
  if (!query) return availableSignals.value
  return availableSignals.value.filter((s) => s.name.toLowerCase().includes(query))
})

function confirmAdd(chosen: Signal[]) {
  emit('add', chosen)
  selectedIds.value = new Set()
  open.value = false
}

function onCreate() {
  open.value = false
  emit('create', search.value.trim())
  search.value = ''
}

const picked = computed(() =>
  [...selectedIds.value].flatMap((id) => allSignals.value.find((s) => s.id === id) ?? []),
)

function rowDisabled(signal: Signal): string | null {
  if (selectedIds.value.has(signal.id)) return null
  const others = picked.value
  if (props.maxSelect !== undefined && others.length >= props.maxSelect) return 'Limit reached'
  return props.disabledReason?.(signal, others) ?? null
}

function onRowClick(signal: Signal) {
  if (rowDisabled(signal)) return
  if (!props.multiple) return confirmAdd([signal])
  if (selectedIds.value.has(signal.id)) selectedIds.value.delete(signal.id)
  else selectedIds.value.add(signal.id)
}

onMounted(loadSignals)
</script>

<template>
  <Modal
    v-model:open="open"
    no-auto-focus
    :title="title ?? (multiple ? 'Add signals' : 'Select signal')"
  >
    <template #trigger>
      <slot name="trigger">
        <Button>{{ multiple ? 'Add signal' : 'Select signal' }}</Button>
      </slot>
    </template>

    <InputText v-model="search" placeholder="Search signals..." />

    <ul class="picker-list">
      <li
        v-for="signal in filteredSignals"
        :key="signal.id"
        class="picker-row"
        :class="{ selected: selectedIds.has(signal.id), disabled: rowDisabled(signal) }"
        :aria-disabled="rowDisabled(signal) !== null"
        @click="onRowClick(signal)"
        @mousedown.prevent
      >
        <span class="picker-name">{{ signal.name }}</span>
        <span class="picker-type">{{ rowDisabled(signal) ?? signal.type }}</span>
      </li>
      <li v-if="filteredSignals.length === 0" class="empty-state">No signals found.</li>
    </ul>

    <template #footer>
      <Button v-if="allowCreate" variant="secondary" @click="onCreate">Create signal</Button>
      <DialogClose v-else as-child>
        <Button variant="secondary">Cancel</Button>
      </DialogClose>
      <Button
        v-if="multiple"
        variant="primary"
        :disabled="selectedIds.size === 0"
        @click="confirmAdd(picked)"
      >
        Add {{ selectedIds.size || '' }}
      </Button>
    </template>
  </Modal>
</template>

<style scoped>
.picker-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.picker-row {
  display: flex;
  justify-content: space-between;
  padding: 10px 12px;
  border-radius: var(--input-radius);
  cursor: pointer;
}

.picker-row:hover {
  background-color: var(--color-primary-soft);
}

.picker-row.disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.picker-row.disabled:hover {
  background-color: transparent;
}

.picker-row.selected {
  background: var(--color-primary);
  color: var(--color-on-primary);
}

.picker-type {
  color: var(--input-color-label);
  font-size: var(--font-size-sm);
}

.picker-row.selected .picker-type {
  color: var(--color-on-primary);
  opacity: 0.85;
}

.empty-state {
  padding: 16px;
  text-align: center;
  color: var(--input-color-label);
}
</style>
