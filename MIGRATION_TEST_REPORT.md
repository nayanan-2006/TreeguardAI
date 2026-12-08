# MIGRATION_TEST_REPORT.md

## Scope and safety

- Migration utility: `migrate_database.py`
- Original database: `C:\Users\nayan\TreeguardAi\treeguard.db`
- Migration target: test copies only
- Test directory: `C:\Users\nayan\TreeguardAi\.migration-test`
- The original database was never passed to the migration function.

## Original database preservation

| Item | Before | After |
|---|---|---|
| Size | 20480 bytes | 20480 bytes |
| SHA-256 | `c7bf5fd24a6ab44d82205d8cab8ffbde7af5e3b4ffdd743c6a76ac2a7b80b3a9` | `c7bf5fd24a6ab44d82205d8cab8ffbde7af5e3b4ffdd743c6a76ac2a7b80b3a9` |
| Row counts | {'trees': 9, 'observations': 3, 'maintenance': 2} | {'trees': 9, 'observations': 3, 'maintenance': 2} |
| Primary keys | {'trees': [1, 2, 3, 4, 5, 6, 7, 8, 9], 'observations': [1, 2, 3], 'maintenance': [1, 2]} | {'trees': [1, 2, 3, 4, 5, 6, 7, 8, 9], 'observations': [1, 2, 3], 'maintenance': [1, 2]} |
| sqlite_sequence | {'maintenance': 2, 'observations': 3, 'trees': 9} | {'maintenance': 2, 'observations': 3, 'trees': 9} |

Original unchanged:

**PASS**

## Successful migration test

- Test copy: `C:\Users\nayan\TreeguardAi\.migration-test\treeguard-migration-success.db`

| Item | Before | After |
|---|---|---|
| Size | 20480 bytes | 65536 bytes |
| SHA-256 | `c7bf5fd24a6ab44d82205d8cab8ffbde7af5e3b4ffdd743c6a76ac2a7b80b3a9` | `ab707b373f67e736bdf41a68893cec639117cda1c21b6f53b4ad66b6f9e29204` |
| Row counts | {'trees': 9, 'observations': 3, 'maintenance': 2} | {'trees': 9, 'observations': 3, 'maintenance': 2} |
| Primary keys | {'trees': [1, 2, 3, 4, 5, 6, 7, 8, 9], 'observations': [1, 2, 3], 'maintenance': [1, 2]} | {'trees': [1, 2, 3, 4, 5, 6, 7, 8, 9], 'observations': [1, 2, 3], 'maintenance': [1, 2]} |
| sqlite_sequence | {'maintenance': 2, 'observations': 3, 'trees': 9} | {'maintenance': 2, 'observations': 3, 'trees': 9} |

### Post-migration verification

- Foreign-key enforcement: PASS
- `PRAGMA integrity_check`: PASS
- `PRAGMA foreign_key_check`: PASS
- Migration version 1 count: PASS
- Existing primary keys: PASS
- Existing original column values: PASS
- Environmental column definitions: PASS
- Existing environmental values: PASS
- Fabricated maintenance history: PASS
- Valid environmental boundaries: PASS

### Index verification

- `idx_observations_tree_date`: PASS
- `idx_predictions_tree_date`: PASS
- `idx_risk_assessments_tree_date`: PASS
- `idx_maintenance_tree_due_status`: PASS
- `idx_maintenance_status_history_task_date`: PASS

### Constraint rejection tests

- `temperature_below_range`: PASS: CHECK constraint failed: temperature_c IS NULL
                    OR (temperature_c >= -10.0 AND temperature_c <= 60.0)
- `temperature_above_range`: PASS: CHECK constraint failed: temperature_c IS NULL
                    OR (temperature_c >= -10.0 AND temperature_c <= 60.0)
- `rainfall_negative`: PASS: CHECK constraint failed: rainfall_mm IS NULL
                    OR (rainfall_mm >= 0.0 AND rainfall_mm <= 500.0)
- `rainfall_above_range`: PASS: CHECK constraint failed: rainfall_mm IS NULL
                    OR (rainfall_mm >= 0.0 AND rainfall_mm <= 500.0)
- `humidity_above_range`: PASS: CHECK constraint failed: humidity_pct IS NULL
                    OR (humidity_pct >= 0.0 AND humidity_pct <= 100.0)
- `humidity_negative`: PASS: CHECK constraint failed: humidity_pct IS NULL
                    OR (humidity_pct >= 0.0 AND humidity_pct <= 100.0)
- `invalid_confidence`: PASS: CHECK constraint failed: confidence >= 0.0 AND confidence <= 1.0
- `invalid_risk_score`: PASS: CHECK constraint failed: score IS NULL OR (score >= 0.0 AND score <= 100.0)
- `invalid_risk_category`: PASS: CHECK constraint failed: category IN (
                        'Low',
                        'Medium',
                        'High',
                        'Insufficient data'
                    )
- `insufficient_data_with_score`: PASS: CHECK constraint failed: (category = 'Insufficient data' AND score IS NULL)
                    OR
                    (category != 'Insufficient data' AND score IS NOT NULL)
- `invalid_maintenance_status`: PASS: CHECK constraint failed: new_status IN (
                        'Pending',
                        'In Progress',
                        'Completed'
                    )
- `prediction_missing_tree`: PASS: FOREIGN KEY constraint failed
- `risk_missing_tree`: PASS: FOREIGN KEY constraint failed
- `history_missing_task`: PASS: FOREIGN KEY constraint failed

## Negative and repeat-execution tests

- Repeat migration: PASS: Migration version 1 has already been applied exactly once
- Deliberately invalid migration state: PASS: Invalid migration state: incompatible schema_migrations.applied_at
- Incompatible target table: PASS: Partially migrated state: target table(s) exist without schema_migrations: predictions
- Incompatible target index: PASS: Unexpected secondary index exists on baseline table observations

### Forced-failure rollback verification

- `forced_failure`: PASS: forced failure raised DatabaseError
- `original_tables`: PASS
- `original_columns`: PASS
- `original_rows`: PASS
- `primary_keys`: PASS
- `sqlite_sequence`: PASS
- `target_tables_absent`: PASS
- `environmental_columns_absent`: PASS
- `migration_indexes_absent`: PASS
- `integrity_check`: PASS
- `foreign_key_check`: PASS

## Test copies

- `C:\Users\nayan\TreeguardAi\.migration-test\treeguard-migration-success.db`
- `C:\Users\nayan\TreeguardAi\.migration-test\treeguard-incompatible-table.db`
- `C:\Users\nayan\TreeguardAi\.migration-test\treeguard-incompatible-index.db`
- `C:\Users\nayan\TreeguardAi\.migration-test\treeguard-invalid-state.db`
- `C:\Users\nayan\TreeguardAi\.migration-test\treeguard-rollback-test.db`

## Limitations

- This test suite does not execute migration against the original database.
- Strict ISO-8601 application validation remains outside SQLite GLOB checks.
- A real TensorFlow or application test was not part of this database migration test.
- Database backup restoration was not triggered because no original database modification occurred.

## Overall result

**PASS**
