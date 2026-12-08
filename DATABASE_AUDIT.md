# DATABASE_AUDIT.md

## 1. Database file information
- Project: TreeGuard AI
- Declared filename: `treeguard.db` (`DB_NAME` in `database.py`)
- Connection: `sqlite3.connect(DB_NAME)`
- Resolved absolute path used: `C:\Users\nayan\TreeguardAi\treeguard.db`
- File exists: Yes
- Size: 20,480 bytes
- Last modified: 2026-10-30 11:03:30 +05:30
- SHA-256 before audit: `C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9`
- SHA-256 after audit: same as before
- Access mode: SQLite URI `mode=ro`; no application initialization or migration function was executed.

## 2. Existing tables
User-defined tables:
- `maintenance` — 2 rows
- `observations` — 3 rows
- `trees` — 9 rows

No unexpected user-defined tables exist. `sqlite_sequence` is an internal SQLite table created by AUTOINCREMENT and contains:
- `maintenance = 2`
- `observations = 3`
- `trees = 9`

## 3. Complete schema

### maintenance
Original CREATE TABLE statement:
```sql
CREATE TABLE maintenance (
    maintenance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tree_id INTEGER NOT NULL,
    task TEXT NOT NULL,
    priority TEXT NOT NULL,
    due_date TEXT,
    status TEXT DEFAULT 'Pending',
    notes TEXT,
    FOREIGN KEY (tree_id) REFERENCES trees(tree_id)
)
```
| Column | Type | PK | NOT NULL | Default | Notes |
|---|---|---:|---:|---|---|
| maintenance_id | INTEGER | Yes | No | None | AUTOINCREMENT primary key |
| tree_id | INTEGER | No | Yes | None | Foreign key to `trees.tree_id` |
| task | TEXT | No | Yes | None | |
| priority | TEXT | No | Yes | None | |
| due_date | TEXT | No | No | None | |
| status | TEXT | No | No | `'Pending'` | |
| notes | TEXT | No | No | None | |

### observations
```sql
CREATE TABLE observations (
    observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tree_id INTEGER NOT NULL,
    observation_date TEXT NOT NULL,
    health_status TEXT NOT NULL,
    soil_moisture TEXT,
    watering_done INTEGER DEFAULT 0,
    damage_observed INTEGER DEFAULT 0,
    notes TEXT,
    FOREIGN KEY (tree_id) REFERENCES trees(tree_id)
)
```
| Column | Type | PK | NOT NULL | Default | Notes |
|---|---|---:|---:|---|---|
| observation_id | INTEGER | Yes | No | None | AUTOINCREMENT primary key |
| tree_id | INTEGER | No | Yes | None | Foreign key to `trees.tree_id` |
| observation_date | TEXT | No | Yes | None | |
| health_status | TEXT | No | Yes | None | |
| soil_moisture | TEXT | No | No | None | |
| watering_done | INTEGER | No | No | `0` | |
| damage_observed | INTEGER | No | No | `0` | |
| notes | TEXT | No | No | None | |

### trees
```sql
CREATE TABLE trees (
    tree_id INTEGER PRIMARY KEY AUTOINCREMENT,
    species TEXT NOT NULL,
    location TEXT NOT NULL,
    planting_date TEXT NOT NULL,
    initial_condition TEXT NOT NULL,
    notes TEXT
)
```
| Column | Type | PK | NOT NULL | Default | Notes |
|---|---|---:|---:|---|---|
| tree_id | INTEGER | Yes | No | None | AUTOINCREMENT primary key |
| species | TEXT | No | Yes | None | |
| location | TEXT | No | Yes | None | |
| planting_date | TEXT | No | Yes | None | |
| initial_condition | TEXT | No | Yes | None | |
| notes | TEXT | No | No | None | |

## 4. Primary keys, foreign keys, constraints, and indexes
- Primary keys: `maintenance_id`, `observation_id`, `tree_id`, each as `INTEGER PRIMARY KEY AUTOINCREMENT`.
- `observations.tree_id -> trees.tree_id`, `NO ACTION`, `NO ACTION`, match `NONE`.
- `maintenance.tree_id -> trees.tree_id`, `NO ACTION`, `NO ACTION`, match `NONE`.
- No explicit UNIQUE constraints were declared.
- No explicit secondary indexes exist.
- The three integer primary keys are the only key/index mechanisms visible through `PRAGMA index_list`.
- SQLite foreign-key enforcement was **disabled** on the audit connection (`PRAGMA foreign_keys = 0`). This is connection-local and does not itself prove that it is disabled in every application connection.

