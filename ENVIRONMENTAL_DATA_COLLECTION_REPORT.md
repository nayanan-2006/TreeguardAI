# Environmental Data Collection Integration Report

## Scope

Environmental measurements were integrated into Health Monitoring using the
existing `observations` columns. No environmental risk scoring or disease-risk
thresholds were added.

## Files changed

- `database.py` — added input validation, parameterized observation insertion,
  and observation retrieval including the three environmental measurements.
- `app.py` — added optional inputs and validation feedback to the Health
  Monitoring form, and displays saved values in Recent Observations.
- `test_environmental_observations.py` — added isolated database and Streamlit
  regression tests.
- `ENVIRONMENTAL_DATA_COLLECTION_REPORT.md` — this report.

No schema, migration, model, dataset, classifier, or unrelated project files
were changed.

## Database behavior

`insert_observation` accepts `temperature_c`, `humidity_pct`, and
`rainfall_mm`. It validates each provided value and writes all fields using
parameterized SQL. Missing values are passed as Python `None`, which SQLite
stores as SQL `NULL`; they are not replaced with zero or empty strings.

`get_observations` retrieves the environmental columns together with the
existing health observation details. The database schema is not created,
altered, backfilled, or migrated by these functions.

Validation uses the documented input limits:

| Measurement | Accepted range |
|---|---:|
| Temperature (°C) | -10 to 60 |
| Relative humidity (%) | 0 to 100 |
| Rainfall (mm) | 0 to 500 |

These are data-entry limits, not scientifically established disease-risk
thresholds.

## Streamlit behavior

The Health Monitoring form now has an **Environmental Measurements
(Optional)** section. All three numeric inputs are blank by default and have
their units and accepted ranges displayed. Invalid values produce a
field-specific error; valid or missing measurements are saved with the
existing observation fields.

Recent Observations displays the values when recorded and **Not recorded**
when the database value is `NULL`. Rainfall's measurement period is not
inferred; the interface asks users to include it in the observation notes.

The Leaf Image Classification page and its prediction flow were not changed.

## Tests and verification

Command:

```powershell
C:\Users\nayan\TreeguardAi\.venv312\Scripts\python.exe -B -m unittest test_environmental_observations test_leaf_classifier
```

Result: **18 tests passed**.

Coverage includes:

- All three values, each value independently, and all values missing.
- Inclusive input boundaries and rejection below/above every documented
  range.
- The Health Monitoring form submitting entered values while leaving an
  optional measurement blank.
- Retrieval of environmental values and preservation of existing observation
  fields and historical rows.
- Blank optional inputs and `Not recorded` display.
- Access to all seven pages in Streamlit AppTest.
- Tree registration and maintenance-task creation on a temporary database
  copy.
- Existing leaf-classifier unit tests.

The test suite copied the database to temporary locations and inserted test
records only into those copies. No test records were written to `treeguard.db`.

Additional classifier smoke test: the saved model loaded and produced a finite
three-class output on one existing test image. Probabilities summed to 1.0.
The model SHA-256 remained
`529500D7BD5E1F94A2EE0BF2ACC633C7E1A55CA000238FF0F12B0D0AE426F856`.

The actual database SHA-256 was
`6BAA10E0C1A06872816CECC0EF432267137E2F93DE5AC88D441B349B066783D7`
before and after integration. Its schema, row counts, and historical
observations remained unchanged: 9 trees, 3 observations, and 2 maintenance
records. The three historical observations still have `NULL` for all
environmental fields. Integrity check returned `ok`; foreign-key check found
no violations.

## Warnings and limitations

- Streamlit AppTest emitted a bare-mode `ScriptRunContext` warning.
- Existing Streamlit `use_container_width` deprecation notices and a Pandas
  warning from Streamlit internals appeared during tests. They did not cause
  failures.
- TensorFlow emitted informational CPU/oneDNN and native-Windows GPU
  availability messages during the classifier smoke test; inference passed.
- The database has no separate rainfall-period field, so the period must be
  recorded in the observation notes when applicable.
- Existing historical environmental measurements remain unrecorded; no values
  were inferred or backfilled.

No risk assessment was performed.
