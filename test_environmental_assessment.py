import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

import database
from environmental_assessment import (
    assess_latest_measurements,
    summarize_historical_coverage,
)


PROJECT_ROOT = Path(__file__).resolve().parent
SOURCE_DATABASE = PROJECT_ROOT / "treeguard.db"
APP_PATH = PROJECT_ROOT / "app.py"
NAVIGATION_PAGES = [
    "Dashboard",
    "Register Tree",
    "Tree Registry",
    "Health Monitoring",
    "General Environmental Condition Assessment",
    "Maintenance Prioritization",
    "Maintenance Task Management",
    "Leaf Image Classification",
]


class TemporaryAssessmentDatabaseCase(unittest.TestCase):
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
        conn = database.get_connection()
        try:
            self.tree_without_observations = conn.execute(
                """
                SELECT t.tree_id
                FROM trees AS t
                LEFT JOIN observations AS o ON o.tree_id = t.tree_id
                WHERE o.observation_id IS NULL
                ORDER BY t.tree_id
                LIMIT 1
                """
            ).fetchone()[0]
        finally:
            conn.close()

    def tearDown(self):
        database.DB_NAME = self.original_database_name
        self.temporary_directory.cleanup()

    def _insert_observation(
        self,
        observation_date,
        temperature_c=None,
        humidity_pct=None,
        rainfall_mm=None,
        tree_id=None
    ):
        conn = database.get_connection()
        try:
            cursor = conn.execute(
                """
                INSERT INTO observations (
                    tree_id, observation_date, health_status,
                    temperature_c, humidity_pct, rainfall_mm
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    tree_id or self.tree_without_observations,
                    observation_date,
                    "Healthy",
                    temperature_c,
                    humidity_pct,
                    rainfall_mm,
                )
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def _get_record(self, tree_id=None):
        target_tree_id = tree_id or self.tree_without_observations
        return next(
            record
            for record in database.get_environmental_assessment_data()
            if record["tree_id"] == target_tree_id
        )

    def _snapshot_database_records(self):
        conn = database.get_connection()
        try:
            return {
                table: conn.execute(
                    f"SELECT * FROM {table} ORDER BY 1"
                ).fetchall()
                for table in ("trees", "observations", "maintenance")
            }
        finally:
            conn.close()


class EnvironmentalAssessmentLogicTests(TemporaryAssessmentDatabaseCase):
    def test_tree_without_observations_has_insufficient_data_and_na(self):
        record = self._get_record()

        self.assertEqual(record["observation_count"], 0)
        self.assertEqual(
            assess_latest_measurements(record),
            {
                "status": "Insufficient Data",
                "recorded_count": None,
                "completeness": None,
            }
        )

    def test_observation_with_all_null_measurements_has_zero_completeness(self):
        self._insert_observation("2025-01-01")
        record = self._get_record()

        self.assertEqual(
            assess_latest_measurements(record),
            {
                "status": "No Environmental Measurements",
                "recorded_count": 0,
                "completeness": "0/3",
            }
        )

    def test_latest_observation_with_temperature_only_is_partial(self):
        self._insert_observation("2025-01-01", temperature_c=18.0)
        assessment = assess_latest_measurements(self._get_record())

        self.assertEqual(assessment["status"], "Partially Recorded")
        self.assertEqual(assessment["completeness"], "1/3")

    def test_latest_observation_with_two_measurements_is_partial(self):
        self._insert_observation(
            "2025-01-01",
            temperature_c=18.0,
            rainfall_mm=2.0
        )
        assessment = assess_latest_measurements(self._get_record())

        self.assertEqual(assessment["status"], "Partially Recorded")
        self.assertEqual(assessment["completeness"], "2/3")

    def test_latest_observation_with_all_measurements_is_available(self):
        self._insert_observation(
            "2025-01-01",
            temperature_c=18.0,
            humidity_pct=60.0,
            rainfall_mm=2.0
        )
        assessment = assess_latest_measurements(self._get_record())

        self.assertEqual(assessment["status"], "Measurements Available")
        self.assertEqual(assessment["completeness"], "3/3")

    def test_zero_values_are_recorded_measurements(self):
        self._insert_observation(
            "2025-01-01",
            temperature_c=0.0,
            humidity_pct=0.0,
            rainfall_mm=0.0
        )
        record = self._get_record()

        self.assertEqual(
            assess_latest_measurements(record)["completeness"],
            "3/3"
        )
        self.assertEqual(record["temperature_c"], 0.0)
        self.assertEqual(record["humidity_pct"], 0.0)
        self.assertEqual(record["rainfall_mm"], 0.0)

    def test_newer_incomplete_observation_is_not_filled_from_older_record(self):
        self._insert_observation(
            "2025-01-01",
            temperature_c=20.0,
            humidity_pct=50.0,
            rainfall_mm=4.0
        )
        self._insert_observation(
            "2025-02-01",
            humidity_pct=55.0
        )
        record = self._get_record()

        self.assertEqual(record["temperature_c"], None)
        self.assertEqual(record["humidity_pct"], 55.0)
        self.assertEqual(record["rainfall_mm"], None)
        self.assertEqual(
            assess_latest_measurements(record)["completeness"],
            "1/3"
        )

    def test_tied_dates_use_greatest_observation_id(self):
        first_id = self._insert_observation(
            "2025-03-01",
            temperature_c=10.0
        )
        second_id = self._insert_observation(
            "2025-03-01",
            humidity_pct=40.0
        )
        record = self._get_record()

        self.assertGreater(second_id, first_id)
        self.assertEqual(record["humidity_pct"], 40.0)
        self.assertIsNone(record["temperature_c"])

    def test_historical_counts_are_separate_from_latest_completeness(self):
        self._insert_observation(
            "2025-01-01",
            temperature_c=10.0,
            rainfall_mm=0.0
        )
        self._insert_observation(
            "2025-02-01",
            humidity_pct=0.0,
            rainfall_mm=1.0
        )
        self._insert_observation(
            "2025-03-01",
            temperature_c=12.0,
            humidity_pct=50.0,
            rainfall_mm=2.0
        )
        record = self._get_record()
        summary = summarize_historical_coverage(record)

        self.assertEqual(summary["observation_count"], 3)
        self.assertEqual(
            summary["measurement_counts"],
            {
                "temperature_c": 2,
                "humidity_pct": 2,
                "rainfall_mm": 3,
            }
        )
        self.assertEqual(summary["observations_with_any_measurement"], 3)
        self.assertEqual(summary["observations_with_all_measurements"], 1)

    def test_query_includes_every_tree_and_tree_without_observations(self):
        conn = database.get_connection()
        try:
            tree_count = conn.execute(
                "SELECT COUNT(*) FROM trees"
            ).fetchone()[0]
        finally:
            conn.close()
        records = database.get_environmental_assessment_data()

        self.assertEqual(len(records), tree_count)
        self.assertEqual(
            self._get_record()["observation_count"],
            0
        )

    def test_historical_coverage_for_no_observations_has_no_percentages(self):
        summary = summarize_historical_coverage(self._get_record())

        self.assertEqual(summary["observation_count"], 0)
        self.assertEqual(
            summary["measurement_counts"],
            {
                "temperature_c": 0,
                "humidity_pct": 0,
                "rainfall_mm": 0,
            }
        )
        self.assertNotIn("percentages", summary)

    def test_history_is_chronological_and_preserves_null_measurements(self):
        later_id = self._insert_observation(
            "2025-02-01",
            rainfall_mm=3.0
        )
        earlier_id = self._insert_observation(
            "2025-01-01",
            temperature_c=10.0
        )
        history = database.get_environmental_observation_history(
            self.tree_without_observations
        )

        self.assertEqual(
            [row["observation_id"] for row in history],
            [earlier_id, later_id]
        )
        self.assertIsNone(history[0]["humidity_pct"])
        self.assertIsNone(history[1]["temperature_c"])

    def test_assessment_queries_do_not_modify_database_records(self):
        self._insert_observation("2025-01-01", temperature_c=10.0)
        before = self._snapshot_database_records()

        database.get_environmental_assessment_data()
        database.get_environmental_observation_history(
            self.tree_without_observations
        )

        self.assertEqual(self._snapshot_database_records(), before)


class EnvironmentalAssessmentStreamlitTests(TemporaryAssessmentDatabaseCase):
    def _run_app(self):
        previous_directory = os.getcwd()
        os.chdir(self.temporary_directory.name)
        try:
            app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        finally:
            os.chdir(previous_directory)
        return app

    def test_all_eight_pages_remain_accessible_and_assessment_displays_missing(self):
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

        app.sidebar.radio[0].set_value(
            "General Environmental Condition Assessment"
        )
        app.run()
        displayed_tables = "\n".join(
            str(element.value) for element in app.dataframe
        )
        self.assertIn("Not recorded", displayed_tables)
        self.assertIn("N/A", displayed_tables)


if __name__ == "__main__":
    unittest.main()
