# Final Integration Test Report

## Workflow status

- Step 10E: **COMPLETE — ACCEPTED**
- Acceptance: Final Integration Test Report reviewed and approved.
- Documented limitations and low-severity observations are accepted.
- Optional cleanup and repairs remain unauthorized.
- Step 11: **NOT AUTHORIZED**

## 1. Executive summary

The initial Step 10E audit found no critical or high-severity application
integration failure. The mandatory 67-test integration suite passed, read-only
database integrity and foreign-key checks passed, and protected database, model,
and manifest fingerprints remained unchanged.

The existing Streamlit test coverage exercises all eight navigation pages through
AppTest using temporary database copies. A direct model smoke test loaded the
saved model and produced finite three-class probabilities on a prepared test
image.

The audit identified no implementation defect requiring repair. Low-severity
cleanup items remain:

- Streamlit deprecated `use_container_width` usages produce warnings.
- Streamlit bare-mode and pandas deprecation warnings appear in test output.
- Native Windows GPU acceleration is unavailable for TensorFlow; CPU execution
  is the supported mode.
- `test_app.py` is a standalone Streamlit demo script rather than a unittest
  module, so it executes zero unittest cases.

No protected asset was modified, and no migration, package operation, model
training, or application repair was performed.

## 2. Environment and dependency information

- Python: CPython 3.12.3
- Interpreter: `C:\Users\nayan\TreeguardAi\.venv312\Scripts\python.exe`
- Platform: Windows AMD64
- TensorFlow: 2.21.0
- Keras: 3.15.1
- NumPy: 2.5.4
- Pandas: 3.1.0
- Pillow: 13.0.0
- Streamlit: 1.66.1
- `pip check`: `No broken requirements found`

The reconciled `requirements.txt` declares NumPy, Pandas, Pillow, Streamlit,
and TensorFlow. Native Windows TensorFlow GPU support is unavailable.

## 3. Pages and workflows inspected

All eight implemented navigation pages were inspected in `app.py` and exercised
through existing AppTest coverage:

1. Dashboard
2. Register Tree
3. Tree Registry
4. Health Monitoring
5. General Environmental Condition Assessment
6. Maintenance Prioritization
7. Maintenance Task Management
8. Leaf Image Classification

Source and test evidence was inspected for database initialization, tree and
observation operations, environmental assessment, maintenance, and leaf-image
classification.

## 4. Tests executed and exact results

### Mandatory integration suite

Command:

```powershell
.\\.venv312\\Scripts\\python.exe -B -m unittest test_database_initialization test_environmental_assessment test_environmental_observations test_leaf_classifier
```

Result:

```text
Ran 67 tests in 5.047s

OK
```

The suite emitted expected Streamlit bare-mode context, deprecated
`use_container_width`, and pandas deprecation warnings. These warnings did not
fail tests.

### Standalone test module check

Command:

```powershell
.\\.venv312\\Scripts\\python.exe -B -m unittest test_app
```

Result:

```text
Ran 0 tests
NO TESTS RAN
```

`test_app.py` contains a standalone Streamlit demo, not unittest test cases.
It therefore adds no separate automated test coverage.

### Test coverage by module

- `test_database_initialization.py`: 35 tests
- `test_environmental_assessment.py`: 14 tests
- `test_environmental_observations.py`: 13 tests
- `test_leaf_classifier.py`: 5 tests
- Total mandatory modules: 67 tests

### Direct model smoke test

The saved model loaded successfully with:

- Input shape: `(None, 224, 224, 3)`
- Output shape: `(None, 3)`
- Mapping: Healthy, Alternaria, Apple-Mosaic

Inference on prepared test image
`test\Healthy\lpu_rdp_h1.jpeg` produced:

- Predicted index: `0`
- Predicted class: `Healthy`
- Finite scores: true
- Probability sum: `1.0`
- Scores: `[0.9851455688476562, 0.014854343608021736, 9.954018764801731e-08]`

This direct result verifies model loading and an inference call. It is not a
claim of field diagnostic performance.

### Direct package smoke test

TensorFlow, Keras, NumPy, Pandas, Pillow, and Streamlit imports all succeeded.
TensorFlow exposed one CPU device and a direct CPU tensor operation passed.

## 5. Integration issues found

No Critical, High, or Medium implementation defects were found.

| Severity | Finding | Evidence |
|---|---|---|
| Low | Streamlit `use_container_width` deprecation warnings | Existing AppTest runs emit deprecation warnings for existing calls |
| Low | Pandas and bare-mode test warnings | Existing Streamlit/Pandas internals emit warnings; no test failures |
| Low | Native Windows TensorFlow GPU support unavailable | Runtime reports CPU-only operation |
| Low | `test_app.py` has no unittest methods | `python -m unittest test_app` ran zero tests |

