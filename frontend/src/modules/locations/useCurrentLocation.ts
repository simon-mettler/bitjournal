import { ref, watch } from 'vue'
import {
  geolocationPermission,
  getPosition,
  GeolocationError,
  isGeolocationSupported,
  isSecureForGeolocation,
} from '@/shared/lib/geolocation'
import type { LatLng } from './types'

const PRIMER_KEY = 'bitjournal-location-primer'

function primerSeen() {
  try {
    return localStorage.getItem(PRIMER_KEY) === '1'
  } catch {
    return false
  }
}

function markPrimerSeen() {
  try {
    localStorage.setItem(PRIMER_KEY, '1')
  } catch {}
}

const MESSAGES = {
  unsupported: "This device or browser can't share its location.",
  insecure: 'Your location is only available over a secure connection. Open the app via HTTPS.',
  unavailable: "Your position couldn't be determined. Check that location services are on.",
  timeout: 'Finding your position took too long. Try again, ideally with a clear view of the sky.',
} as const

/**
 * "Use my current location", step by step:
 *  1. Only ever runs from a tap, never on its own.
 *  2. Unless access is already granted, a short explanation comes first (once).
 *  3. Denied access cannot be re-requested, the user gets steps to turn it on instead.
 */
export function useCurrentLocation() {
  const locating = ref(false)
  const error = ref('')
  const primerOpen = ref(false)
  const deniedOpen = ref(false)
  let primerDecision: ((accepted: boolean) => void) | null = null

  function answerPrimer(accepted: boolean) {
    primerOpen.value = false
    primerDecision?.(accepted)
    primerDecision = null
  }

  watch(primerOpen, (open) => {
    if (!open && primerDecision) answerPrimer(false)
  })

  function askPrimer() {
    primerOpen.value = true
    return new Promise<boolean>((resolve) => (primerDecision = resolve))
  }

  async function locate(): Promise<(LatLng & { accuracy: number }) | null> {
    if (locating.value) return null
    error.value = ''

    if (!isGeolocationSupported()) {
      error.value = MESSAGES.unsupported
      return null
    }
    if (!isSecureForGeolocation()) {
      error.value = MESSAGES.insecure
      return null
    }

    const permission = await geolocationPermission()
    if (permission === 'denied') {
      deniedOpen.value = true
      return null
    }
    if (permission !== 'granted' && !primerSeen()) {
      const accepted = await askPrimer()
      if (!accepted) return null
      markPrimerSeen()
    }

    locating.value = true
    try {
      return await getPosition()
    } catch (err) {
      const kind = err instanceof GeolocationError ? err.kind : 'unavailable'
      if (kind === 'denied') deniedOpen.value = true
      else error.value = MESSAGES[kind]
      return null
    } finally {
      locating.value = false
    }
  }

  return { locating, error, primerOpen, deniedOpen, answerPrimer, locate }
}

export type CurrentLocation = ReturnType<typeof useCurrentLocation>
