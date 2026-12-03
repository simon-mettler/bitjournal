import { defineStore } from 'pinia'
import { getInstanceConfig } from './api'
import type { InstanceConfig } from './types'

const defaultConfig: InstanceConfig = {
  registration_enabled: true,
  email_enabled: false,
  location_enabled: false,
  geocoding_enabled: false,
  map_style_url: '',
  map_style_url_dark: '',
  notice: '',
  extra: {},
}

export const useInstanceStore = defineStore('instance', {
  state: () => ({
    config: { ...defaultConfig },
    loaded: false,
  }),

  getters: {
    registrationEnabled: (state) => state.config.registration_enabled,
    emailEnabled: (state) => state.config.email_enabled,
    locationEnabled: (state) => state.config.location_enabled,
    geocodingEnabled: (state) => state.config.geocoding_enabled,
    mapStyleUrl: (state) => state.config.map_style_url,
    mapStyleUrlDark: (state) => state.config.map_style_url_dark,
  },

  actions: {
    async load() {
      try {
        const { data } = await getInstanceConfig()
        this.config = data
      } catch {
        this.config = { ...defaultConfig }
      } finally {
        this.loaded = true
      }
    },
  },
})
