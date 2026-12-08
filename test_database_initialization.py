import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database


ENVIRONMENTAL_COLUMNS = {
    "temperature_c": (
        "temperature_c REAL CHECK (temperature_c IS NULL OR "
        "(temperature_c >= -10.0 AND temperature_c <= 60.0))"
    ),
    "humidity_pct": (
        "humidity_pct REAL CHECK (humidity_pct IS NULL OR "
        "(humidity_pct >= 0.0 AND humidity_pct <= 100.0))"
    ),
    "rainfall_mm": (
        "rainfall_mm REAL CHECK (rainfall_mm IS NULL OR "
        "(rainfall_mm >= 0.0 AND rainfall_mm <= 500.0))"
    ),
}

class TemporaryDatabaseCase(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)
        self.database_path = Path(self.temporary_directory.name) / "treeguard.db"
        self.database_name_patch = patch.object(
            database,
            "DB_NAME",
            str(self.database_path)
        )
        self.database_name_patch.start()
        self.addCleanup(self.database_name_patch.stop)

    def _create_legacy_database(
        self,
        path=None,
        environmental_columns=(),
        environmental_definitions=None,
        notes_definition="notes TEXT",
        table_constraints=(),
    ):
        target = path or self.database_path
        if environmental_definitions is None:
            environmental_definitions = {
                name: ENVIRONMENTAL_COLUMNS[name]
                for name in environmental_columns
            }
        connection = sqlite3.connect(str(target))
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("""
            CREATE TABLE trees (
                tree_id INTEGER PRIMARY KEY AUTOINCREMENT,
                species TEXT NOT NULL,
                location TEXT NOT NULL,
                planting_date TEXT NOT NULL,
                initial_condition TEXT NOT NULL,
                notes TEXT
            )
        """)
        column_definitions = [notes_definition]
        column_definitions.extend(environmental_definitions.values())
        column_definitions.extend(table_constraints)
        connection.execute(f"""
            CREATE TABLE observations (
                observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                tree_id INTEGER NOT NULL,
                observation_date TEXT NOT NULL,
                health_status TEXT NOT NULL,
                soil_moisture TEXT,
                watering_done INTEGER DEFAULT 0,
                damage_observed INTEGER DEFAULT 0,
                {", ".join(column_definitions)},
                FOREIGN KEY (tree_id) REFERENCES trees(tree_id)
            )
        """)
        connection.execute("""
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
        """)
        connection.execute(
            """
            INSERT INTO trees (
                tree_id, species, location, planting_date,
                initial_condition, notes
            )
            VALUES (1, 'Apple', 'North plot', '2020-01-01', 'Healthy', 'Tree note')
            """
        )
        observation_fields = [
            "tree_id", "observation_date", "health_status", "soil_moisture",
            "watering_done", "damage_observed", "notes",
        ]
        observation_values = [1, "2024-01-02", "Healthy", "Adequate", 1, 0, "Observation note"]
        for field in environmental_definitions:
            observation_fields.append(field)
            observation_values.append(None)
        placeholders = ", ".join("?" for _ in observation_fields)
        connection.execute(
            "INSERT INTO observations (" + ", ".join(observation_fields) +
            ") VALUES (" + placeholders + ")",
            observation_values
        )
        connection.execute(
            """
            INSERT INTO maintenance (
                maintenance_id, tree_id, task, priority, due_date, status, notes
            )
            VALUES (1, 1, 'Watering', 'Medium', '2024-02-01', 'Pending', 'Task note')
            """
        )
        connection.commit()
        connection.close()

    def _schema_snapshot(self, path=None):
        target = path or self.database_path
        connection = sqlite3.connect(str(target))
        try:
            return connection.execute(
                """
                SELECT type, name, sql
                FROM sqlite_master
                WHERE name NOT LIKE 'sqlite_%'
                ORDER BY type, name
                """
            ).fetchall()
        finally:
            connection.close()

    def _record_snapshot(self, path=None):
        target = path or self.database_path
        connection = sqlite3.connect(str(target))
        try:
            return {
                table: connection.execute(
                    f'SELECT * FROM "{table}" ORDER BY 1'
                ).fetchall()
                for table in ("trees", "observations", "maintenance")
            }
        finally:
            connection.close()

    def _assert_integrity(self, path=None):
        target = path or self.database_path
        connection = sqlite3.connect(str(target))
        try:
            self.assertEqual(
                connection.execute("PRAGMA integrity_check").fetchone()[0],
                "ok"
            )
            self.assertEqual(
                connection.execute("PRAGMA foreign_key_check").fetchall(),
                []
            )
        finally:
            connection.close()

    def _create_tree(self, tree_id=None):
        connection = database.get_connection()
        try:
            if tree_id is None:
                cursor = connection.execute(
                    """
                    INSERT INTO trees (
                        species, location, planting_date, initial_condition
                    )
                    VALUES ('Apple', 'Test plot', '2020-01-01', 'Healthy')
                    """
                )
                tree_id = cursor.lastrowid
            else:
                connection.execute(
                    """
                    INSERT INTO trees (
                        tree_id, species, location, planting_date,
                        initial_condition
                    )
                    VALUES (?, 'Apple', 'Test plot', '2020-01-01', 'Healthy')
                    """,
                    (tree_id,)
                )
            connection.commit()
            return tree_id
        finally:
            connection.close()

    def _insert_measurement_directly(self, field, value):
        connection = database.get_connection()
        try:
            connection.execute(
                f"""
                INSERT INTO observations (
                    tree_id, observation_date, health_status, "{field}"
                )
                VALUES (?, ?, ?, ?)
                """,
                (1, "2025-01-01", "Healthy", value)
            )
            connection.commit()
        finally:
            connection.close()