## 5. Exact row counts and samples

### maintenance — 2 rows
| maintenance_id | tree_id | task | priority | due_date | status | notes |
|---:|---:|---|---|---|---|---|
| 1 | 1 | Inspect tree | High | 2026-10-29 | Completed | *(empty string)* |
| 2 | 7 | Inspect tree | High | 2026-10-30 | Completed | check the severity of tree disease |

### observations — 3 rows
| observation_id | tree_id | observation_date | health_status | soil_moisture | watering_done | damage_observed | notes |
|---:|---:|---|---|---|---:|---:|---|
| 1 | 1 | 2026-10-30 | Healthy | Adequate | 1 | 0 | leaves and soil were dry |
| 2 | 7 | 2026-10-30 | Critical | Dry | 0 | 1 | Pest infection |
| 3 | 1 | 2026-10-30 | Poor | Adequate | 0 | 1 | tree disease is found |

### trees — 9 rows
| tree_id | species | location | planting_date | initial_condition | notes |
|---:|---|---|---|---|---|
| 1 | A | BMSCE,PJ block | 2026-10-29 | Poor | Critical health, dry soil, visible damage. |
| 2 | B | BMSCE,PG block | 2026-10-29 | Fair | Fair health, adequate soil moisture, no damage. |
| 3 | B | BMSCE,PG block | 2026-10-29 | Fair | Fair health, adequate soil moisture, no damage. |
| 4 | C | BMSCE,APS block | 2026-10-29 | Healthy | Healthy, adequate soil moisture, no damage. |
| 5 | Neem | Doddabasavanna temple | 2026-10-30 | Poor | dry, pest infection |

The remaining 4 tree rows were not shown because the sample limit is 5 records per table.

## 6. NULL and duplicate findings
- No NULL values exist in any column across the three tables.
- No duplicate primary-key values exist.
- No explicit UNIQUE columns exist, and no duplicate-value finding is applicable to intended unique fields.
- Repeated values occur where they are operationally expected or currently present, including repeated species/location/status/task/date values. These are not uniqueness violations.

## 7. Integrity check results
- `PRAGMA integrity_check`: `ok`
- `PRAGMA foreign_key_check`: no violations
- No records reference nonexistent parent records.
- Existing data must be preserved; the database contains 9 trees, 3 observations, and 2 maintenance records.

## 8. Comparison against project requirements

### Trees
- Supported: unique tree ID, species, location, planting date, initial condition, and notes.
- Partially supported: uniqueness is ensured for `tree_id` by the primary key, but no extra identity constraint is required for the other fields.

### Observations
- Supported: observation ID, tree ID, observation date, health status, soil moisture, watering information, visible damage, and notes.
- Missing: temperature, rainfall, and humidity columns.
- `watering_done` and `damage_observed` provide suitable integer Boolean-style fields.

### Maintenance
- Fully supported: maintenance ID, tree ID, task, priority, due date, status, and notes.

## 9. Potential database design problems
- Foreign-key enforcement is not enabled by default on the existing SQLite connection configuration; application code should enable it on each connection before writes.
- Dates are stored as TEXT rather than SQLite date values or a constrained ISO-8601 format.
- No CHECK constraints validate allowed health, soil, priority, or status values.
- No secondary indexes exist on `observations.tree_id`, `observations.observation_date`, or `maintenance.tree_id/due_date/status`.
- The observations table omits temperature, rainfall, and humidity.
- No explicit UNIQUE constraints exist outside primary keys, which is reasonable if species and locations are expected to repeat.
- Empty strings and NULLs are semantically ambiguous for optional fields such as `notes`.

## 10. Recommendations for the next step
- Preserve the existing database and all 14 existing data rows.
- Do not add duplicate fields that represent data already covered by `watering_done` or `damage_observed`.
- Before schema changes, decide whether temperature/rainfall/humidity are required for the next implementation module.
- If foreign-key enforcement is required, enable `PRAGMA foreign_keys = ON` on every SQLite connection opened for application use.
- Use a controlled migration with a backup if columns or constraints are added later.
- Keep the existing AUTOINCREMENT primary keys.

## 11. Preservation confirmation
The original database remained completely untouched. The read-only audit did not execute initialization, writes, migrations, VACUUM, or schema changes. Before and after SHA-256 values were identical, and the file size and modified timestamp were unchanged.
