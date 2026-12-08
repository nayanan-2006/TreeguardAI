import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

import database


PROJECT_ROOT = Path(__file__).resolve().parent
SOURCE_DATABASE = PROJECT_ROOT / "treeguard.db"
APP_PATH = PROJECT_ROOT / "app.py"
NAVIGATION_PAGES = [
    "Dashboard",
    "Register Tree",
    "Tree Registry",
    "Health Monitoring",
    "Maintenance Prioritization",
    "Maintenance Task Management",
    "Leaf Image Classification",
]


class TemporaryDatabaseCase(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.test_database = Path(self.temporary_directory.name) / "treeguard.db"

        source = sqlite3.connect(
            SOURCE_DATABASE.resolve().as_uri() + "?mode=ro",
            uri=True
        )
        destination = sqlite3.connect(str(self.test_database))
        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()

        self.original_database_name = database.DB_NAME
        database.DB_NAME = str(self.test_database)
        self.original_observations = self._fetch_all_observations()
        self.tree_id = self._fetch_tree_id()

    def tearDown(self):
        database.DB_NAME = self.original_database_name
        self.temporary_directory.cleanup()

    def _fetch_tree_id(self):
        conn = database.get_connection()
        try:
            return conn.execute(
                "SELECT tree_id FROM trees ORDER BY tree_id LIMIT 1"
            ).fetchone()[0]
        finally:
            conn.close()

    def _fetch_all_observations(self):
        conn = database.get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM observations ORDER BY observation_id"
            ).fetchall()
            return rows
        finally:
            conn.close()

    def _insert_observation(
        self,
        temperature_c=None,
        humidity_pct=None,
        rainfall_mm=None
    ):
        return database.insert_observation(
            self.tree_id,
            "2099-01-01",
            "Healthy",
            "Adequate",
            1,
            0,
            "Isolated environmental measurement test.",
            temperature_c=temperature_c,
            humidity_pct=humidity_pct,
            rainfall_mm=rainfall_mm
        )

    def _read_measurements(self, observation_id):
        conn = database.get_connection()
        try:
            return conn.execute(
                """
                SELECT temperature_c, humidity_pct, rainfall_mm
                FROM observations
                WHERE observation_id = ?
                """,
                (observation_id,)
            ).fetchone()
        finally:
            conn.close()


class EnvironmentalObservationDatabaseTests(TemporaryDatabaseCase):
    def test_saves_all_three_environmental_values(self):
        observation_id = self._insert_observation(21.5, 65.0, 4.2)

        self.assertEqual(
            self._read_measurements(observation_id),
            (21.5, 65.0, 4.2)
        )

    def test_saves_temperature_only(self):
        observation_id = self._insert_observation(18.0)

        self.assertEqual(
            self._read_measurements(observation_id),
            (18.0, None, None)
        )

    def test_saves_humidity_only(self):
        observation_id = self._insert_observation(humidity_pct=72.0)

        self.assertEqual(
            self._read_measurements(observation_id),
            (None, 72.0, None)
        )

    def test_saves_rainfall_only(self):
        observation_id = self._insert_observation(rainfall_mm=0.0)

        self.assertEqual(
            self._read_measurements(observation_id),
            (None, None, 0.0)
        )

    def test_saves_all_missing_measurements_as_sql_null(self):
        observation_id = self._insert_observation()

        self.assertEqual(
            self._read_measurements(observation_id),
            (None, None, None)
        )

    def test_accepts_inclusive_measurement_boundaries(self):
        observation_id = self._insert_observation(-10.0, 100.0, 500.0)

        self.assertEqual(
            self._read_measurements(observation_id),
            (-10.0, 100.0, 500.0)
        )

    def test_rejects_measurements_outside_database_ranges(self):
        invalid_values = (
            ("temperature_c", -10.1),
            ("temperature_c", 60.1),
            ("humidity_pct", -0.1),
            ("humidity_pct", 100.1),
            ("rainfall_mm", -0.1),
            ("rainfall_mm", 500.1),
        )

        for field, value in invalid_values:
            with self.subTest(field=field, value=value):
                label = {
                    "temperature_c": "Temperature",
                    "humidity_pct": "Relative humidity",
                    "rainfall_mm": "Rainfall",
                }[field]
                with self.assertRaisesRegex(ValueError, label):
                    self._insert_observation(**{field: value})

        self.assertEqual(
            len(self._fetch_all_observations()),
            len(self.original_observations)
        )

    def test_retrieves_measurements_and_preserves_existing_fields(self):
        self._insert_observation(14.5, 48.0, 0.0)

        observations = database.get_observations()
        retrieved = next(
            row for row in observations
            if row["observation_date"] == "2099-01-01"
        )

        self.assertEqual(retrieved["temperature_c"], 14.5)
        self.assertEqual(retrieved["humidity_pct"], 48.0)
        self.assertEqual(retrieved["rainfall_mm"], 0.0)
        self.assertEqual(retrieved["health_status"], "Healthy")
        self.assertEqual(retrieved["soil_moisture"], "Adequate")
        self.assertEqual(retrieved["watering_done"], 1)
        self.assertEqual(retrieved["damage_observed"], 0)
        self.assertEqual(
            len(self._fetch_all_observations()),
            len(self.original_observations) + 1
        )

    def test_historical_observations_remain_unchanged(self):
        self._insert_observation(20.0, 55.0, 1.0)

        current_rows = self._fetch_all_observations()
        self.assertEqual(
            current_rows[:len(self.original_observations)],
            self.original_observations
        )


