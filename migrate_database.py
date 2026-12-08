import argparse
import hashlib
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
ORIGINAL_DB = PROJECT_ROOT / "treeguard.db"
TEST_DIRECTORY = PROJECT_ROOT / ".migration-test"
TARGET_VERSION = 1


class MigrationError(RuntimeError):
    pass


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def connect_migration_copy(path):
    resolved = path.resolve()
    if resolved == ORIGINAL_DB.resolve():
        raise MigrationError("Refusing to open the original database.")

    if not resolved.exists():
        raise MigrationError("Migration target does not exist: " + str(resolved))

    connection = sqlite3.connect(str(resolved))
    connection.execute("PRAGMA foreign_keys = ON")
    if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        connection.close()
        raise MigrationError("Could not enable foreign-key enforcement.")
    return connection


def table_names(connection):
    return {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
    }


def column_map(connection, table):
    return {
        row[1]: {
            "cid": row[0],
            "name": row[1],
            "type": row[2].upper(),
            "notnull": bool(row[3]),
            "default": row[4],
            "pk": row[5],
        }
        for row in connection.execute(
            "PRAGMA table_xinfo(" + quote_identifier(table) + ")"
        )
    }


def quote_identifier(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def validate_baseline(connection):
    tables = table_names(connection)
    allowed_baseline = {"trees", "observations", "maintenance"}
    unexpected = tables - allowed_baseline
    if unexpected:
        raise MigrationError(
            "Unexpected baseline user table(s): " + ", ".join(sorted(unexpected))
        )
    missing = allowed_baseline - tables
    if missing:
        raise MigrationError(
            "Missing required baseline table(s): " + ", ".join(sorted(missing))
        )

    expected_columns = {
        "trees": {
            "tree_id": ("INTEGER", False, None, 1),
            "species": ("TEXT", True, None, 0),
            "location": ("TEXT", True, None, 0),
            "planting_date": ("TEXT", True, None, 0),
            "initial_condition": ("TEXT", True, None, 0),
            "notes": ("TEXT", False, None, 0),
        },
        "observations": {
            "observation_id": ("INTEGER", False, None, 1),
            "tree_id": ("INTEGER", True, None, 0),
            "observation_date": ("TEXT", True, None, 0),
            "health_status": ("TEXT", True, None, 0),
            "soil_moisture": ("TEXT", False, None, 0),
            "watering_done": ("INTEGER", False, "0", 0),
            "damage_observed": ("INTEGER", False, "0", 0),
            "notes": ("TEXT", False, None, 0),
        },
        "maintenance": {
            "maintenance_id": ("INTEGER", False, None, 1),
            "tree_id": ("INTEGER", True, None, 0),
            "task": ("TEXT", True, None, 0),
            "priority": ("TEXT", True, None, 0),
            "due_date": ("TEXT", False, None, 0),
            "status": ("TEXT", False, "'Pending'", 0),
            "notes": ("TEXT", False, None, 0),
        },
    }

    for table, required in expected_columns.items():
        actual = column_map(connection, table)
        if set(actual) != set(required):
            raise MigrationError(
                "Incompatible or partially migrated columns in "
                + table
                + "; found "
                + ", ".join(sorted(actual))
                + "; expected "
                + ", ".join(sorted(required))
            )
        for name, (declared_type, notnull, default, pk) in required.items():
            found = actual[name]
            if (
                found["type"] != declared_type
                or found["notnull"] != notnull
                or found["default"] != default
                or found["pk"] != pk
            ):
                raise MigrationError(
                    "Incompatible baseline column "
                    + table
                    + "."
                    + name
                )

    for table in ("observations", "maintenance"):
        foreign_keys = [
            (
                row[2],
                row[3],
                row[4],
                row[5],
                row[6],
            )
            for row in connection.execute(
                "PRAGMA foreign_key_list("
                + quote_identifier(table)
                + ")"
            )
        ]
        if foreign_keys != [("trees", "tree_id", "tree_id", "NO ACTION", "NO ACTION")]:
            raise MigrationError(
                "Incompatible foreign key in baseline table " + table
            )

    for table in ("trees", "observations", "maintenance"):
        index_rows = list(
            connection.execute(
                "PRAGMA index_list(" + quote_identifier(table) + ")"
            )
        )
        if index_rows:
            raise MigrationError(
                "Unexpected secondary index exists on baseline table " + table
            )

    integrity = connection.execute("PRAGMA integrity_check").fetchall()
    if integrity != [("ok",)]:
        raise MigrationError("Baseline integrity_check failed.")

    foreign_key_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
    if foreign_key_errors:
        raise MigrationError("Baseline foreign_key_check failed.")


def validate_migration_state(connection):
    tables = table_names(connection)

    if "schema_migrations" not in tables:
        target = {
            "predictions",
            "risk_assessments",
            "maintenance_status_history",
        }
        present = target & tables
        if present:
            raise MigrationError(
                "Partially migrated state: target table(s) exist without "
                "schema_migrations: "
                + ", ".join(sorted(present))
            )
        return

    migration_columns = column_map(connection, "schema_migrations")
    expected = {
        "version": ("INTEGER", False, None, 1),
        "applied_at": ("TEXT", True, None, 0),
        "description": ("TEXT", True, None, 0),
    }
    if set(migration_columns) != set(expected):
        raise MigrationError(
            "Invalid migration state: schema_migrations has incompatible columns"
        )
    for name, (declared_type, notnull, default, pk) in expected.items():
        found = migration_columns[name]
        if (
            found["type"] != declared_type
            or found["notnull"] != notnull
            or found["default"] != default
            or found["pk"] != pk
        ):
            raise MigrationError(
                "Invalid migration state: incompatible schema_migrations."
                + name
            )

    versions = [
        row[0]
        for row in connection.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        )
    ]
    if TARGET_VERSION in versions:
        raise MigrationError(
            "Migration version 1 has already been applied exactly once"
            if versions.count(TARGET_VERSION) == 1
            else "Invalid migration state: migration version 1 is duplicated"
        )
    if versions:
        raise MigrationError(
            "Invalid migration state: unsupported schema version(s): "
            + ", ".join(str(version) for version in versions)
        )
    raise MigrationError(
        "Invalid migration state: schema_migrations exists but version 1 "
        "is not recorded"
    )


