# DATABASE_DESIGN.md

> **Reconciliation status:** This document contains a mix of historical design
> decisions and future proposals. The "Existing baseline" and environmental
> observation sections describe implemented behavior. The proposed
> `predictions`, `risk_assessments`, `maintenance_status_history`,
> `schema_migrations`, and proposed indexes have **not** been added to the
> current database unless explicitly described elsewhere as implemented.
> The current database has only `trees`, `observations`, `maintenance`, and
> SQLite's internal `sqlite_sequence` table.

## 1. Existing baseline

The Step 2 audit remains the baseline:

- `trees`: 9 rows
- `observations`: 3 rows
- `maintenance`: 2 rows
- `PRAGMA integrity_check`: `ok`
- `PRAGMA foreign_key_check`: no violations
- No unexpected user-defined tables
- No existing secondary indexes
- No explicit UNIQUE constraints outside primary keys
- Existing maintenance status values in the database: `Completed`
- Application status values: `Pending`, `In Progress`, `Completed`

Existing schema:

- `trees`: integer AUTOINCREMENT primary key and NOT NULL species/location/planting_date/initial_condition fields
- `observations`: integer AUTOINCREMENT primary key, required tree/observation date/health status, optional soil moisture and notes, default watering/damage flags of `0`, foreign key to trees
- `maintenance`: integer AUTOINCREMENT primary key, required tree/task/priority, optional due date/status/notes, default status `Pending`, foreign key to trees

## 2. Final target additions

### Environmental observations

Add only these three nullable columns to `observations`:

| Column | SQLite type | Units | Validation range | NULL meaning |
|---|---|---|---|---|
| `temperature_c` | REAL | Degrees Celsius | -10 to 60 inclusive | Not recorded |
| `rainfall_mm` | REAL | Millimetres | 0 to 500 inclusive | Not recorded |
| `humidity_pct` | REAL | Percent | 0 to 100 inclusive | Not recorded |

- NULL means a missing/unrecorded measurement, not zero.
- A measured zero is valid for rainfall and humidity.
- Existing observation rows receive SQL NULL for all three columns.
- Existing values for soil moisture, watering, damage and notes remain unchanged.
- `watering_done` remains 0/1 and is not inferred from rainfall.
- `damage_observed` remains 0/1 and is not inferred from other fields.

`rainfall_mm` represents rainfall over a documented observation period. The existing database does not store an observation interval or prove that every period is daily. The application must therefore document the measurement period, for example in observation notes or a future, separately justified field. It must not label rainfall as daily unless the observation record or UI explicitly establishes that period.

Validation ranges are database-level guardrails and application UX guidance. Database constraints should reject values outside the stated ranges.

### Predictions

Create `predictions` with:

- `prediction_id INTEGER PRIMARY KEY AUTOINCREMENT`
- `tree_id INTEGER NOT NULL`, foreign key to `trees(tree_id)`
- `image_path TEXT NOT NULL`
- `predicted_class TEXT NOT NULL`, restricted to `Healthy`, `Alternaria`, `Apple-Mosaic`
- `confidence REAL NOT NULL`, restricted to 0.0-1.0
- `model_version TEXT NOT NULL`
- `predicted_at TEXT NOT NULL`

```sql
CREATE TABLE predictions (
    prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tree_id INTEGER NOT NULL,
    image_path TEXT NOT NULL,
    predicted_class TEXT NOT NULL,
    confidence REAL NOT NULL,
    model_version TEXT NOT NULL,
    predicted_at TEXT NOT NULL,
    FOREIGN KEY (tree_id) REFERENCES trees(tree_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CHECK (predicted_class IN ('Healthy', 'Alternaria', 'Apple-Mosaic')),
    CHECK (confidence >= 0.0 AND confidence <= 1.0),
    CHECK (length(trim(image_path)) > 0),
    CHECK (length(trim(model_version)) > 0),
    CHECK (predicted_at GLOB '????-??-??T*Z')
);
```

Confidence is stored numerically from 0.0-1.0. No prediction row is inserted until an actual model prediction occurs.

### Risk assessments

Create `risk_assessments` with:

- `assessment_id INTEGER PRIMARY KEY AUTOINCREMENT`
- `tree_id INTEGER NOT NULL`, foreign key to `trees(tree_id)`
- nullable `score REAL`
- `category TEXT NOT NULL`
- `explanation TEXT NOT NULL`
- `evidence_references TEXT NOT NULL DEFAULT '[]'`
- `assessed_at TEXT NOT NULL`
- `rule_version TEXT NOT NULL`

