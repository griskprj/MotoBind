export type MaintenanceRecordStatus = 'planned' | 'in_progress' | 'completed' | 'cancelled'
export type MaintenanceWorkStatus = 'planned' | 'completed'
export type MaintenanceWorkKind = 'replace' | 'inspect' | 'adjust' | 'repair' | 'other'
export type MaintenanceScheduleMode = 'inherit' | 'custom'

export interface MaintenanceRecordWork {
  id: number
  record_id: number
  component_id: number | null
  title: string
  category: string
  kind: MaintenanceWorkKind
  status: MaintenanceWorkStatus
  schedule_mode: MaintenanceScheduleMode
  planned_date: string | null
  planned_mileage: number | null
  completed_date: string | null
  completed_mileage: number | null
  repeat_enabled: boolean
  repeat_interval_km: number | null
  repeat_interval_days: number | null
  cost: number
  note: string | null
  source_work_id: number | null
}

export interface MaintenanceAttachment {
  id: number
  record_id: number
  file_name: string
  mime_type: string
  file_size: number
  created_at: string | null
  download_url: string
}

export interface MaintenanceRecord {
  id: number
  motorcycle_id: number
  user_id: number
  title: string
  status: MaintenanceRecordStatus
  planned_date: string | null
  planned_mileage: number | null
  completed_date: string | null
  completed_mileage: number | null
  total_cost: number
  comment: string | null
  source_record_id: number | null
  template_id: number | null
  created_at: string | null
  updated_at: string | null
  cancelled_at: string | null
  works: MaintenanceRecordWork[]
  attachments: MaintenanceAttachment[]
}

export interface MaintenanceWorkInput {
  id?: number
  component_id?: number | null
  title: string
  category?: string
  kind?: MaintenanceWorkKind
  schedule_mode?: MaintenanceScheduleMode
  planned_date?: string | null
  planned_mileage?: number | null
  completed_date?: string
  completed_mileage?: number | null
  component_sync?: 'confirm' | 'skip'
  repeat_enabled?: boolean
  repeat_interval_km?: number | null
  repeat_interval_days?: number | null
  cost?: number
  note?: string | null
}

export interface MaintenanceRecordCreate {
  motorcycle_id: number
  title: string
  status?: 'planned' | 'completed'
  planned_date?: string | null
  planned_mileage?: number | null
  comment?: string | null
  template_id?: number | null
  works: MaintenanceWorkInput[]
}

export interface MaintenanceRecordUpdate {
  title?: string
  planned_date?: string | null
  planned_mileage?: number | null
  comment?: string | null
  works?: MaintenanceWorkInput[]
}

export interface MaintenanceTemplateWork {
  id: number
  component_id: number | null
  component_template_key: string | null
  title: string
  category: string
  kind: MaintenanceWorkKind
  sort_order: number
}

export interface MaintenanceTemplate {
  id: number
  user_id: number
  motorcycle_id: number | null
  title: string
  description: string | null
  created_at: string | null
  updated_at: string | null
  works: MaintenanceTemplateWork[]
}

export interface MaintenanceTemplateInput {
  motorcycle_id?: number | null
  title: string
  description?: string | null
  works: Array<{
    title: string
    category?: string
    kind: MaintenanceWorkKind
    sort_order?: number
    component_id?: number | null
    component_template_key?: string | null
  }>
}
