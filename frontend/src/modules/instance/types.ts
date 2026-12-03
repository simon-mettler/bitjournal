export interface InstanceConfig {
  registration_enabled: boolean
  email_enabled: boolean
  location_enabled: boolean
  geocoding_enabled: boolean
  map_style_url: string
  map_style_url_dark: string
  notice: string
  extra: Record<string, unknown>
}