```sql
CREATE TABLE risk_assessments (
    assessment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tree_id INTEGER NOT NULL,
    score REAL,
    category TEXT NOT NULL,
    explanation TEXT NOT NULL,
    evidence_references TEXT NOT NULL DEFAULT '[]',
    assessed_at TEXT NOT NULL,
    rule_version TEXT NOT NULL,
    FOREIGN KEY (tree_id) REFERENCES trees(tree_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CHECK (score IS NULL OR (score >= 0.0 AND score <= 100.0)),
    CHECK (category IN ('Low', 'Medium', 'High', 'Insufficient data')),
    CHECK ((category = 'Insufficient data' AND score IS NULL)
        OR (category != 'Insufficient data' AND score IS NOT NULL)),
    CHECK (length(trim(explanation)) > 0),
    CHECK (length(trim(rule_version)) > 0),
    CHECK (assessed_at GLOB '????-??-??T*Z')
);
```

- Low/Medium/High require a score from 0-100.
- Insufficient data requires a NULL score and a written explanation of missing evidence.
- `evidence_references` stores a JSON-array text representation, for example `["observation:12","prediction:7"]`.
- Assessment output is preliminary and explainable; it is not a certified arborist diagnosis.

### Maintenance status history

Create `maintenance_status_history`:

```sql
CREATE TABLE maintenance_status_history (
    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id INTEGER NOT NULL,
    old_status TEXT,
    new_status TEXT NOT NULL,
    changed_at TEXT NOT NULL,
    notes TEXT,
    FOREIGN KEY (task_id) REFERENCES maintenance(maintenance_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CHECK (new_status IN ('Pending', 'In Progress', 'Completed')),
    CHECK (old_status IS NULL OR old_status IN (
        'Pending', 'In Progress', 'Completed'
    )),
    CHECK (changed_at GLOB '????-??-??T*Z')
);
```

The constraint exactly matches the status values accepted in app.py: Pending, In Progress and Completed. Existing database rows have Completed but no change-history is invented. Future status updates must update the maintenance row and append history atomically. `old_status` may be NULL only when the prior status is unknown or no prior status is being reconstructed.

### Schema version

Create:

```sql
CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL,
    description TEXT NOT NULL,
    CHECK (version > 0),
    CHECK (length(trim(description)) > 0),
    CHECK (applied_at GLOB '????-??-??T*Z')
);
```

The proposed migration is version 1.

## 3. Timestamp and validation notes

The GLOB expressions in the proposed tables only perform basic text-format checks. They do not guarantee that a value is a valid calendar date or strict ISO-8601 timestamp.

Application code must validate timestamps strictly before insert/update, including:

- Four-digit year, two-digit month and day
- Valid month/day values
- Valid hour, minute and second values
- Explicit UTC or documented timezone representation
- Rejection of impossible dates and malformed text

## 4. Relationships and indexes

Relationships:

- One tree -> many observations
- One tree -> many predictions
- One tree -> many risk assessments
- One tree -> many maintenance tasks
- One maintenance task -> many status-history records

Recommended indexes:

```sql
CREATE INDEX idx_observations_tree_date
ON observations(tree_id, observation_date, observation_id);

CREATE INDEX idx_predictions_tree_date
ON predictions(tree_id, predicted_at, prediction_id);

CREATE INDEX idx_risk_assessments_tree_date
ON risk_assessments(tree_id, assessed_at, assessment_id);

CREATE INDEX idx_maintenance_tree_due_status
ON maintenance(tree_id, due_date, status);

CREATE INDEX idx_maintenance_status_history_task_date
ON maintenance_status_history(task_id, changed_at, history_id);
```

No index is necessary for species, location, confidence or predicted class without an observed query need.

## 5. Foreign-key enforcement

The exact existing implementation location is `get_connection()` in `database.py`:

```python
def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
```

This is proposed only. It must not be implemented during this review step.

## 6. Requirement mapping

- Tree registry: existing `trees` table
- Environmental data: existing observations plus three nullable measurement columns
- Leaf classification: separate `predictions` table
- Explainable risk: separate `risk_assessments` table
- Maintenance: existing `maintenance` plus `maintenance_status_history`
- Dashboard/reporting: existing and history tables using the proposed indexes

## 7. Migration-script reference

The implementation must use Python/SQLite transaction control, schema inspection and explicit precondition validation. SQL alone cannot safely validate every partial-migration state.

The migration connection must enable foreign keys before transaction start:

```python
conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")
if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
    raise RuntimeError("Foreign-key enforcement could not be enabled")
```

Review-only migration pseudocode:

