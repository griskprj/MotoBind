# Maintenance V2 consolidation

**Status:** Approved direction; implementation in progress  
**Decision:** `MaintenanceRecord` / `MaintenanceRecordWork` (Maintenance V2) are the only canonical maintenance model for new and existing user-facing maintenance workflows.

## Scope

This consolidation covers:
- planned maintenance;
- completed maintenance history;
- grouped service visits and individual works;
- recurrence and generated follow-up work;
- component service history and component state synchronization;
- maintenance templates and quick-start generation;
- API and frontend consumers.

The deprecated `frontend/` application is out of scope. The active Nuxt application is the repository's `frontend/` directory.

## Current repository inventory

The current backend registers three maintenance-related API surfaces:
- `/api/maintenance` backed by `Maintenance` and `MaintenanceService`;
- `/api/maintenance/events` backed by `MaintenanceEvent`, `MaintenanceWork`, and `EventService`;
- `/api/v2/maintenance-records` backed by `MaintenanceRecord` and `MaintenanceV2Service`;
- templates are separately exposed under `/api/v2/maintenance-templates`.

The V2 history endpoint currently composes a timeline from three generations:
1. `maintenance_records`;
2. `maintenance_events` / `maintenance_works`;
3. completed rows from `maintenances`.

Therefore deleting the old models or tables before data migration would hide or destroy historical user data.

The active Nuxt motorcycle page renders `MotorcycleMaintenanceV2Tab` for the maintenance tab. However, the repository still contains the legacy `MotorcycleMaintenanceTab` component, legacy maintenance types, and the old quick-start component/API client. These references must be inventoried and either migrated or proven unused before removal.

Component history currently has legacy event/work dependencies. Component history and component last-service fields must be preserved when moving those events into V2.

## Non-negotiable safety rules

1. Do not drop or truncate `maintenances`, `maintenance_events`, or `maintenance_works` until migration has been run against a production-like database and row counts / ownership / costs / dates / mileages / component links have been reconciled.
2. Preserve each source row's provenance during migration where practical, and make the migration idempotent.
3. Do not create duplicate V2 records if a migration is retried.
4. Keep existing user-visible history complete throughout rollout.
5. Keep component state and recurrence behavior consistent after migration.
6. Do not modify the deprecated frontend application.
7. Do not change production data as part of code deployment without a separately reviewed migration and backup.

## Implementation sequence

### Phase 1 — dependency inventory
- Enumerate all imports, route registrations, API client methods, frontend calls, scheduler jobs, admin/reporting queries, model relationships, tests, and migrations that reference the legacy models/services.
- Determine whether `MaintenanceEvent` is used only as a historical event source or also as a write path for component service operations.
- Record all current schema and data relationships.

### Phase 2 — V2 parity
- Move any still-used write behavior from `MaintenanceService` and `EventService` into V2 services.
- Move component history reads and component last-service synchronization to V2 works.
- Implement V2 quick-start/template generation without creating legacy `Maintenance` rows.
- Keep API behavior compatible until frontend and integrations have moved.

### Phase 3 — data migration
- Add an Alembic migration that copies legacy planned/completed maintenance and event/work rows into V2 records/works.
- Define deterministic source-to-target mapping and idempotency markers.
- Preserve dates, mileage, cost, comments, categories, work kind, component links, and recurrence semantics where the source data supports them.
- Reconcile source and target counts and report unmappable records rather than silently dropping them.

### Phase 4 — consumer cutover
- Move all active Nuxt components and API client methods to V2.
- Remove legacy quick-start calls and route usage.
- Verify garage, maintenance center, component pages, reminders, statistics, exports, admin functions, and scheduler jobs against V2.

### Phase 5 — legacy removal
- Remove old API blueprints, services, schemas, model imports, and obsolete frontend types/components only after dependency checks pass.
- Remove legacy tables only in a separate, reviewed migration after a retention window and successful production reconciliation.

## Acceptance criteria

- New maintenance plans and completed work are written only to V2.
- No active frontend, scheduler, admin, reporting, or component workflow calls legacy maintenance APIs or writes legacy tables.
- All historical rows from both legacy sources remain visible through V2 history.
- Migration can be rerun safely without duplicate V2 records.
- Component service dates, mileages, and state remain correct.
- Recurrence creates exactly one successor per completed work.
- Tests cover migration mapping, ownership boundaries, component synchronization, history aggregation, and rollback/backup procedure.
- Legacy tables are not dropped until explicit production reconciliation is signed off.
