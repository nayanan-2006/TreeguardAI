# MIGRATION_CHECKLIST.md

> **Reconciliation status:** This is a proposed migration checklist for adding
> future tables and indexes. The current implementation only guarantees the
> three environmental columns and the three existing core tables. Do not treat
> proposed tables or indexes as implemented merely because they appear below.

## 1. Pre-migration backup

- Stop every process that could write to `treeguard.db`.
- Confirm the absolute path is `C:\Users\nayan\TreeguardAi\treeguard.db`.
- Copy the database to a timestamped backup outside the original database location.
- Record file size and SHA-256 before migration.
- Record exact row counts for `trees`, `observations` and `maintenance`.
- Record `sqlite_sequence` values.
- Run `PRAGMA integrity_check` and require `ok`.
- Run `PRAGMA foreign_key_check` and require no rows.
- Read the current migration version and baseline schema.

## 2. Schema preconditions

Before opening the migration transaction:

- Determine whether `schema_migrations` exists.
- If absent, treat the database as baseline version 0 only if all baseline tables and columns match the Step 2 audit.
- Reject the migration if a migration table is partially present or malformed.
- Reject if version 1 or any later version is already recorded.
- Reject if any target table, target column or target index has a conflicting definition.
- Reject if either required existing table or a required baseline column is missing.
- Reject if unexpected indexes or constraints conflict with the target migration.
- `CREATE TABLE IF NOT EXISTS` is not sufficient: it can hide partial, mismatched or manually altered schemas and is not, by itself, a complete idempotency mechanism.

## 3. Per-object existence checks

Before creating each object:

- For `schema_migrations`: verify table existence, exact required columns and primary key.
- For each of `temperature_c`, `rainfall_mm`, `humidity_pct`: inspect `PRAGMA table_info(observations)` and verify name/type/NULL behavior before adding.
- For `predictions`, `risk_assessments` and `maintenance_status_history`: inspect `sqlite_schema` and reject mismatches.
- For every proposed index: inspect `PRAGMA index_list` and `PRAGMA index_info`; verify columns and uniqueness.
- If an exact object exists and is compatible, do not recreate it.
- If a compatible object is missing, create it inside the transaction.
- If an object has a conflicting name or definition, stop and require manual review; do not drop or rebuild it.

## 4. Migration sequence

1. Test the migration against a copy of `treeguard.db`.
2. Copy and verify the backup again before the original is touched.
3. Open the migration connection.
4. Execute `PRAGMA foreign_keys = ON` and verify it returns 1.
5. Begin `BEGIN IMMEDIATE`.
6. Recheck the schema version and baseline objects inside the transaction.
7. Create or validate `schema_migrations`.
8. Add only missing nullable observation columns:
   - `temperature_c`: -10 to 60
   - `rainfall_mm`: 0 to 500
   - `humidity_pct`: 0 to 100
9. Create only missing compatible target tables.
10. Create only missing recommended indexes.
11. Insert version 1 only after every structural validation passes.
12. Recheck the migrated state before commit.
13. Commit once.
14. Run post-migration checks through the connection, then close it.

## 5. Transaction rollback

- Begin one explicit transaction for all structural changes.
- Use `ROLLBACK` for statement failure, precondition failure or post-change verification failure.
- Rollback restores the database to the state before this migration transaction, including structural changes and the version row.
- Transaction rollback is used for recoverable migration failures before commit.
- If rollback succeeds, remove or quarantine no user data and leave the original database structurally unchanged for that attempt.
- If the migration process crashes after commit or rollback itself fails, stop application use and restore the verified backup copy.
- Backup restoration is the last-resort procedure, not the normal rollback path.
- Never restore by recreating or initializing the database.
- Never restore by dropping or renaming tables or columns.

## 6. Existing-record preservation

After migration and before finalizing:

- Compare against the pre-migration snapshot rather than assuming fixed counts.
- Verify all existing primary-key values and existing non-environmental values unchanged.
- Verify existing observations have SQL NULL in `temperature_c`, `rainfall_mm` and `humidity_pct`.
- Verify no maintenance status was changed.
- Verify no maintenance-status-history rows were invented.
- Verify `sqlite_sequence` is not reset.

## 7. Rainfall documentation

- Document the measurement period associated with every non-NULL rainfall value.
- Do not assume that each rainfall measurement is daily.
- Use application documentation or notes until a dedicated observation interval field is separately justified.

## 8. Timestamp validation

- Treat GLOB constraints as basic format checks only.
- Strictly validate ISO-8601 text in application code.
- Reject impossible dates and malformed timestamps.

## 9. Post-migration verification

- `PRAGMA integrity_check` must return `ok`.
- `PRAGMA foreign_key_check` must return no rows.
- Foreign-key enforcement must report 1 on the migration connection.
- Version 1 must exist exactly once.
- No later migration version may be present unless independently approved.
- All target tables and indexes must exist with compatible definitions.
- No existing table or column may be dropped or renamed.
- No existing record may have changed except for newly NULL environmental fields on existing observation records.
- If any check fails, reject the migration and roll back or restore the backup.
