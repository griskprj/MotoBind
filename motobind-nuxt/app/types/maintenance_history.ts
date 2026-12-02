export type MaintenanceHistorySource = 'record' | 'event' | 'legacy'

export interface MaintenanceHistoryWork {
  id: number
  component_id: number | null
  title: string
  kind: string
  cost: number
  note: string | null
  date: string | null
  mileage: number | null
}

export interface MaintenanceHistoryItem {
  id: string
  source: MaintenanceHistorySource
  source_id: number
  date: string | null
  mileage: number | null
  title: string
  total_cost: number
  comment: string | null
  works: MaintenanceHistoryWork[]
  created_at: string | null
}

export interface MotorcycleHistoryResponse {
  items: MaintenanceHistoryItem[]
  total: number
}
