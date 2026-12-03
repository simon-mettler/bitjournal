export type GeolocationErrorKind = 'unsupported' | 'denied' | 'unavailable' | 'timeout'

export class GeolocationError extends Error {
  constructor(readonly kind: GeolocationErrorKind) {
    super(kind)
  }
}

export interface Position {
  latitude: number
  longitude: number
  /** Meters */
  accuracy: number
}

export function isGeolocationSupported() {
  return typeof navigator !== 'undefined' && 'geolocation' in navigator
}

export function isSecureForGeolocation() {
  return window.isSecureContext !== false
}

export async function geolocationPermission(): Promise<PermissionState | 'unknown'> {
  try {
    const status = await navigator.permissions.query({ name: 'geolocation' })
    return status.state
  } catch {
    return 'unknown'
  }
}

export function getPosition(options: PositionOptions = {}): Promise<Position> {
  return new Promise((resolve, reject) => {
    if (!isGeolocationSupported()) {
      reject(new GeolocationError('unsupported'))
      return
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) =>
        resolve({
          latitude: coords.latitude,
          longitude: coords.longitude,
          accuracy: coords.accuracy,
        }),
      (error) => {
        const kind: GeolocationErrorKind =
          error.code === error.PERMISSION_DENIED
            ? 'denied'
            : error.code === error.TIMEOUT
              ? 'timeout'
              : 'unavailable'
        reject(new GeolocationError(kind))
      },
      { enableHighAccuracy: true, timeout: 15_000, maximumAge: 60_000, ...options },
    )
  })
}

export type DevicePlatform = 'ios' | 'android' | 'other'

export function devicePlatform(): DevicePlatform {
  const ua = navigator.userAgent
  if (/iPad|iPhone|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) {
    return 'ios'
  }
  return /Android/.test(ua) ? 'android' : 'other'
}
