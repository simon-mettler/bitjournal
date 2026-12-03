import { useToast } from '@/shared/lib/useToast'
import { useLocationsStore } from './store'
import type { DraftPlace } from './types'

export function useToggleFavorite() {
  const locations = useLocationsStore()
  const toaster = useToast()

  return async function toggleFavorite(draft: DraftPlace) {
    try {
      return await locations.toggleFavorite(draft)
    } catch (err) {
      console.error(err)
      toaster.toast({ description: 'Could not update your favorites.', variant: 'danger' })
      return null
    }
  }
}
