<script setup lang="ts">
import InputText from '@/shared/ui/components/InputText.vue'
import FavoriteButton from './FavoriteButton.vue'

defineProps<{
  favorite: boolean
  loading?: boolean
}>()

const emit = defineEmits<{
  typed: []
  toggleFavorite: []
}>()

const name = defineModel<string>({ required: true })
</script>

<template>
  <div class="name-field">
    <InputText
      v-model="name"
      type="text"
      maxlength="200"
      :placeholder="loading ? 'Looking up the name…' : 'Name this place (optional)'"
      aria-label="Name of the place"
      @input="emit('typed')"
    />
    <FavoriteButton
      class="star"
      :favorite="favorite"
      :disabled="loading"
      @toggle="emit('toggleFavorite')"
    />
  </div>
</template>

<style scoped>
.name-field {
  display: flex;
  align-items: center;
  gap: var(--spacing-xs);
}

.star {
  flex-shrink: 0;
}
</style>
