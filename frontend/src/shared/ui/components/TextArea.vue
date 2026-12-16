<script setup lang="ts">
import { Label } from 'reka-ui'
import { useId } from 'vue'

defineProps<{
  label?: string
  placeholder?: string
}>()

const model = defineModel<string>()
defineOptions({ inheritAttrs: false })
const id = useId()
</script>

<template>
  <div class="field">
    <Label v-if="label" class="label" :for="id">
      {{ label }}
    </Label>
    <textarea
      :id="id"
      v-model="model"
      class="textarea"
      :placeholder="placeholder"
      v-bind="$attrs"
    />
  </div>
</template>

<style scoped>
.field {
  display: flex;
  flex-direction: column;
  width: 100%;
  min-width: 0;
}

.label {
  padding-left: 8px;
  margin-bottom: 6px;
  font-size: var(--font-size-sm);
  font-weight: var(--font-weight-normal);
  color: var(--input-color-label);
}

.textarea {
  width: 100%;
  min-height: 160px;
  padding: 10px;
  resize: none;
  font-family: inherit;
  font-size: var(--font-size-base);
  line-height: 1.5;
  color: var(--input-color-text);
  background-color: var(--input-color-background);
  border: var(--input-border);
  border-radius: var(--input-radius);
  box-sizing: border-box;
  box-shadow: var(--input-shadow);
  outline: none;
  transition: box-shadow 160ms ease;

  &:focus {
    box-shadow: var(--input-shadow-focus);
    border: var(--input-border-focus);
  }
}
</style>