class DatabaseInitializationTests(TemporaryDatabaseCase):
    def test_fresh_database_creates_only_the_three_required_tables(self):
        database.initialize_database()

        schema = self._schema_snapshot()
        table_names = {
            name for object_type, name, _ in schema if object_type == "table"
        }
        self.assertEqual(
            table_names,
            {"trees", "observations", "maintenance"}
        )
        expected_columns = {
            "trees": (
                "tree_id", "species", "location", "planting_date",
                "initial_condition", "notes",
            ),
            "observations": (
                "observation_id", "tree_id", "observation_date",
                "health_status", "soil_moisture", "watering_done",
                "damage_observed", "notes", "temperature_c", "humidity_pct",
                "rainfall_mm",
            ),
            "maintenance": (
                "maintenance_id", "tree_id", "task", "priority",
                "due_date", "status", "notes",
            ),
        }
        connection = database.get_connection()
        try:
            for table, names in expected_columns.items():
                with self.subTest(table=table):
                    columns = connection.execute(
                        f'PRAGMA table_info("{table}")'
                    ).fetchall()
                    self.assertEqual(tuple(row[1] for row in columns), names)
                    self.assertEqual(
                        [row[1] for row in columns if row[5] == 1],
                        [names[0]]
                    )
        finally:
            connection.close()
        self._assert_integrity()

    def test_fresh_database_environmental_columns_are_nullable_real(self):
        database.initialize_database()

        connection = database.get_connection()
        try:
            columns = {
                row[1]: row
                for row in connection.execute("PRAGMA table_info(observations)")
            }
            for name in ENVIRONMENTAL_COLUMNS:
                with self.subTest(column=name):
                    self.assertEqual(columns[name][2].upper(), "REAL")
                    self.assertEqual(columns[name][3], 0)
                    self.assertIsNone(columns[name][4])
        finally:
            connection.close()
        self._assert_integrity()

    def test_fresh_database_declares_both_tree_foreign_keys(self):
        database.initialize_database()

        connection = database.get_connection()
        try:
            for table in ("observations", "maintenance"):
                with self.subTest(table=table):
                    relationships = connection.execute(
                        f'PRAGMA foreign_key_list("{table}")'
                    ).fetchall()
                    self.assertEqual(
                        [(row[2], row[3], row[4]) for row in relationships],
                        [("trees", "tree_id", "tree_id")]
                    )
        finally:
            connection.close()
        self._assert_integrity()

    def test_initializing_current_database_preserves_schema_and_records(self):
        database.initialize_database()
        self._create_tree(tree_id=1)
        database.insert_observation(
            1, "2025-01-01", "Healthy", None, 0, 0, None,
            temperature_c=18.0, humidity_pct=50.0, rainfall_mm=2.0
        )

        schema_before = self._schema_snapshot()
        records_before = self._record_snapshot()
        database.initialize_database()

        self.assertEqual(self._schema_snapshot(), schema_before)
        self.assertEqual(self._record_snapshot(), records_before)
        self._assert_integrity()

    def test_older_database_missing_all_environmental_columns_is_upgraded(self):
        self._create_legacy_database()
        database.initialize_database()

        connection = database.get_connection()
        try:
            names = {
                row[1]
                for row in connection.execute("PRAGMA table_info(observations)")
            }
            self.assertTrue(set(ENVIRONMENTAL_COLUMNS).issubset(names))
            self.assertEqual(
                connection.execute(
                    """
                    SELECT temperature_c, humidity_pct, rainfall_mm
                    FROM observations WHERE observation_id = 1
                    """
                ).fetchone(),
                (None, None, None)
            )
        finally:
            connection.close()
        self._assert_integrity()

    def test_only_missing_columns_are_added_when_one_or_two_are_absent(self):
        cases = (
            ("one_missing", ("temperature_c", "humidity_pct")),
            ("two_missing", ("temperature_c",)),
        )
        for name, existing_columns in cases:
            with self.subTest(case=name):
                path = Path(self.temporary_directory.name) / f"{name}.db"
                self._create_legacy_database(path, existing_columns)
                with patch.object(database, "DB_NAME", str(path)):
                    database.initialize_database()
                    connection = database.get_connection()
                    try:
                        names = {
                            row[1]
                            for row in connection.execute(
                                "PRAGMA table_info(observations)"
                            )
                        }
                        self.assertTrue(set(ENVIRONMENTAL_COLUMNS).issubset(names))
                        self.assertEqual(
                            connection.execute(
                                "SELECT temperature_c, humidity_pct, rainfall_mm "
                                "FROM observations WHERE observation_id = 1"
                            ).fetchone(),
                            (None, None, None)
                        )
                    finally:
                        connection.close()
                self._assert_integrity(path)

    def test_upgrade_preserves_existing_tree_observation_and_maintenance_records(self):
        self._create_legacy_database()
        before = self._record_snapshot()

        database.initialize_database()

        after = self._record_snapshot()
        self.assertEqual(after["trees"], before["trees"])
        self.assertEqual(after["maintenance"], before["maintenance"])
        self.assertEqual(
            after["observations"][0][:8],
            before["observations"][0]
        )
        self.assertEqual(after["observations"][0][8:], (None, None, None))
        self._assert_integrity()

    def test_repeated_initialization_does_not_change_schema_or_data(self):
        database.initialize_database()
        self._create_tree(tree_id=1)
        database.insert_observation(
            1, "2025-02-01", "Healthy", None, 0, 0, "Existing row",
            temperature_c=0.0
        )
        schema_before = self._schema_snapshot()
        records_before = self._record_snapshot()

        database.initialize_database()

        self.assertEqual(self._schema_snapshot(), schema_before)
        self.assertEqual(self._record_snapshot(), records_before)
        self._assert_integrity()

    def test_null_environmental_values_are_accepted(self):
        database.initialize_database()
        self._create_tree(tree_id=1)
        observation_id = database.insert_observation(
            1, "2025-03-01", "Healthy", None, 0, 0, None
        )

        connection = database.get_connection()
        try:
            self.assertEqual(
                connection.execute(
                    """
                    SELECT temperature_c, humidity_pct, rainfall_mm
                    FROM observations WHERE observation_id = ?
                    """,
                    (observation_id,)
                ).fetchone(),
                (None, None, None)
            )
        finally:
            connection.close()
        self._assert_integrity()

    def test_valid_environmental_measurements_are_accepted(self):
        database.initialize_database()
        self._create_tree(tree_id=1)
        observation_id = database.insert_observation(
            1, "2025-03-02", "Healthy", None, 0, 0, None,
            temperature_c=18.5, humidity_pct=55.0, rainfall_mm=12.25
        )

        connection = database.get_connection()
        try:
            self.assertEqual(
                connection.execute(
                    """
                    SELECT temperature_c, humidity_pct, rainfall_mm
                    FROM observations WHERE observation_id = ?
                    """,
                    (observation_id,)
                ).fetchone(),
                (18.5, 55.0, 12.25)
            )
        finally:
            connection.close()
        self._assert_integrity()

    def test_temperature_check_rejects_values_outside_supported_range(self):
        database.initialize_database()
        self._create_tree(tree_id=1)
        for value in (-10.01, 60.01):
            with self.subTest(value=value):
                with self.assertRaises(sqlite3.IntegrityError):
                    self._insert_measurement_directly("temperature_c", value)
        self._assert_integrity()

    def test_humidity_check_rejects_values_outside_supported_range(self):
        database.initialize_database()
        self._create_tree(tree_id=1)
        for value in (-0.01, 100.01):
            with self.subTest(value=value):
                with self.assertRaises(sqlite3.IntegrityError):
                    self._insert_measurement_directly("humidity_pct", value)
        self._assert_integrity()

    def test_rainfall_check_rejects_values_outside_supported_range(self):
        database.initialize_database()
        self._create_tree(tree_id=1)
        for value in (-0.01, 500.01):
            with self.subTest(value=value):
                with self.assertRaises(sqlite3.IntegrityError):
                    self._insert_measurement_directly("rainfall_mm", value)
        self._assert_integrity()

    def test_observation_with_nonexistent_tree_is_rejected(self):
        database.initialize_database()

        with self.assertRaises(sqlite3.IntegrityError):
            database.insert_observation(
                99999, "2025-04-01", "Healthy", None, 0, 0, None
            )
        self._assert_integrity()

    def test_maintenance_with_nonexistent_tree_is_rejected(self):
        database.initialize_database()
        connection = database.get_connection()
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    """
                    INSERT INTO maintenance (tree_id, task, priority)
                    VALUES (99999, 'Pruning', 'Low')
                    """
                )
            connection.rollback()
        finally:
            connection.close()
        self._assert_integrity()

    def test_valid_tree_observation_and_maintenance_relationships_work(self):
        database.initialize_database()
        self._create_tree(tree_id=1)
        database.insert_observation(
            1, "2025-05-01", "Healthy", None, 0, 0, None,
            temperature_c=21.0
        )
        connection = database.get_connection()
        try:
            connection.execute(
                """
                INSERT INTO trees (
                    species, location, planting_date, initial_condition
                )
                VALUES ('Elm', 'East plot', '2022-01-01', 'Healthy')
                """
            )
            new_tree_id = connection.execute(
                "SELECT MAX(tree_id) FROM trees"
            ).fetchone()[0]
            connection.execute(
                """
                INSERT INTO maintenance (tree_id, task, priority)
                VALUES (?, 'Pruning', 'Low')
                """,
                (new_tree_id,)
            )
            connection.commit()
            self.assertEqual(
                connection.execute(
                    "SELECT COUNT(*) FROM maintenance WHERE tree_id = ?",
                    (new_tree_id,)
                ).fetchone()[0],
                1
            )
        finally:
            connection.close()
        self._assert_integrity()

    def test_every_connection_helper_call_enables_foreign_keys_before_use(self):
        database.initialize_database()
        for _ in range(5):
            connection = database.get_connection()
            try:
                self.assertEqual(
                    connection.execute("PRAGMA foreign_keys").fetchone()[0],
                    1
                )
                self.assertFalse(connection.in_transaction)
            finally:
                connection.close()

    def test_integrity_and_foreign_key_checks_are_clean_after_successful_writes(self):
        database.initialize_database()
        self._create_tree(tree_id=1)
        database.insert_observation(
            1, "2025-06-01", "Healthy", None, 0, 0, None,
            temperature_c=20.0, humidity_pct=60.0, rainfall_mm=1.5
        )
        connection = database.get_connection()
        try:
            connection.execute(
                "INSERT INTO maintenance (tree_id, task, priority) "
                "VALUES (1, 'Inspection', 'Medium')"
            )
            connection.commit()
        finally:
            connection.close()
        self._assert_integrity()

    def test_incompatible_environmental_column_rolls_back_and_closes_connection(self):
        connection = sqlite3.connect(str(self.database_path))
        connection.execute("""
            CREATE TABLE observations (
                observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                temperature_c TEXT
            )
        """)
        connection.commit()
        connection.close()

        original_get_connection = database.get_connection
        opened_connections = []

        def tracked_get_connection():
            opened = original_get_connection()
            opened_connections.append(opened)
            return opened

        with patch.object(
            database,
            "get_connection",
            side_effect=tracked_get_connection
        ):
            with self.assertRaisesRegex(
                sqlite3.DatabaseError,
                "observations.temperature_c"
            ):
                database.initialize_database()

        self.assertEqual(len(opened_connections), 1)
        with self.assertRaises(sqlite3.ProgrammingError):
            opened_connections[0].execute("SELECT 1")
        self.assertEqual(
            {
                name for object_type, name, _ in self._schema_snapshot()
                if object_type == "table"
            },
            {"observations"}
        )

    def test_existing_environmental_column_without_check_is_rejected(self):
        connection = sqlite3.connect(str(self.database_path))
        connection.execute("""
            CREATE TABLE observations (
                observation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                temperature_c REAL
            )
        """)
        connection.commit()
        connection.close()

        with self.assertRaisesRegex(
            sqlite3.DatabaseError,
            "CHECK constraint"
        ):
            database.initialize_database()

        self.assertEqual(
            {
                name for object_type, name, _ in self._schema_snapshot()
                if object_type == "table"
            },
            {"observations"}
        )

    def test_correct_environmental_constraints_are_accepted(self):
        self._create_legacy_database(
            environmental_columns=tuple(ENVIRONMENTAL_COLUMNS)
        )

        database.initialize_database()

        self._assert_integrity()

    def test_additional_environmental_column_checks_that_restrict_ranges_are_rejected(self):
        extra_checks = {
            "temperature_c": "CHECK (temperature_c < 0)",
            "humidity_pct": "CHECK (humidity_pct < 50)",
            "rainfall_mm": "CHECK (rainfall_mm > 0)",
        }
        for field, extra_check in extra_checks.items():
            with self.subTest(field=field):
                path = Path(self.temporary_directory.name) / f"extra_{field}.db"
                definitions = dict(ENVIRONMENTAL_COLUMNS)
                definitions[field] += " " + extra_check
                self._create_legacy_database(
                    path,
                    environmental_definitions=definitions
                )

                with patch.object(database, "DB_NAME", str(path)):
                    with self.assertRaisesRegex(
                        sqlite3.DatabaseError,
                        f"observations.{field}"
                    ):
                        database.initialize_database()

    def test_unparseable_environmental_check_is_rejected(self):
        definitions = dict(ENVIRONMENTAL_COLUMNS)
        definitions["temperature_c"] += (
            " CHECK (abs(temperature_c) >= 0)"
        )
        path = Path(self.temporary_directory.name) / "unparseable_environmental_check.db"
        self._create_legacy_database(
            path,
            environmental_definitions=definitions
        )

        with patch.object(database, "DB_NAME", str(path)):
            with self.assertRaisesRegex(
                sqlite3.DatabaseError,
                "observations.temperature_c"
            ):
                database.initialize_database()

    def test_equivalent_table_level_environmental_constraints_are_accepted(self):
        definitions = {
            field: field + " REAL"
            for field in ENVIRONMENTAL_COLUMNS
        }
        table_check_expressions = tuple(
            definition.split(" REAL ", 1)[1]
            for definition in ENVIRONMENTAL_COLUMNS.values()
        )
        table_constraints = (
            "CHECK ("
            + " AND ".join(
                expression[len("CHECK "):]
                for expression in table_check_expressions
            )
            + ")",
        )
        path = Path(self.temporary_directory.name) / "table_level_checks.db"
        self._create_legacy_database(
            path,
            environmental_definitions=definitions,
            table_constraints=table_constraints
        )

        with patch.object(database, "DB_NAME", str(path)):
            database.initialize_database()

        self._assert_integrity(path)

    def test_column_level_expected_check_with_extra_table_restriction_is_rejected(self):
        definitions = dict(ENVIRONMENTAL_COLUMNS)
        table_constraints = ("CHECK (temperature_c < 0)",)
        path = Path(self.temporary_directory.name) / "extra_table_check.db"
        self._create_legacy_database(
            path,
            environmental_definitions=definitions,
            table_constraints=table_constraints
        )

        with patch.object(database, "DB_NAME", str(path)):
            with self.assertRaisesRegex(
                sqlite3.DatabaseError,
                "observations.temperature_c"
            ):
                database.initialize_database()

    def test_table_level_expected_check_with_extra_column_restriction_is_rejected(self):
        definitions = {
            field: field + " REAL"
            for field in ENVIRONMENTAL_COLUMNS
        }
        definitions["humidity_pct"] += " CHECK (humidity_pct < 50)"
        table_constraints = tuple(
            definition.split(" REAL ", 1)[1]
            for definition in ENVIRONMENTAL_COLUMNS.values()
        )
        path = Path(self.temporary_directory.name) / "extra_column_check.db"
        self._create_legacy_database(
            path,
            environmental_definitions=definitions,
            table_constraints=table_constraints
        )

        with patch.object(database, "DB_NAME", str(path)):
            with self.assertRaisesRegex(
                sqlite3.DatabaseError,
                "observations.humidity_pct"
            ):
                database.initialize_database()

    def test_compatible_environmental_and_unrelated_checks_are_accepted(self):
        definitions = dict(ENVIRONMENTAL_COLUMNS)
        definitions["temperature_c"] += " CHECK (temperature_c >= -10.0)"
        definitions["rainfall_mm"] += (
            " CHECK (rainfall_mm BETWEEN 0.0 AND 500.0)"
        )
        table_constraints = ("CHECK (humidity_pct <= 100.0)",)
        path = Path(self.temporary_directory.name) / "compatible_extra_checks.db"
        self._create_legacy_database(
            path,
            environmental_definitions=definitions,
            notes_definition="notes TEXT CHECK (length(notes) > 0)",
            table_constraints=table_constraints
        )

        with patch.object(database, "DB_NAME", str(path)):
            database.initialize_database()

        self._assert_integrity(path)

    def test_table_level_constraint_with_extra_temperature_restriction_is_rejected(self):
        definitions = {
            field: field + " REAL"
            for field in ENVIRONMENTAL_COLUMNS
        }
        temperature_expression = ENVIRONMENTAL_COLUMNS[
            "temperature_c"
        ].split(" REAL ", 1)[1][len("CHECK "):]
        table_constraints = (
            "CHECK (" + temperature_expression + " AND temperature_c < 0)",
            *(
                definition.split(" REAL ", 1)[1]
                for field, definition in ENVIRONMENTAL_COLUMNS.items()
                if field != "temperature_c"
            ),
        )
        path = Path(self.temporary_directory.name) / "overrestricted_table_check.db"
        self._create_legacy_database(
            path,
            environmental_definitions=definitions,
            table_constraints=table_constraints
        )

        with patch.object(database, "DB_NAME", str(path)):
            with self.assertRaisesRegex(
                sqlite3.DatabaseError,
                "observations.temperature_c"
            ):
                database.initialize_database()

    def test_missing_check_for_each_environmental_column_is_rejected(self):
        for field in ENVIRONMENTAL_COLUMNS:
            with self.subTest(field=field):
                path = Path(self.temporary_directory.name) / f"missing_{field}.db"
                definitions = dict(ENVIRONMENTAL_COLUMNS)
                definitions[field] = field + " REAL"
                self._create_legacy_database(
                    path,
                    environmental_definitions=definitions
                )
                with patch.object(database, "DB_NAME", str(path)):
                    with self.assertRaisesRegex(
                        sqlite3.DatabaseError,
                        f"observations.{field}"
                    ):
                        database.initialize_database()

    def test_incorrect_environmental_ranges_are_rejected(self):
        incorrect_definitions = {
            "temperature_c": (
                "temperature_c REAL CHECK (temperature_c IS NULL OR "
                "(temperature_c >= -9.0 AND temperature_c <= 60.0))"
            ),
            "humidity_pct": (
                "humidity_pct REAL CHECK (humidity_pct IS NULL OR "
                "(humidity_pct >= 0.0 AND humidity_pct <= 99.0))"
            ),
            "rainfall_mm": (
                "rainfall_mm REAL CHECK (rainfall_mm IS NULL OR "
                "(rainfall_mm >= 1.0 AND rainfall_mm <= 500.0))"
            ),
        }
        for field, definition in incorrect_definitions.items():
            with self.subTest(field=field):
                path = Path(self.temporary_directory.name) / f"wrong_{field}.db"
                definitions = dict(ENVIRONMENTAL_COLUMNS)
                definitions[field] = definition
                self._create_legacy_database(
                    path,
                    environmental_definitions=definitions
                )
                with patch.object(database, "DB_NAME", str(path)):
                    with self.assertRaisesRegex(
                        sqlite3.DatabaseError,
                        f"observations.{field}"
                    ):
                        database.initialize_database()

    def test_expected_check_text_in_default_string_is_rejected(self):
        path = Path(self.temporary_directory.name) / "check_in_default.db"
        definitions = dict(ENVIRONMENTAL_COLUMNS)
        definitions["temperature_c"] = "temperature_c REAL"
        expected_check = ENVIRONMENTAL_COLUMNS["temperature_c"].split(
            " REAL ",
            1
        )[1]
        self._create_legacy_database(
            path,
            environmental_definitions=definitions,
            notes_definition=(
                "notes TEXT DEFAULT '" + expected_check + "'"
            )
        )

        with patch.object(database, "DB_NAME", str(path)):
            with self.assertRaisesRegex(
                sqlite3.DatabaseError,
                "observations.temperature_c"
            ):
                database.initialize_database()

    def test_expected_check_text_in_comment_is_rejected(self):
        path = Path(self.temporary_directory.name) / "check_in_comment.db"
        definitions = dict(ENVIRONMENTAL_COLUMNS)
        expected_check = ENVIRONMENTAL_COLUMNS["temperature_c"].split(
            " REAL ",
            1
        )[1]
        definitions["temperature_c"] = (
            "temperature_c REAL /* " + expected_check + " */"
        )
        self._create_legacy_database(
            path,
            environmental_definitions=definitions
        )

        with patch.object(database, "DB_NAME", str(path)):
            with self.assertRaisesRegex(
                sqlite3.DatabaseError,
                "observations.temperature_c"
            ):
                database.initialize_database()

    def test_expected_check_on_unrelated_column_is_rejected(self):
        path = Path(self.temporary_directory.name) / "check_on_notes.db"
        definitions = dict(ENVIRONMENTAL_COLUMNS)
        definitions["temperature_c"] = "temperature_c REAL"
        expected_check = ENVIRONMENTAL_COLUMNS["temperature_c"].split(
            " REAL ",
            1
        )[1]
        self._create_legacy_database(
            path,
            environmental_definitions=definitions,
            notes_definition="notes TEXT " + expected_check
        )

        with patch.object(database, "DB_NAME", str(path)):
            with self.assertRaisesRegex(
                sqlite3.DatabaseError,
                "observations.temperature_c"
            ):
                database.initialize_database()


