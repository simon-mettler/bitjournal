import { useQueryCache } from '@pinia/colada'
import { AxiosError } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const post = vi.fn()
vi.mock('@/shared/api', () => ({ api: { post: (...args: unknown[]) => post(...args) } }))

import { useAuthStore } from './store'

function httpError(status: number) {
  return new AxiosError('failed', undefined, undefined, undefined, {
    status,
  } as AxiosError['response'])
}

describe('auth store refresh', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    post.mockReset()
    vi.useFakeTimers()
  })
  afterEach(() => vi.useRealTimers())

  it('dedupes concurrent refreshes into one request', async () => {
    post.mockResolvedValue({ data: { access: 'tok' } })
    const auth = useAuthStore()
    const [a, b] = await Promise.all([auth.refreshAccessToken(), auth.refreshAccessToken()])
    expect(a).toBe('tok')
    expect(b).toBe('tok')
    expect(post).toHaveBeenCalledTimes(1)
  })

  it('tryRefresh gives up immediately on 401', async () => {
    post.mockRejectedValue(httpError(401))
    const auth = useAuthStore()
    await auth.tryRefresh()
    expect(post).toHaveBeenCalledTimes(1)
    expect(auth.isAuthenticated).toBe(false)
    expect(auth.initialized).toBe(true)
  })

  it('tryRefresh retries transient failures and recovers', async () => {
    post.mockRejectedValueOnce(httpError(503)).mockResolvedValue({ data: { access: 'tok' } })
    const auth = useAuthStore()
    const done = auth.tryRefresh()
    await vi.runAllTimersAsync()
    await done
    expect(post).toHaveBeenCalledTimes(2)
    expect(auth.isAuthenticated).toBe(true)
  })
})

// A token like the backend's, as far as the store reads it.
const token = (userId: string, nonce = '') =>
  `h.${btoa(JSON.stringify({ user_id: userId, nonce }))}.s`

describe('auth store query cache', () => {
  const cached = () => useQueryCache().getQueryData(['boards'])

  beforeEach(() => {
    setActivePinia(createPinia())
    post.mockReset()
  })

  function signedIn() {
    const auth = useAuthStore()
    auth.setAccessToken(token('1'))
    useQueryCache().setQueryData(['boards'], ['mine'])
    return auth
  }

  it('keeps cached data when the same user gets a new token', async () => {
    const auth = signedIn()
    post.mockResolvedValue({ data: { access: token('1', 'next') } })
    await auth.refreshAccessToken()
    expect(cached()).toEqual(['mine'])
  })

  it('drops cached data when a refresh returns another user', async () => {
    const auth = signedIn()
    post.mockResolvedValue({ data: { access: token('2') } })
    await auth.refreshAccessToken()
    expect(cached()).toBeUndefined()
  })

  it.each([
    ['logout', (auth: ReturnType<typeof useAuthStore>) => auth.logout()],
    ['logout everywhere', (auth: ReturnType<typeof useAuthStore>) => auth.logoutAll()],
    [
      'account deletion',
      (auth: ReturnType<typeof useAuthStore>) => auth.deleteAccount({ email: 'a', password: 'b' }),
    ],
    [
      'an expired session',
      (auth: ReturnType<typeof useAuthStore>) => Promise.resolve(auth.clearSession()),
    ],
  ])('drops cached data on %s', async (_, end) => {
    const auth = signedIn()
    post.mockResolvedValue({})
    await end(auth)
    expect(cached()).toBeUndefined()
  })
})