No integration issue was identified that requires a repair authorization.

## 6. Severity classification

### Critical

None.

### High

None.

### Medium

None.

### Low

- Deprecation warnings
- CPU-only TensorFlow runtime
- Standalone demo script excluded from unittest coverage

## 7. Database and model integrity results

Before and after values were identical:

| Asset | Before | After | Result |
|---|---|---|---|
| `treeguard.db` | `6BAA10E0C1A06872816CECC0EF432267137E2F93DE5AC88D441B349B066783D7` | `6BAA10E0C1A06872816CECC0EF432267137E2F93DE5AC88D441B349B066783D7` | Unchanged |
| `baseline_cnn_best.keras` | `529500D7BD5E1F94A2EE0BF2ACC633C7E1A55CA000238FF0F12B0D0AE426F856` | `529500D7BD5E1F94A2EE0BF2ACC633C7E1A55CA000238FF0F12B0D0AE426F856` | Unchanged |
| Prepared manifest | `0C369E85293D127243280FBBC8E1EDE3D52BC374D26C05DBBE70761CF719F721` | `0C369E85293D127243280FBBC8E1EDE3D52BC374D26C05DBBE70761CF719F721` | Unchanged |

Read-only database verification:

- `PRAGMA integrity_check`: `ok`
- `PRAGMA foreign_key_check`: no violations
- Existing user tables: `maintenance`, `observations`, `trees`
- Internal table: `sqlite_sequence`
- Environmental REAL columns remain nullable:
  - `temperature_c`
  - `humidity_pct`
  - `rainfall_mm`

The original database was opened read-only for inspection and never passed to
`initialize_database()` for write-capable execution during this audit.

## 8. Dataset and manifest integrity results

- Original dataset images: 9,084
- Original JPEG images: 9,084
- Original class counts:
  - Healthy: 2,523
  - Alternaria: 2,523
  - Apple-Mosaic: 4,038
- Prepared included images: 9,083
- Prepared split counts:
  - Train: 6,358
  - Validation: 1,363
  - Test: 1,362
- Manifest rows: 9,084
- Included manifest rows: 9,083
- Excluded duplicate rows: 1

Verification results:

- Original manifest source paths exactly equal the original dataset disk paths.
- 0 original source SHA-256 mismatches.
- 9,083 prepared included paths exist.
- 0 prepared paths are missing.
- 0 prepared copy SHA-256 mismatches.

No dataset, prepared image, or manifest file was modified.

## 9. Known limitations

- The test split evaluation is dataset-based and not external or field validation.
- Folder-derived class labels are not independently scientifically verified.
- Predictions must not be presented as definitive diagnoses.
- Environmental completeness measures data availability, not tree health,
  environmental suitability, or disease risk.
- Missing rainfall measurement periods are not stored separately.
- Native Windows GPU inference is unavailable.
- Streamlit server startup against the original database was not executed;
  startup behavior was verified through AppTest with isolated databases.

## 10. Passed, failed, blocked, and not-tested checks

### Passed

- Mandatory 67-test integration suite
- Database initialization and schema validation tests
- Environmental observation save/retrieve/null/range tests
- All four environmental completeness statuses
- Latest-observation date and ID tie-breaking
- Historical observation coverage and no cross-observation filling
- Assessment query non-mutation
- All eight AppTest navigation pages
- Registration and maintenance behavior in temporary copies
- Foreign-key enforcement
- Leaf image upload validation and preprocessing unit tests
- Saved model load and direct CPU inference
- Protected database and model hash preservation
- Read-only database integrity and foreign-key checks
- Dataset and manifest path/hash reconciliation
- `pip check`

### Failed

None in the mandatory integration suites.

### Blocked

- Actual browser-server startup against `treeguard.db` was intentionally not
  executed because starting the application calls `initialize_database()` on
  its configured database and the audit prohibits a writable original-database
  connection.

### Not-tested

- Real browser-based visual interaction outside Streamlit AppTest
- External-device or field deployment
- External scientific validation of image labels or model predictions
- Native Windows GPU execution
- Real-world diagnostic performance
- Form submission through a live browser server; registration and other write
  workflows were tested through temporary databases and AppTest where supported

## 11. Recommended next actions

No repair is required for Step 10E audit findings.

Before final demonstration, an authorized implementation phase could optionally:

1. Replace deprecated `use_container_width=True` calls in `app.py`.
2. Remove or control the Pandas warning source if a warning-free demonstration
   is required.
3. Confirm the live Streamlit server with an explicitly isolated database
   copy in a future authorization phase.
4. Preserve the existing dataset and model limitations in viva explanations.

These are recommendations only. No implementation work is started by this
report.