```python
# Review-only pseudocode, not an executable project module.
import sqlite3

DB_PATH = r"C:\Users\nayan\TreeguardAi\treeguard.db"
TARGET_VERSION = 1

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
    raise RuntimeError("Foreign-key enforcement could not be enabled")

try:
    conn.execute("BEGIN IMMEDIATE")

    # 1. Inspect sqlite_schema and reject unknown or partial definitions.
    # 2. Verify baseline tables and required baseline columns.
    # 3. Reject a version greater than or equal to TARGET_VERSION.
    # 4. Reject target objects that exist with conflicting definitions.

    conn.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL,
            description TEXT NOT NULL,
            CHECK (version > 0),
            CHECK (length(trim(description)) > 0),
            CHECK (applied_at GLOB '????-??-??T*Z')
        )
    """)

    observation_columns = {
        row[1]: row
        for row in conn.execute("PRAGMA table_info(observations)")
    }

    if "temperature_c" not in observation_columns:
        conn.execute("""
            ALTER TABLE observations
            ADD COLUMN temperature_c REAL
            CHECK (
                temperature_c IS NULL
                OR (temperature_c >= -10.0 AND temperature_c <= 60.0)
            )
        """)

    if "rainfall_mm" not in observation_columns:
        conn.execute("""
            ALTER TABLE observations
            ADD COLUMN rainfall_mm REAL
            CHECK (
                rainfall_mm IS NULL
                OR (rainfall_mm >= 0.0 AND rainfall_mm <= 500.0)
            )
        """)

    if "humidity_pct" not in observation_columns:
        conn.execute("""
            ALTER TABLE observations
            ADD COLUMN humidity_pct REAL
            CHECK (
                humidity_pct IS NULL
                OR (humidity_pct >= 0.0 AND humidity_pct <= 100.0)
            )
        """)

    conn.execute("""
        CREATE TABLE predictions (
            prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            tree_id INTEGER NOT NULL,
            image_path TEXT NOT NULL,
            predicted_class TEXT NOT NULL,
            confidence REAL NOT NULL,
            model_version TEXT NOT NULL,
            predicted_at TEXT NOT NULL,
            FOREIGN KEY (tree_id) REFERENCES trees(tree_id)
                ON UPDATE RESTRICT ON DELETE RESTRICT,
            CHECK (predicted_class IN ('Healthy', 'Alternaria', 'Apple-Mosaic')),
            CHECK (confidence >= 0.0 AND confidence <= 1.0),
            CHECK (length(trim(image_path)) > 0),
            CHECK (length(trim(model_version)) > 0),
            CHECK (predicted_at GLOB '????-??-??T*Z')
        )
    """)

    conn.execute("""
        CREATE TABLE risk_assessments (
            assessment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            tree_id INTEGER NOT NULL,
            score REAL,
            category TEXT NOT NULL,
            explanation TEXT NOT NULL,
            evidence_references TEXT NOT NULL DEFAULT '[]',
            assessed_at TEXT NOT NULL,
            rule_version TEXT NOT NULL,
            FOREIGN KEY (tree_id) REFERENCES trees(tree_id)
                ON UPDATE RESTRICT ON DELETE RESTRICT,
            CHECK (score IS NULL OR (score >= 0.0 AND score <= 100.0)),
            CHECK (category IN ('Low', 'Medium', 'High', 'Insufficient data')),
            CHECK ((category = 'Insufficient data' AND score IS NULL)
                OR (category != 'Insufficient data' AND score IS NOT NULL)),
            CHECK (length(trim(explanation)) > 0),
            CHECK (length(trim(rule_version)) > 0),
            CHECK (assessed_at GLOB '????-??-??T*Z')
        )
    """)

    conn.execute("""
        CREATE TABLE maintenance_status_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            old_status TEXT,
            new_status TEXT NOT NULL,
            changed_at TEXT NOT NULL,
            notes TEXT,
            FOREIGN KEY (task_id) REFERENCES maintenance(maintenance_id)
                ON UPDATE RESTRICT ON DELETE RESTRICT,
            CHECK (new_status IN ('Pending', 'In Progress', 'Completed')),
            CHECK (old_status IS NULL OR old_status IN (
                'Pending', 'In Progress', 'Completed'
            )),
            CHECK (changed_at GLOB '????-??-??T*Z')
        )
    """)

    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_observations_tree_date
        ON observations(tree_id, observation_date, observation_id)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_predictions_tree_date
        ON predictions(tree_id, predicted_at, prediction_id)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_risk_assessments_tree_date
        ON risk_assessments(tree_id, assessed_at, assessment_id)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_maintenance_tree_due_status
        ON maintenance(tree_id, due_date, status)
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_maintenance_status_history_task_date
        ON maintenance_status_history(task_id, changed_at, history_id)
    """)

    conn.execute("""
        INSERT INTO schema_migrations(version, applied_at, description)
        VALUES (
            1,
            strftime('%Y-%m-%dT%H:%M:%SZ', 'now'),
            'Add environmental fields and prediction, risk, and maintenance-history tables'
        )
    """)

    integrity = conn.execute("PRAGMA integrity_check").fetchall()
    foreign_key_errors = conn.execute("PRAGMA foreign_key_check").fetchall()

    if integrity != [("ok",)] or foreign_key_errors:
        raise RuntimeError("Post-migration integrity validation failed")

    conn.commit()
except Exception:
    conn.rollback()
    raise
finally:
    conn.close()
```

This pseudocode is review-only and must not be run. It does not replace the required explicit checks for existing tables, columns, indexes, incompatible schemas or migration versions. `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS` do not make the complete migration idempotent.
