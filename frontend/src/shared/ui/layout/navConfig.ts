import type { Component } from 'vue'
import {
  LayoutDashboard,
  ListChecks,
  BookOpen,
  MapPin,
  MoreHorizontal,
  Radio,
  SlidersHorizontal,
  UserRound,
} from '@lucide/vue'

export interface NavItem {
  label: string
  icon: Component
  to: { name: string }
  needsLocations?: boolean
}

export interface NavGroup {
  label: string
  items: NavItem[]
}

export const primaryNavItems: NavItem[] = [
  { label: 'Dashboard', icon: LayoutDashboard, to: { name: 'dashboard' } },
  { label: 'Log', icon: ListChecks, to: { name: 'track' } },
  { label: 'Journal', icon: BookOpen, to: { name: 'journal' } },
]

export const moreNavIcon = MoreHorizontal

export const sidebarGroups: NavGroup[] = [
  {
    label: 'Configuration',
    items: [
      { label: 'Signals', icon: Radio, to: { name: 'manage-signals' } },
      { label: 'Places', icon: MapPin, to: { name: 'manage-places' }, needsLocations: true },
    ],
  },
  {
    label: 'Settings',
    items: [
      { label: 'App', icon: SlidersHorizontal, to: { name: 'app-settings' } },
      { label: 'Account', icon: UserRound, to: { name: 'account' } },
    ],
  },
]
