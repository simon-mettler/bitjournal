<script setup lang="ts">
import { isAxiosError } from 'axios'
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Button from '@/shared/ui/components/Button.vue'
import SignalForm from '@/modules/signals/components/SignalForm.vue'
import AppShellHeader from '@/shared/ui/layout/AppShellHeader.vue'
import AppShellFooter from '@/shared/ui/layout/AppShellFooter.vue'
import { createSignal, type CreateSignalPayload } from '@/modules/signals/api'
import type { Signal } from '@/modules/signals/types'
import Header from '@/shared/ui/components/Header.vue'
import { useToast } from '@/shared/lib/useToast'
import Footer from '@/shared/ui/components/Footer.vue'
const emit = defineEmits<{ created: [signal: Signal] }>()
const toaster = useToast()
const router = useRouter()
const route = useRoute()

const signalName = ref(typeof route.query.name === 'string' ? route.query.name : '')
const color = ref('#069dc0')
const icon = ref('')
const signalUnit = ref('')
const selectedSignalType = ref<CreateSignalPayload['type']>('tally')
const selectedSummaryMethod = ref<CreateSignalPayload['summary_method']>('total')
const emptyDaysAsZero = ref(false)
const minValue = ref<number>()
const maxValue = ref<number>()
const minLabel = ref('')
const maxLabel = ref('')
const errors = ref<Record<string, string[]>>({})
const submitting = ref(false)
const signalFormRef = ref<InstanceType<typeof SignalForm>>()

function resetForm() {
  signalName.value = ''
  color.value = '#069dc0'
  icon.value = ''
  signalUnit.value = ''
  selectedSignalType.value = 'tally'
  selectedSummaryMethod.value = 'total'
  emptyDaysAsZero.value = false
  minValue.value = undefined
  maxValue.value = undefined
  minLabel.value = ''
  maxLabel.value = ''
  errors.value = {}
}

async function submitSignal() {
  const valid = signalFormRef.value?.validateAll()
  if (!valid) return

  const payload: CreateSignalPayload = {
    name: signalName.value,
    type: selectedSignalType.value,
    summary_method: selectedSummaryMethod.value,
    empty_days_as_zero: emptyDaysAsZero.value,
    color: color.value,
    icon: icon.value || 'Circle',
  }

  if (selectedSignalType.value === 'value') {
    payload.value_config = { unit: signalUnit.value }
  }
  if (
    selectedSignalType.value === 'range' &&
    minValue.value !== undefined &&
    maxValue.value !== undefined
  ) {
    payload.range_config = {
      min_value: minValue.value,
      max_value: maxValue.value,
      min_label: minLabel.value,
      max_label: maxLabel.value,
    }
  }

  submitting.value = true
  errors.value = {}
  try {
    const { data } = await createSignal(payload)
    emit('created', data)
    resetForm()
    const boardId = route.query.boardId
    if (typeof boardId === 'string') {
      await router.replace({ name: 'track', query: { boardId, addSignalId: data.id } })
    } else {
      router.back()
    }
  } catch (err) {
    console.error(err)
    if (isAxiosError(err) && err.response?.status === 400 && err.response.data) {
      errors.value = err.response.data
    }
    toaster.toast({ description: 'Could not create signal.', variant: 'danger' })
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <AppShellHeader>
    <Header heading="Create signal"></Header>
  </AppShellHeader>

  <div class="add-signal-content">
    <SignalForm
      ref="signalFormRef"
      v-model:name="signalName"
      v-model:color="color"
      v-model:icon="icon"
      v-model:unit="signalUnit"
      v-model:type="selectedSignalType"
      v-model:summary-method="selectedSummaryMethod"
      v-model:empty-days-as-zero="emptyDaysAsZero"
      v-model:min-value="minValue"
      v-model:max-value="maxValue"
      v-model:min-label="minLabel"
      v-model:max-label="maxLabel"
      :errors="errors"
    />
  </div>
  <AppShellFooter>
    <Footer>
      <Button variant="secondary" @click="router.back()">Cancel</Button>
      <Button :disabled="submitting" variant="primary" @click="submitSignal()">
        {{ submitting ? 'Saving...' : 'Create signal' }}
      </Button>
    </Footer>
  </AppShellFooter>
</template>

<style scoped>
.add-signal-content {
  padding: 0 var(--padding-app);
}
</style>