def validate_index(connection, name, table, expected_columns):
    row = connection.execute(
        "SELECT name, tbl_name, sql FROM sqlite_master "
        "WHERE type = 'index' AND name = ?",
        (name,),
    ).fetchone()
    if row is None:
        raise MigrationError("Missing required index " + name)
    if row[1] != table:
        raise MigrationError("Index " + name + " belongs to the wrong table")

    index_list = list(
        connection.execute(
            "PRAGMA index_list(" + quote_identifier(table) + ")"
        )
    )
    matching = [item for item in index_list if item[1] == name]
    if len(matching) != 1:
        raise MigrationError("Index " + name + " is missing or duplicated")
    if matching[0][2] != 0:
        raise MigrationError("Index " + name + " must not be UNIQUE")

    columns = [
        item[2]
        for item in connection.execute(
            "PRAGMA index_info(" + quote_identifier(name) + ")"
        )
    ]
    if columns != expected_columns:
        raise MigrationError(
            "Incompatible index "
            + name
            + ": expected "
            + ", ".join(expected_columns)
        )


def validate_target_table(connection, table, required_columns):
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    if row is None:
        raise MigrationError("Missing required target table " + table)

    actual = column_map(connection, table)
    if set(actual) != set(required_columns):
        raise MigrationError("Incompatible target table " + table)


