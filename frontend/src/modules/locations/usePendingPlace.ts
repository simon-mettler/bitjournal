import { onScopeDispose, ref } from 'vue'
import { reversePlace } from './api'
import { roundPoint, toDraftPlace } from './format'
import type { DraftPlace, LatLng } from './types'

const LOOKUP_DELAY_MS = 350

/**
 * The point selected on the picker's map, and the lookup of its name.
 */
export function usePendingPlace(canLookUp: () => boolean) {
  const pending = ref<DraftPlace | null>(null)
  const resolving = ref(false)
  let nameTouched = false
  let timer: ReturnType<typeof setTimeout> | undefined
  let abort: AbortController | null = null

  function cancelLookup() {
    clearTimeout(timer)
    abort?.abort()
    resolving.value = false
  }

  async function lookUp(point: LatLng) {
    const controller = new AbortController()
    abort = controller
    try {
      const { data } = await reversePlace(point, controller.signal)
      if (controller.signal.aborted || nameTouched || !pending.value) return
      pending.value.name = data.result?.name ?? ''
    } catch {
    } finally {
      if (!controller.signal.aborted) resolving.value = false
    }
  }

  function pick(point: LatLng) {
    cancelLookup()
    const rounded = roundPoint(point)
    pending.value = { ...rounded, name: '' }
    nameTouched = false
    if (!canLookUp()) return
    resolving.value = true
    timer = setTimeout(() => void lookUp(rounded), LOOKUP_DELAY_MS)
  }

  function show(place: DraftPlace) {
    cancelLookup()
    pending.value = { ...toDraftPlace(place), ...roundPoint(place) }
    nameTouched = true
  }

  function clear() {
    cancelLookup()
    pending.value = null
  }

  function keepName() {
    nameTouched = true
  }

  onScopeDispose(cancelLookup)

  return { pending, resolving, pick, show, clear, keepName, cancelLookup }
}
