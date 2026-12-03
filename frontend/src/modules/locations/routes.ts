import PlacesView from '@/modules/locations/views/PlacesView.vue'
import { useInstanceStore } from '@/modules/instance/store'

const locationRoutes = [
  {
    path: '/manage/places',
    name: 'manage-places',
    component: PlacesView,
    beforeEnter: () => useInstanceStore().locationEnabled || { name: 'track' },
  },
]

export default locationRoutes