def migrate_database(database_path, authorizer=None):
    target = Path(database_path).resolve()
    connection = connect_migration_copy(target)

    if authorizer is not None:
        connection.set_authorizer(authorizer)

    try:
        validate_migration_state(connection)
        validate_baseline(connection)

        connection.execute("BEGIN IMMEDIATE")

        validate_migration_state(connection)
        validate_baseline(connection)

        connection.execute(
            """
            CREATE TABLE schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL,
                description TEXT NOT NULL,
                CHECK (version > 0),
                CHECK (length(trim(description)) > 0),
                CHECK (applied_at GLOB '????-??-??T*Z')
            )
            """
        )

        observations = column_map(connection, "observations")
        for name, sql in (
            (
                "temperature_c",
                """
                ALTER TABLE observations
                ADD COLUMN temperature_c REAL
                CHECK (
                    temperature_c IS NULL
                    OR (temperature_c >= -10.0 AND temperature_c <= 60.0)
                )
                """,
            ),
            (
                "rainfall_mm",
                """
                ALTER TABLE observations
                ADD COLUMN rainfall_mm REAL
                CHECK (
                    rainfall_mm IS NULL
                    OR (rainfall_mm >= 0.0 AND rainfall_mm <= 500.0)
                )
                """,
            ),
            (
                "humidity_pct",
                """
                ALTER TABLE observations
                ADD COLUMN humidity_pct REAL
                CHECK (
                    humidity_pct IS NULL
                    OR (humidity_pct >= 0.0 AND humidity_pct <= 100.0)
                )
                """,
            ),
        ):
            if name not in observations:
                connection.execute(sql)

        connection.execute(
            """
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
                CHECK (
                    predicted_class IN (
                        'Healthy',
                        'Alternaria',
                        'Apple-Mosaic'
                    )
                ),
                CHECK (confidence >= 0.0 AND confidence <= 1.0),
                CHECK (length(trim(image_path)) > 0),
                CHECK (length(trim(model_version)) > 0),
                CHECK (predicted_at GLOB '????-??-??T*Z')
            )
            """
        )

        connection.execute(
            """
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
                CHECK (
                    category IN (
                        'Low',
                        'Medium',
                        'High',
                        'Insufficient data'
                    )
                ),
                CHECK (
                    (category = 'Insufficient data' AND score IS NULL)
                    OR
                    (category != 'Insufficient data' AND score IS NOT NULL)
                ),
                CHECK (length(trim(explanation)) > 0),
                CHECK (length(trim(rule_version)) > 0),
                CHECK (assessed_at GLOB '????-??-??T*Z')
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE maintenance_status_history (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                old_status TEXT,
                new_status TEXT NOT NULL,
                changed_at TEXT NOT NULL,
                notes TEXT,
                FOREIGN KEY (task_id) REFERENCES maintenance(maintenance_id)
                    ON UPDATE RESTRICT ON DELETE RESTRICT,
                CHECK (
                    new_status IN (
                        'Pending',
                        'In Progress',
                        'Completed'
                    )
                ),
                CHECK (
                    old_status IS NULL
                    OR old_status IN (
                        'Pending',
                        'In Progress',
                        'Completed'
                    )
                ),
                CHECK (changed_at GLOB '????-??-??T*Z')
            )
            """
        )

        index_statements = (
            (
                "idx_observations_tree_date",
                "observations",
                ["tree_id", "observation_date", "observation_id"],
                """
                CREATE INDEX idx_observations_tree_date
                ON observations(tree_id, observation_date, observation_id)
                """,
            ),
            (
                "idx_predictions_tree_date",
                "predictions",
                ["tree_id", "predicted_at", "prediction_id"],
                """
                CREATE INDEX idx_predictions_tree_date
                ON predictions(tree_id, predicted_at, prediction_id)
                """,
            ),
            (
                "idx_risk_assessments_tree_date",
                "risk_assessments",
                ["tree_id", "assessed_at", "assessment_id"],
                """
                CREATE INDEX idx_risk_assessments_tree_date
                ON risk_assessments(tree_id, assessed_at, assessment_id)
                """,
            ),
            (
                "idx_maintenance_tree_due_status",
                "maintenance",
                ["tree_id", "due_date", "status"],
                """
                CREATE INDEX idx_maintenance_tree_due_status
                ON maintenance(tree_id, due_date, status)
                """,
            ),
            (
                "idx_maintenance_status_history_task_date",
                "maintenance_status_history",
                ["task_id", "changed_at", "history_id"],
                """
                CREATE INDEX idx_maintenance_status_history_task_date
                ON maintenance_status_history(
                    task_id,
                    changed_at,
                    history_id
                )
                """,
            ),
        )

        for name, table, columns, statement in index_statements:
            existing = connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'index' AND name = ?",
                (name,),
            ).fetchone()
            if existing is not None:
                validate_index(connection, name, table, columns)
            else:
                connection.execute(statement)

        connection.execute(
            """
            INSERT INTO schema_migrations(version, applied_at, description)
            VALUES (?, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'), ?)
            """,
            (
                TARGET_VERSION,
                "Add environmental fields and prediction, "
                "risk, and maintenance-history tables",
            ),
        )

        validate_target_table(
            connection,
            "predictions",
            {
                "prediction_id",
                "tree_id",
                "image_path",
                "predicted_class",
                "confidence",
                "model_version",
                "predicted_at",
            },
        )
        validate_target_table(
            connection,
            "risk_assessments",
            {
                "assessment_id",
                "tree_id",
                "score",
                "category",
                "explanation",
                "evidence_references",
                "assessed_at",
                "rule_version",
            },
        )
        validate_target_table(
            connection,
            "maintenance_status_history",
            {
                "history_id",
                "task_id",
                "old_status",
                "new_status",
                "changed_at",
                "notes",
            },
        )

        for name, table, columns, _ in index_statements:
            validate_index(connection, name, table, columns)

        if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise MigrationError("Post-migration integrity_check failed.")
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise MigrationError("Post-migration foreign_key_check failed.")
        if connection.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE version = 1"
        ).fetchone()[0] != 1:
            raise MigrationError("Migration version 1 was not recorded exactly once.")

        connection.commit()
        return str(target)
    except Exception:
        if connection.in_transaction:
            connection.rollback()
        raise
    finally:
        connection.close()


def database_snapshot(path):
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    result = {
        "size_bytes": path.stat().st_size,
        "sha256": sha256(path),
        "row_counts": {},
        "primary_keys": {},
        "original_rows": {},
        "sqlite_sequence": {},
    }

    for table in ("trees", "observations", "maintenance"):
        result["row_counts"][table] = connection.execute(
            "SELECT COUNT(*) FROM " + quote_identifier(table)
        ).fetchone()[0]
        primary = {
            "trees": "tree_id",
            "observations": "observation_id",
            "maintenance": "maintenance_id",
        }[table]
        rows = [
            dict(row)
            for row in connection.execute(
                "SELECT * FROM "
                + quote_identifier(table)
                + " ORDER BY "
                + quote_identifier(primary)
            )
        ]
        result["primary_keys"][table] = [row[primary] for row in rows]
        result["original_rows"][table] = rows

    if connection.execute(
        "SELECT COUNT(*) FROM sqlite_master "
        "WHERE type='table' AND name='sqlite_sequence'"
    ).fetchone()[0]:
        result["sqlite_sequence"] = dict(
            connection.execute(
                "SELECT name, seq FROM sqlite_sequence ORDER BY name"
            ).fetchall()
        )

    connection.close()
    return result


def expect_integrity_error(connection, sql, parameters, expected_fragment):
    try:
        connection.execute("SAVEPOINT constraint_test")
        connection.execute(sql, parameters)
        connection.execute("ROLLBACK TO constraint_test")
        connection.execute("RELEASE constraint_test")
        return "FAIL: statement unexpectedly succeeded"
    except sqlite3.IntegrityError as exc:
        connection.execute("ROLLBACK TO constraint_test")
        connection.execute("RELEASE constraint_test")
        message = str(exc)
        if expected_fragment.lower() in message.lower():
            return "PASS: " + message
        return "FAIL: unexpected rejection reason: " + message


