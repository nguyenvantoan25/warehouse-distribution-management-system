import { api } from '../../shared/api/client'
import { command } from '../../shared/api/commands'

export interface ManagedLocation {
  id: string; code: string; warehouseId: string; layoutVersion: number
  row: number | null; level: number | null; column: number | null
  isBlocked: boolean; version: number
}
export interface LocationConfiguration {
  warehouseId: string
  layout: { rows: number; levels: number; columns: number; rackType: 'single'; totalPositions: number }
  locations: ManagedLocation[]
}
export const getLocationConfiguration = () => api<LocationConfiguration>('/locations/management')
export const setLocationAvailability = (location: ManagedLocation, reason: string) => command<ManagedLocation>(
  `/locations/${encodeURIComponent(location.id)}/availability`,
  { version: location.version, is_blocked: !location.isBlocked, reason: reason.trim() },
)
