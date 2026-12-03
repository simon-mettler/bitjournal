import { createRouter, createWebHistory } from 'vue-router'
import authenticationRoutes from '@/modules/authentication/routes'
import signalRoutes from '@/modules/signals/routes'
import boardRoutes from '@/modules/boards/routes'
import journalRoutes from '@/modules/journal/routes'
import analyticsRoutes from '@/modules/analytics/routes'
import accountRoutes from '@/modules/account/routes'
import locationRoutes from '@/modules/locations/routes'

import { useAuthStore } from '@/modules/authentication/store'
import { useInstanceStore } from '@/modules/instance/store'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: { name: 'track' } },

    ...authenticationRoutes,
    ...signalRoutes,
    ...boardRoutes,
    ...journalRoutes,
    ...analyticsRoutes,
    ...accountRoutes,
    ...locationRoutes,
  ],
})

router.beforeEach(async (to, from, next) => {
  const auth = useAuthStore()
  const instance = useInstanceStore()

  await Promise.all([
    instance.loaded ? undefined : instance.load(),
    auth.initialized ? undefined : auth.tryRefresh(),
  ])

  if (to.name === 'register' && !instance.registrationEnabled) {
    return next({ name: 'login' })
  }

  if ((to.name === 'forgot-password' || to.name === 'reset-password') && !instance.emailEnabled) {
    return next({ name: 'login' })
  }

  if (to.matched.some((record) => record.meta.public)) {
    next()
  } else if (auth.isAuthenticated) {
    next()
  } else {
    next('/login')
  }
})
export default router
