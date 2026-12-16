<script setup lang="ts">
import { DialogClose } from 'reka-ui'
import Dialog from '@/shared/ui/components/Dialog.vue'
import Button from '@/shared/ui/components/Button.vue'
import TextArea from '@/shared/ui/components/TextArea.vue'

const MAX_LENGTH = 2000

const open = defineModel<boolean>('open', { default: false })
const note = defineModel<string>('note', { default: '' })
</script>

<template>
  <Dialog v-model:open="open" title="Note">
    <TextArea
      v-model="note"
      aria-label="Note"
      placeholder="Write a note about this event"
      :maxlength="MAX_LENGTH"
    />

    <template #footer>
      <DialogClose as-child>
        <Button variant="primary">Done</Button>
      </DialogClose>
    </template>
  </Dialog>
</template>