class ConnectionFailureTests(unittest.TestCase):
    def test_connection_is_closed_if_foreign_key_enforcement_cannot_be_enabled(self):
        class DisabledForeignKeyConnection:
            def __init__(self):
                self.closed = False

            def execute(self, _statement):
                return self

            def fetchone(self):
                return (0,)

            def close(self):
                self.closed = True

        connection = DisabledForeignKeyConnection()
        with patch.object(database.sqlite3, "connect", return_value=connection):
            with self.assertRaisesRegex(
                sqlite3.OperationalError,
                "foreign-key enforcement"
            ):
                database.get_connection()
        self.assertTrue(connection.closed)


class DatabasePathTests(unittest.TestCase):
    def test_database_path_is_project_relative_and_independent_of_cwd(self):
        expected = Path(database.__file__).resolve().parent / "treeguard.db"
        self.assertEqual(Path(database.DB_NAME), expected)

        previous_directory = os.getcwd()
        with tempfile.TemporaryDirectory() as working_directory:
            try:
                os.chdir(working_directory)
                self.assertEqual(Path(database.DB_NAME), expected)
                self.assertNotEqual(Path(database.DB_NAME).parent, Path.cwd())
            finally:
                os.chdir(previous_directory)


if __name__ == "__main__":
    unittest.main()
