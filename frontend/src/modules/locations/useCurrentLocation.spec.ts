import { afterEach, describe, expect, it, vi } from 'vitest'
import { useCurrentLocation } from './useCurrentLocation'

describe('useCurrentLocation', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('explains that HTTPS is needed instead of reporting denied access', async () => {
    const getCurrentPosition = vi.fn()
    vi.stubGlobal('isSecureContext', false)
    vi.stubGlobal('navigator', { geolocation: { getCurrentPosition } })

    const current = useCurrentLocation()

    expect(await current.locate()).toBeNull()
    expect(current.error.value).toContain('HTTPS')
    expect(current.deniedOpen.value).toBe(false)
    expect(current.primerOpen.value).toBe(false)
    expect(getCurrentPosition).not.toHaveBeenCalled()
  })
})