def run_test_suite():
    if not ORIGINAL_DB.exists():
        raise MigrationError("Original database not found: " + str(ORIGINAL_DB))

    TEST_DIRECTORY.mkdir(exist_ok=True)
    success_copy = TEST_DIRECTORY / "treeguard-migration-success.db"
    incompat_table_copy = TEST_DIRECTORY / "treeguard-incompatible-table.db"
    incompat_index_copy = TEST_DIRECTORY / "treeguard-incompatible-index.db"
    invalid_state_copy = TEST_DIRECTORY / "treeguard-invalid-state.db"
    rollback_copy = TEST_DIRECTORY / "treeguard-rollback-test.db"

    original_before = database_snapshot(ORIGINAL_DB)
    original_hash_before = sha256(ORIGINAL_DB)

    shutil.copy2(ORIGINAL_DB, success_copy)
    success_before = database_snapshot(success_copy)

    migrate_database(success_copy)
    success_after = database_snapshot(success_copy)

    connection = connect_migration_copy(success_copy)
    success_results = {}
    try:
        if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            success_results["integrity_check"] = "FAIL"
        else:
            success_results["integrity_check"] = "PASS"
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            success_results["foreign_key_check"] = "FAIL"
        else:
            success_results["foreign_key_check"] = "PASS"

        observations = column_map(connection, "observations")
        success_results["environmental_columns"] = "PASS"
        for name in ("temperature_c", "rainfall_mm", "humidity_pct"):
            if name not in observations or observations[name]["notnull"]:
                success_results["environmental_columns"] = (
                    "FAIL: " + name + " is missing or NOT NULL"
                )

        if connection.execute(
            "SELECT COUNT(*) FROM schema_migrations WHERE version = 1"
        ).fetchone()[0] != 1:
            success_results["migration_version"] = "FAIL"
        else:
            success_results["migration_version"] = "PASS"

        if connection.execute(
            "SELECT COUNT(*) FROM maintenance_status_history"
        ).fetchone()[0] != 0:
            success_results["maintenance_history"] = "FAIL"
        else:
            success_results["maintenance_history"] = "PASS"

        connection.row_factory = sqlite3.Row
        row_preservation_result = "PASS"
        for table in ("trees", "observations", "maintenance"):
            before_rows = {
                tuple(sorted(row.items()))
                for row in success_before["original_rows"][table]
            }
            after_rows = []
            primary = {
                "trees": "tree_id",
                "observations": "observation_id",
                "maintenance": "maintenance_id",
            }[table]
            for row in connection.execute(
                "SELECT * FROM "
                + quote_identifier(table)
                + " ORDER BY "
                + quote_identifier(primary)
            ):
                normalized = dict(row)
                if table == "observations":
                    normalized.pop("temperature_c", None)
                    normalized.pop("rainfall_mm", None)
                    normalized.pop("humidity_pct", None)
                after_rows.append(tuple(sorted(normalized.items())))
            if set(after_rows) != before_rows:
                row_preservation_result = "FAIL: " + table + " original values changed"
                break

        existing_observation_columns = {
            "observation_id",
            "tree_id",
            "observation_date",
            "health_status",
            "soil_moisture",
            "watering_done",
            "damage_observed",
            "notes",
        }
        success_results["environmental_values"] = "PASS"
        for row in connection.execute(
            "SELECT * FROM observations ORDER BY observation_id"
        ):
            for name in ("temperature_c", "rainfall_mm", "humidity_pct"):
                if row[name] is not None:
                    success_results["environmental_values"] = (
                        "FAIL: existing environmental value was not NULL"
                    )

        constraint_results = {}
        constraint_results["temperature_below_range"] = expect_integrity_error(
            connection,
            "UPDATE observations SET temperature_c = ? "
            "WHERE observation_id = (SELECT MIN(observation_id) FROM observations)",
            (-11,),
            "temperature_c",
        )
        constraint_results["temperature_above_range"] = expect_integrity_error(
            connection,
            "UPDATE observations SET temperature_c = ? "
            "WHERE observation_id = (SELECT MIN(observation_id) FROM observations)",
            (61,),
            "temperature_c",
        )
        constraint_results["rainfall_negative"] = expect_integrity_error(
            connection,
            "UPDATE observations SET rainfall_mm = ? "
            "WHERE observation_id = (SELECT MIN(observation_id) FROM observations)",
            (-1,),
            "rainfall_mm",
        )
        constraint_results["rainfall_above_range"] = expect_integrity_error(
            connection,
            "UPDATE observations SET rainfall_mm = ? "
            "WHERE observation_id = (SELECT MIN(observation_id) FROM observations)",
            (501,),
            "rainfall_mm",
        )
        constraint_results["humidity_above_range"] = expect_integrity_error(
            connection,
            "UPDATE observations SET humidity_pct = ? "
            "WHERE observation_id = (SELECT MIN(observation_id) FROM observations)",
            (101,),
            "humidity_pct",
        )
        constraint_results["humidity_negative"] = expect_integrity_error(
            connection,
            "UPDATE observations SET humidity_pct = ? "
            "WHERE observation_id = (SELECT MIN(observation_id) FROM observations)",
            (-1,),
            "humidity_pct",
        )
        valid_environmental_boundaries = "PASS"
        try:
            connection.execute("SAVEPOINT valid_boundary_test")
            connection.execute(
                "UPDATE observations SET temperature_c = -10, "
                "rainfall_mm = 0, humidity_pct = 0 "
                "WHERE observation_id = "
                "(SELECT MIN(observation_id) FROM observations)"
            )
            connection.execute(
                "UPDATE observations SET temperature_c = 60, "
                "rainfall_mm = 500, humidity_pct = 100 "
                "WHERE observation_id = "
                "(SELECT MIN(observation_id) FROM observations)"
            )
            connection.execute("ROLLBACK TO valid_boundary_test")
            connection.execute("RELEASE valid_boundary_test")
        except sqlite3.IntegrityError as exc:
            valid_environmental_boundaries = "FAIL: " + str(exc)
        constraint_results["invalid_confidence"] = expect_integrity_error(
            connection,
            """
            INSERT INTO predictions(
                tree_id, image_path, predicted_class, confidence,
                model_version, predicted_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (1, "test/image.jpg", "Healthy", 1.1, "test-v1", "2026-12-02T22:00:00Z"),
            "confidence",
        )
        constraint_results["invalid_risk_score"] = expect_integrity_error(
            connection,
            """
            INSERT INTO risk_assessments(
                tree_id, score, category, explanation,
                evidence_references, assessed_at, rule_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (1, 101, "High", "Test", "[]", "2026-12-02T22:00:00Z", "test-v1"),
            "score",
        )
        constraint_results["invalid_risk_category"] = expect_integrity_error(
            connection,
            """
            INSERT INTO risk_assessments(
                tree_id, score, category, explanation,
                evidence_references, assessed_at, rule_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (1, 50, "Unknown", "Test", "[]", "2026-12-02T22:00:00Z", "test-v1"),
            "category",
        )
        constraint_results["insufficient_data_with_score"] = expect_integrity_error(
            connection,
            """
            INSERT INTO risk_assessments(
                tree_id, score, category, explanation,
                evidence_references, assessed_at, rule_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (1, 50, "Insufficient data", "Missing evidence", "[]",
             "2026-12-02T22:00:00Z", "test-v1"),
            "insufficient data",
        )
        constraint_results["invalid_maintenance_status"] = expect_integrity_error(
            connection,
            """
            INSERT INTO maintenance_status_history(
                task_id, old_status, new_status, changed_at, notes
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (1, "Completed", "Unknown", "2026-12-02T22:00:00Z", "Test"),
            "new_status",
        )
        constraint_results["prediction_missing_tree"] = expect_integrity_error(
            connection,
            """
            INSERT INTO predictions(
                tree_id, image_path, predicted_class, confidence,
                model_version, predicted_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (999999, "test/image.jpg", "Healthy", 0.5,
             "test-v1", "2026-12-02T22:00:00Z"),
            "foreign key",
        )
        constraint_results["risk_missing_tree"] = expect_integrity_error(
            connection,
            """
            INSERT INTO risk_assessments(
                tree_id, score, category, explanation,
                evidence_references, assessed_at, rule_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (999999, 50, "Medium", "Test", "[]",
             "2026-12-02T22:00:00Z", "test-v1"),
            "foreign key",
        )
        constraint_results["history_missing_task"] = expect_integrity_error(
            connection,
            """
            INSERT INTO maintenance_status_history(
                task_id, old_status, new_status, changed_at, notes
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (999999, "Pending", "Completed",
             "2026-12-02T22:00:00Z", "Test"),
            "foreign key",
        )

        index_verification = {}
        index_expectations = {
            "idx_observations_tree_date": ("observations", ["tree_id", "observation_date", "observation_id"]),
            "idx_predictions_tree_date": ("predictions", ["tree_id", "predicted_at", "prediction_id"]),
            "idx_risk_assessments_tree_date": ("risk_assessments", ["tree_id", "assessed_at", "assessment_id"]),
            "idx_maintenance_tree_due_status": ("maintenance", ["tree_id", "due_date", "status"]),
            "idx_maintenance_status_history_task_date": ("maintenance_status_history", ["task_id", "changed_at", "history_id"]),
        }
        for name, (table, columns) in index_expectations.items():
            try:
                validate_index(connection, name, table, columns)
                index_verification[name] = "PASS"
            except Exception as exc:
                index_verification[name] = "FAIL: " + str(exc)
    finally:
        connection.close()

    repeat_result = "PASS"
    try:
        migrate_database(success_copy)
        repeat_result = "FAIL: migration unexpectedly ran twice"
    except MigrationError as exc:
        repeat_result = (
            "PASS: " + str(exc)
            if "Migration version 1 has already been applied" in str(exc)
            else "FAIL: repeat migration was rejected for the wrong reason: "
            + str(exc)
        )

    shutil.copy2(ORIGINAL_DB, incompat_table_copy)
    incompat_table_connection = sqlite3.connect(str(incompat_table_copy))
    incompat_table_connection.execute(
        "CREATE TABLE predictions (prediction_id INTEGER)"
    )
    incompat_table_connection.commit()
    incompat_table_connection.close()
    incompatible_table_result = "PASS"
    try:
        migrate_database(incompat_table_copy)
        incompatible_table_result = "FAIL: incompatible table accepted"
    except MigrationError as exc:
        incompatible_table_result = (
            "PASS: " + str(exc)
            if "Partially migrated state" in str(exc)
            else "FAIL: incompatible table rejected for wrong reason: " + str(exc)
        )

    shutil.copy2(ORIGINAL_DB, incompat_index_copy)
    incompatible_index_connection = sqlite3.connect(str(incompat_index_copy))
    incompatible_index_connection.execute(
        "CREATE INDEX idx_observations_tree_date "
        "ON observations(observation_id)"
    )
    incompatible_index_connection.commit()
    incompatible_index_connection.close()
    incompatible_index_result = "PASS"
    try:
        migrate_database(incompat_index_copy)
        incompatible_index_result = "FAIL: incompatible index accepted"
    except MigrationError as exc:
        incompatible_index_result = (
            "PASS: " + str(exc)
            if "Unexpected secondary index" in str(exc)
            else "FAIL: incompatible index rejected for wrong reason: " + str(exc)
        )

    shutil.copy2(ORIGINAL_DB, invalid_state_copy)
    invalid_state_connection = sqlite3.connect(str(invalid_state_copy))
    invalid_state_connection.execute(
        "CREATE TABLE schema_migrations "
        "(version INTEGER PRIMARY KEY, applied_at TEXT, description TEXT)"
    )
    invalid_state_connection.execute(
        "INSERT INTO schema_migrations VALUES "
        "(1, '2026-12-02T22:00:00Z', 'Partial state')"
    )
    invalid_state_connection.commit()
    invalid_state_connection.close()
    invalid_state_result = "PASS"
    try:
        migrate_database(invalid_state_copy)
        invalid_state_result = "FAIL: invalid migration state accepted"
    except MigrationError as exc:
        invalid_state_result = (
            "PASS: " + str(exc)
            if "Invalid migration state" in str(exc)
            else "FAIL: invalid migration state rejected for wrong reason: " + str(exc)
        )

    shutil.copy2(ORIGINAL_DB, rollback_copy)
    rollback_before = database_snapshot(rollback_copy)

    def deny_status_history(action, arg1, arg2, database_name, trigger_name):
        if action == sqlite3.SQLITE_CREATE_TABLE and arg1 == "maintenance_status_history":
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    rollback_results = {}
    try:
        migrate_database(rollback_copy, authorizer=deny_status_history)
        rollback_results["forced_failure"] = "FAIL: migration unexpectedly succeeded"
    except (MigrationError, sqlite3.DatabaseError) as exc:
        rollback_after = database_snapshot(rollback_copy)
        rollback_connection = sqlite3.connect(str(rollback_copy))
        rollback_connection.execute("PRAGMA foreign_keys = ON")

        rollback_tables = table_names(rollback_connection)
        rollback_results["forced_failure"] = (
            "PASS: forced failure raised " + type(exc).__name__
        )

        expected_original_tables = {"trees", "observations", "maintenance"}
        rollback_results["original_tables"] = (
            "PASS"
            if rollback_tables == expected_original_tables
            else "FAIL: unexpected table set "
            + ", ".join(sorted(rollback_tables))
        )

        expected_columns = {
            "trees": {
                "tree_id", "species", "location",
                "planting_date", "initial_condition", "notes",
            },
            "observations": {
                "observation_id", "tree_id", "observation_date",
                "health_status", "soil_moisture", "watering_done",
                "damage_observed", "notes",
            },
            "maintenance": {
                "maintenance_id", "tree_id", "task", "priority",
                "due_date", "status", "notes",
            },
        }
        rollback_results["original_columns"] = "PASS"
        for table, required in expected_columns.items():
            if set(column_map(rollback_connection, table)) != required:
                rollback_results["original_columns"] = (
                    "FAIL: " + table + " columns changed"
                )
                break

        rollback_results["original_rows"] = (
            "PASS"
            if rollback_before["original_rows"] == rollback_after["original_rows"]
            else "FAIL: original row values changed"
        )
        rollback_results["primary_keys"] = (
            "PASS"
            if rollback_before["primary_keys"] == rollback_after["primary_keys"]
            else "FAIL: original primary keys changed"
        )
        rollback_results["sqlite_sequence"] = (
            "PASS"
            if rollback_before["sqlite_sequence"]
            == rollback_after["sqlite_sequence"]
            else "FAIL: sqlite_sequence changed"
        )

        target_tables = {
            "schema_migrations",
            "predictions",
            "risk_assessments",
            "maintenance_status_history",
        }
        rollback_results["target_tables_absent"] = (
            "PASS"
            if not (target_tables & rollback_tables)
            else "FAIL: target table(s) remained"
        )

        rollback_observation_columns = set(
            column_map(rollback_connection, "observations")
        )
        rollback_results["environmental_columns_absent"] = (
            "PASS"
            if not (
                {"temperature_c", "rainfall_mm", "humidity_pct"}
                & rollback_observation_columns
            )
            else "FAIL: environmental column(s) remained"
        )

        migration_indexes = {
            "idx_observations_tree_date",
            "idx_predictions_tree_date",
            "idx_risk_assessments_tree_date",
            "idx_maintenance_tree_due_status",
            "idx_maintenance_status_history_task_date",
        }
        existing_indexes = {
            row[0]
            for row in rollback_connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            )
        }
        rollback_results["migration_indexes_absent"] = (
            "PASS"
            if not (migration_indexes & existing_indexes)
            else "FAIL: migration index(es) remained"
        )

        rollback_results["integrity_check"] = (
            "PASS"
            if rollback_connection.execute("PRAGMA integrity_check").fetchall()
            == [("ok",)]
            else "FAIL"
        )
        rollback_results["foreign_key_check"] = (
            "PASS"
            if not rollback_connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()
            else "FAIL"
        )
        rollback_connection.close()

    original_after = database_snapshot(ORIGINAL_DB)
    original_hash_after = sha256(ORIGINAL_DB)

    report = [
        "# MIGRATION_TEST_REPORT.md",
        "",
        "## Scope and safety",
        "",
        "- Migration utility: `migrate_database.py`",
        "- Original database: `C:\\Users\\nayan\\TreeguardAi\\treeguard.db`",
        "- Migration target: test copies only",
        "- Test directory: `C:\\Users\\nayan\\TreeguardAi\\.migration-test`",
        "- The original database was never passed to the migration function.",
        "",
        "## Original database preservation",
        "",
        "| Item | Before | After |",
        "|---|---|---|",
        "| Size | "
        + str(original_before["size_bytes"])
        + " bytes | "
        + str(original_after["size_bytes"])
        + " bytes |",
        "| SHA-256 | `"
        + original_hash_before
        + "` | `"
        + original_hash_after
        + "` |",
        "| Row counts | "
        + str(original_before["row_counts"])
        + " | "
        + str(original_after["row_counts"])
        + " |",
        "| Primary keys | "
        + str(original_before["primary_keys"])
        + " | "
        + str(original_after["primary_keys"])
        + " |",
        "| sqlite_sequence | "
        + str(original_before["sqlite_sequence"])
        + " | "
        + str(original_after["sqlite_sequence"])
        + " |",
        "",
        "Original unchanged:",
        "",
        "**"
        + (
            "PASS"
            if original_hash_before == original_hash_after
            and original_before == original_after
            else "FAIL"
        )
        + "**",
        "",
        "## Successful migration test",
        "",
        "- Test copy: `C:\\Users\\nayan\\TreeguardAi\\.migration-test\\treeguard-migration-success.db`",
        "",
        "| Item | Before | After |",
        "|---|---|---|",
        "| Size | "
        + str(success_before["size_bytes"])
        + " bytes | "
        + str(success_after["size_bytes"])
        + " bytes |",
        "| SHA-256 | `"
        + success_before["sha256"]
        + "` | `"
        + success_after["sha256"]
        + "` |",
        "| Row counts | "
        + str(success_before["row_counts"])
        + " | "
        + str(success_after["row_counts"])
        + " |",
        "| Primary keys | "
        + str(success_before["primary_keys"])
        + " | "
        + str(success_after["primary_keys"])
        + " |",
        "| sqlite_sequence | "
        + str(success_before["sqlite_sequence"])
        + " | "
        + str(success_after["sqlite_sequence"])
        + " |",
        "",
        "### Post-migration verification",
        "",
        "- Foreign-key enforcement: " + success_results["foreign_key_check"],
        "- `PRAGMA integrity_check`: " + success_results["integrity_check"],
        "- `PRAGMA foreign_key_check`: " + success_results["foreign_key_check"],
        "- Migration version 1 count: " + success_results["migration_version"],
        "- Existing primary keys: " +
        ("PASS" if success_before["primary_keys"] == success_after["primary_keys"] else "FAIL"),
        "- Existing original column values: " + row_preservation_result,
        "- Environmental column definitions: " + success_results["environmental_columns"],
        "- Existing environmental values: " + success_results["environmental_values"],
        "- Fabricated maintenance history: " + success_results["maintenance_history"],
        "- Valid environmental boundaries: " + valid_environmental_boundaries,
        "",
        "### Index verification",
        "",
    ]

    for name, result in index_verification.items():
        report.append("- `" + name + "`: " + result)

    report.extend(
        [
            "",
            "### Constraint rejection tests",
            "",
        ]
    )
    for name, result in constraint_results.items():
        report.append(
            "- `" + name + "`: "
            + str(result)
        )

    report.extend(
        [
            "",
            "## Negative and repeat-execution tests",
            "",
            "- Repeat migration: " + repeat_result,
            "- Deliberately invalid migration state: " + invalid_state_result,
            "- Incompatible target table: " + incompatible_table_result,
            "- Incompatible target index: " + incompatible_index_result,
            "",
            "### Forced-failure rollback verification",
            "",
            "ROLLBACK_RESULTS_MARKER",
            "",
            "## Test copies",
            "",
            "- `C:\\Users\\nayan\\TreeguardAi\\.migration-test\\treeguard-migration-success.db`",
            "- `C:\\Users\\nayan\\TreeguardAi\\.migration-test\\treeguard-incompatible-table.db`",
            "- `C:\\Users\\nayan\\TreeguardAi\\.migration-test\\treeguard-incompatible-index.db`",
            "- `C:\\Users\\nayan\\TreeguardAi\\.migration-test\\treeguard-invalid-state.db`",
            "- `C:\\Users\\nayan\\TreeguardAi\\.migration-test\\treeguard-rollback-test.db`",
            "",
            "## Limitations",
            "",
            "- This test suite does not execute migration against the original database.",
            "- Strict ISO-8601 application validation remains outside SQLite GLOB checks.",
            "- A real TensorFlow or application test was not part of this database migration test.",
            "- Database backup restoration was not triggered because no original database modification occurred.",
        ]
    )

    rollback_lines = []
    for name, result in rollback_results.items():
        rollback_lines.append("- `" + name + "`: " + result)
    for index, line in enumerate(report):
        if line == "ROLLBACK_RESULTS_MARKER":
            report[index:index + 1] = rollback_lines
            break

    failed_checks = []
    if not (
        original_hash_before == original_hash_after
        and original_before == original_after
    ):
        failed_checks.append("Original database preservation")
    for name, result in success_results.items():
        if not str(result).startswith("PASS"):
            failed_checks.append("Successful migration: " + name)
    if success_before["row_counts"] != success_after["row_counts"]:
        failed_checks.append("Successful migration: existing row counts changed")
    if success_before["primary_keys"] != success_after["primary_keys"]:
        failed_checks.append("Successful migration: existing primary keys changed")
    if success_before["sqlite_sequence"] != success_after["sqlite_sequence"]:
        failed_checks.append("Successful migration: sqlite_sequence changed")
    if not str(row_preservation_result).startswith("PASS"):
        failed_checks.append("Existing row and primary-key preservation")
    if not str(valid_environmental_boundaries).startswith("PASS"):
        failed_checks.append("Valid environmental boundary values")
    for name, result in constraint_results.items():
        if not str(result).startswith("PASS"):
            failed_checks.append("Constraint rejection: " + name)
    for name, result in index_verification.items():
        if not str(result).startswith("PASS"):
            failed_checks.append("Index verification: " + name)
    for name, result in (
        ("Repeat migration", repeat_result),
        ("Invalid migration state", invalid_state_result),
        ("Incompatible target table", incompatible_table_result),
        ("Incompatible target index", incompatible_index_result),
    ):
        if not str(result).startswith("PASS"):
            failed_checks.append(name)
    for name, result in rollback_results.items():
        if not str(result).startswith("PASS"):
            failed_checks.append("Forced-failure rollback: " + name)

    overall_pass = not failed_checks
    report.extend(
        [
            "",
            "## Overall result",
            "",
            "**PASS**" if overall_pass else "**FAIL**",
            "",
        ]
    )
    if failed_checks:
        report.extend(["### Failed checks", ""])
        for check in failed_checks:
            report.append("- " + check)
        report.append("")

    report_path = PROJECT_ROOT / "MIGRATION_TEST_REPORT.md"
    report_path.write_text("\n".join(report), encoding="utf-8")
    return report_path, overall_pass


def main():
    parser = argparse.ArgumentParser(
        description="Safe standalone migration utility for TreeGuard AI."
    )
    parser.add_argument(
        "--target",
        type=Path,
        help="Separate test-copy database to migrate. Original database is refused.",
    )
    parser.add_argument(
        "--run-tests",
        action="store_true",
        help="Create test copies and run migration and failure tests.",
    )
    args = parser.parse_args()

    try:
        if args.run_tests:
            try:
                report, overall_pass = run_test_suite()
                print("Migration test report: " + str(report))
                return 0 if overall_pass else 1
            except Exception as exc:
                report = PROJECT_ROOT / "MIGRATION_TEST_REPORT.md"
                report.write_text(
                    "# MIGRATION_TEST_REPORT.md\n\n"
                    "## Overall result\n\n**FAIL**\n\n"
                    "### Failed checks\n\n"
                    "- Test harness exception: "
                    + type(exc).__name__
                    + ": "
                    + str(exc)
                    + "\n",
                    encoding="utf-8",
                )
                print("Migration test report: " + str(report), file=sys.stderr)
                print("ERROR: test harness failed: " + str(exc), file=sys.stderr)
                return 1

        if args.target is None:
            TEST_DIRECTORY.mkdir(exist_ok=True)
            test_copy = TEST_DIRECTORY / "treeguard-migration-success.db"
            shutil.copy2(ORIGINAL_DB, test_copy)
            print("Created test copy: " + str(test_copy))
            print("Migrated copy: " + migrate_database(test_copy))
            return 0

        target = args.target.resolve()
        if target == ORIGINAL_DB.resolve():
            raise MigrationError("Refusing to migrate the original database.")
        print("Migrated copy: " + migrate_database(target))
        return 0
    except (MigrationError, sqlite3.Error, OSError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
