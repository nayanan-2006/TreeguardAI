# Environmental Database Migration Report

## Scope and method

- The original `treeguard.db` was migrated only after its baseline checks and the separate backup checks passed.
- The broader `migrate_database.py` version 1 migration was not run because it creates unrelated tables and indexes. The tested three-column migration statements and validation logic from `run_environmental_migration_test.py` were applied transactionally.
- `database.py`, `app.py`, the migration utility, the model, datasets, and copy-only test artifacts were not modified.
- Backup was not used as a migration target or modified after creation. No automatic restore was performed.

## Pre-migration checks

- Original SHA-256 before: `C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9`
- Expected SHA-256: `C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9`
- Original hash matched expected: **True**
- Table names: `["maintenance", "observations", "sqlite_sequence", "trees"]`
- Row counts: `{"maintenance": 2, "observations": 3, "trees": 9}`
- Original `PRAGMA integrity_check`: `ok`
- Original `PRAGMA foreign_key_check`: `[]`

### Complete schema before migration

```json
[
  [
    "table",
    "maintenance",
    "maintenance",
    "CREATE TABLE maintenance (\n            maintenance_id INTEGER PRIMARY KEY AUTOINCREMENT,\n            tree_id INTEGER NOT NULL,\n            task TEXT NOT NULL,\n            priority TEXT NOT NULL,\n            due_date TEXT,\n            status TEXT DEFAULT 'Pending',\n            notes TEXT,\n            FOREIGN KEY (tree_id) REFERENCES trees(tree_id)\n        )"
  ],
  [
    "table",
    "observations",
    "observations",
    "CREATE TABLE observations (\n            observation_id INTEGER PRIMARY KEY AUTOINCREMENT,\n            tree_id INTEGER NOT NULL,\n            observation_date TEXT NOT NULL,\n            health_status TEXT NOT NULL,\n            soil_moisture TEXT,\n            watering_done INTEGER DEFAULT 0,\n            damage_observed INTEGER DEFAULT 0,\n            notes TEXT,\n            FOREIGN KEY (tree_id) REFERENCES trees(tree_id)\n        )"
  ],
  [
    "table",
    "sqlite_sequence",
    "sqlite_sequence",
    "CREATE TABLE sqlite_sequence(name,seq)"
  ],
  [
    "table",
    "trees",
    "trees",
    "CREATE TABLE trees (\n            tree_id INTEGER PRIMARY KEY AUTOINCREMENT,\n            species TEXT NOT NULL,\n            location TEXT NOT NULL,\n            planting_date TEXT NOT NULL,\n            initial_condition TEXT NOT NULL,\n            notes TEXT\n        )"
  ]
]
```

## Backup verification

- Path: `treeguard_pre_environmental_migration_backup.db`
- Backup SHA-256: `C9828AEBCBFBC7A6AD78728B9DEF24938698DE55F743F3EEFB3144F6B3894589`
- Backup byte hash recorded again after migration: `C9828AEBCBFBC7A6AD78728B9DEF24938698DE55F743F3EEFB3144F6B3894589`
- Backup remained unchanged: **True**
- Backup read-only schema/index/count/full-record snapshot equaled the original baseline: **True**
- Backup integrity: `ok`
- Backup foreign-key check: `[]`
- Backup verification completed before original migration: **True**

## Migration operation

- Exact transactional operations applied (existing validation CHECK ranges retained from the tested migration):

```sql
BEGIN IMMEDIATE;
ALTER TABLE observations ADD COLUMN temperature_c REAL CHECK (temperature_c IS NULL OR (temperature_c >= -10.0 AND temperature_c <= 60.0));
ALTER TABLE observations ADD COLUMN humidity_pct REAL CHECK (humidity_pct IS NULL OR (humidity_pct >= 0.0 AND humidity_pct <= 100.0));
ALTER TABLE observations ADD COLUMN rainfall_mm REAL CHECK (rainfall_mm IS NULL OR (rainfall_mm >= 0.0 AND rainfall_mm <= 500.0));
COMMIT;
```

- Migration status: `APPLIED`
- New columns exactly the requested three, nullable REAL, without defaults: **True**
- Existing records preserved (excluding only the newly added fields): **True**
- Historical environmental values all NULL: **True**
- Existing indexes and foreign keys preserved: **True**
- Table names and original counts preserved: **True**
- Original SHA-256 after migration: `6BAA10E0C1A06872816CECC0EF432267137E2F93DE5AC88D441B349B066783D7`
- Post-migration `PRAGMA integrity_check`: `ok`
- Post-migration `PRAGMA foreign_key_check`: `[]`

### Complete schema after migration

```json
[
  [
    "table",
    "maintenance",
    "maintenance",
    "CREATE TABLE maintenance (\n            maintenance_id INTEGER PRIMARY KEY AUTOINCREMENT,\n            tree_id INTEGER NOT NULL,\n            task TEXT NOT NULL,\n            priority TEXT NOT NULL,\n            due_date TEXT,\n            status TEXT DEFAULT 'Pending',\n            notes TEXT,\n            FOREIGN KEY (tree_id) REFERENCES trees(tree_id)\n        )"
  ],
  [
    "table",
    "observations",
    "observations",
    "CREATE TABLE observations (\n            observation_id INTEGER PRIMARY KEY AUTOINCREMENT,\n            tree_id INTEGER NOT NULL,\n            observation_date TEXT NOT NULL,\n            health_status TEXT NOT NULL,\n            soil_moisture TEXT,\n            watering_done INTEGER DEFAULT 0,\n            damage_observed INTEGER DEFAULT 0,\n            notes TEXT, temperature_c REAL\n        CHECK (\n            temperature_c IS NULL\n            OR (temperature_c >= -10.0 AND temperature_c <= 60.0)\n        ), humidity_pct REAL\n        CHECK (\n            humidity_pct IS NULL\n            OR (humidity_pct >= 0.0 AND humidity_pct <= 100.0)\n        ), rainfall_mm REAL\n        CHECK (\n            rainfall_mm IS NULL\n            OR (rainfall_mm >= 0.0 AND rainfall_mm <= 500.0)\n        ),\n            FOREIGN KEY (tree_id) REFERENCES trees(tree_id)\n        )"
  ],
  [
    "table",
    "sqlite_sequence",
    "sqlite_sequence",
    "CREATE TABLE sqlite_sequence(name,seq)"
  ],
  [
    "table",
    "trees",
    "trees",
    "CREATE TABLE trees (\n            tree_id INTEGER PRIMARY KEY AUTOINCREMENT,\n            species TEXT NOT NULL,\n            location TEXT NOT NULL,\n            planting_date TEXT NOT NULL,\n            initial_condition TEXT NOT NULL,\n            notes TEXT\n        )"
  ]
]
```

## Errors and outcome

- Errors/warnings: None.
- Failure handling: no automatic restore or repair was performed.

**PASS**

**This task stopped after migration and verification; no environmental UI or risk assessment was added.**