class EnvironmentalObservationStreamlitTests(TemporaryDatabaseCase):
    def _run_app(self):
        previous_directory = os.getcwd()
        os.chdir(self.temporary_directory.name)
        try:
            app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        finally:
            os.chdir(previous_directory)
        return app

    def _count_rows(self, table):
        conn = database.get_connection()
        try:
            return conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
        finally:
            conn.close()

    def test_all_seven_existing_pages_remain_accessible(self):
        app = self._run_app()
        self.assertFalse(app.exception)

        for page in NAVIGATION_PAGES:
            with self.subTest(page=page):
                app.sidebar.radio[0].set_value(page)
                app.run()
                self.assertFalse(
                    app.exception,
                    msg=f"{page} raised an app exception."
                )

    def test_tree_registration_and_maintenance_submission_still_work(self):
        app = self._run_app()
        app.sidebar.radio[0].set_value("Register Tree")
        app.run()
        app.text_input[0].set_value("Temporary test tree")
        app.text_input[1].set_value("Temporary test location")
        app.form_submit_button[0].click()
        app.run()

        self.assertFalse(app.exception)
        self.assertEqual(self._count_rows("trees"), 10)

        app.sidebar.radio[0].set_value("Maintenance Prioritization")
        app.run()
        app.form_submit_button[0].click()
        app.run()

        self.assertFalse(app.exception)
        self.assertEqual(self._count_rows("maintenance"), 3)

    def test_health_form_saves_entered_and_blank_measurements(self):
        app = self._run_app()
        app.sidebar.radio[0].set_value("Health Monitoring")
        app.run()
        app.number_input[0].set_value(19.5)
        app.number_input[1].set_value(64.0)
        app.form_submit_button[0].click()
        app.run()

        self.assertFalse(app.exception)
        conn = database.get_connection()
        try:
            measurements = conn.execute(
                """
                SELECT temperature_c, humidity_pct, rainfall_mm
                FROM observations
                ORDER BY observation_id DESC
                LIMIT 1
                """
            ).fetchone()
        finally:
            conn.close()
        self.assertEqual(measurements, (19.5, 64.0, None))

    def test_health_monitoring_shows_missing_measurements_as_not_recorded(self):
        app = self._run_app()
        app.sidebar.radio[0].set_value("Health Monitoring")
        app.run()

        self.assertFalse(app.exception)
        self.assertEqual(len(app.number_input), 3)
        self.assertTrue(
            all(widget.value is None for widget in app.number_input)
        )
        displayed_tables = "\n".join(
            str(element.value) for element in app.dataframe
        )
        self.assertIn("Not recorded", displayed_tables)


if __name__ == "__main__":
    unittest.main()
