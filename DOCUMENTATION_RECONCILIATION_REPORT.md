# Step 10D - Documentation Reconciliation Report

## 1. Documentation inventory

Project documentation was grouped into the following areas:

- Project overview and setup
- Database and migration design
- Environmental data collection and assessment
- Dataset audit, provenance, and split verification
- Model training and evaluation
- TensorFlow environment and dependencies
- Application integration and testing
- External research-dataset provenance

## 2. Documents inspected

Top-level project documents inspected:

- `readme.html`
- `README.md`
- `DATABASE_DESIGN.md`
- `DATABASE_AUDIT.md`
- `DATASET_AUDIT_REPORT.md`
- `DEPENDENCY_AUDIT_REPORT.md`
- `ENVIRONMENTAL_ASSESSMENT_IMPLEMENTATION_REPORT.md`
- `ENVIRONMENTAL_DATABASE_MIGRATION_REPORT.md`
- `ENVIRONMENTAL_DATA_COLLECTION_REPORT.md`
- `MIGRATION_CHECKLIST.md`
- `MIGRATION_TEST_REPORT.md`
- `TENSORFLOW_ENVIRONMENT_INVESTIGATION.md`
- `TRAINING_READINESS_REPORT.md`
- `BASELINE_CNN_TRAINING_REPORT.md`
- `ro-crate-metadata.json`

Nested project documents inspected:

- `artifacts/baseline_cnn/STREAMLIT_INTEGRATION_REPORT.md`
- `artifacts/baseline_cnn/evaluation/TEST_EVALUATION_REPORT.md`
- `audit_outputs/eda/DATASET_EDA_REPORT.md`
- `migration_test_environment/ENVIRONMENTAL_MIGRATION_TEST_REPORT.md`
- `prepared_dataset/SPLIT_VERIFICATION_REPORT.md`
- `prepared_dataset/INDEPENDENT_VERIFICATION_REPORT.md`

Supporting implementation references inspected:

- `app.py`
- `database.py`
- `environmental_assessment.py`
- `leaf_classifier.py`
- `requirements.txt`
- `artifacts/baseline_cnn/training_config.json`
- `artifacts/baseline_cnn/class_mapping.json`
- `prepared_dataset/manifest.csv`
- Relevant test modules

## 3. Discrepancies identified

### Database design

`DATABASE_DESIGN.md` mixed implemented behavior with a proposed expanded
schema. It could otherwise have been read as if `predictions`,
`risk_assessments`, `maintenance_status_history`, `schema_migrations`, and
the additional indexes already existed. A reconciliation banner now makes
the implemented/future boundary explicit.

### Dataset documentation

The dataset-audit report described the state before prepared splits existed.
Its "no future split" statements remained technically historical but could be
misread as current. A reconciliation note now identifies that state.

### Dependency documentation

The Streamlit integration report still said `requirements.txt` contained only
Streamlit and Pandas. It was updated to describe the reconciled direct runtime
dependencies.

### Environmental assessment integrity

The environmental-assessment report contained an unreproducible historical
statement that a dataset digest covered 9,086 files totaling 110,582,795 bytes.
This was replaced with the verified source-dataset inventory: 9,084 original
JPEG image files, reconciled exactly by path and SHA-256 against the 9,084-row
source manifest, with no source-file mismatches. The historical 9,086-file
digest is not used as evidence for the dataset inventory.

### Historical reports

Several reports contain database SHA-256 values from earlier stages. These
values remain valid as historical snapshots but could appear current. Explicit
reconciliation notes were added where ambiguity was likely, while historical
test results were preserved without rewriting.

### Split verification reports

`SPLIT_VERIFICATION_REPORT.md` retains its original verification-script FAIL
result. `INDEPENDENT_VERIFICATION_REPORT.md` later reconciled image files
separately from metadata and passed. A note now makes that relationship clear.

## 4. Changes made

- Added `README.md` as a central implementation overview and setup guide.
- Added reconciliation status to `DATABASE_DESIGN.md`.
- Added a split-time reconciliation note to `DATASET_AUDIT_REPORT.md`.
- Updated the dependency statement in `artifacts/baseline_cnn/STREAMLIT_INTEGRATION_REPORT.md`.
- Added a future/proposed-only note to `MIGRATION_CHECKLIST.md`.
- Added a snapshot warning to `TRAINING_READINESS_REPORT.md`.
- Corrected the dataset-integrity wording in `ENVIRONMENTAL_ASSESSMENT_IMPLEMENTATION_REPORT.md`.
- Added historical-snapshot/reconciliation notes to test and split reports where needed.
- Created this report.

No application source, tests, dependencies, database, dataset, manifest,
model, or model configuration/training file was edited.

## 5. Facts verified against implementation

### Application

The application is a Streamlit-based tree-health and environmental monitoring
app with navigation for:

- Dashboard
- Register Tree
- Tree Registry
- Health Monitoring
- General Environmental Condition Assessment
- Maintenance Prioritization
- Maintenance Task Management
- Leaf Image Classification

### Database

Read-only schema inspection found the user tables:

- `trees`
- `observations`
- `maintenance`

`sqlite_sequence` is an internal SQLite table. `PRAGMA integrity_check`
returned `ok`, and `PRAGMA foreign_key_check` returned no violations.

The environmental fields remain nullable REAL columns:

- `temperature_c`: -10 to 60
- `humidity_pct`: 0 to 100
- `rainfall_mm`: 0 to 500

The database path is resolved relative to `database.py`.
`get_connection()` enables foreign keys. `initialize_database()` creates missing
core tables and validates/upgrades missing environmental columns. No historical
environmental value is reconstructed or backfilled.

### Environmental assessment

Latest-measurement completeness is separate from image classification.
Statuses describe missing or recorded data:

- Insufficient Data
- No Environmental Measurements
- Partially Recorded
- Measurements Available

Completeness values are not tree-health, environmental-risk, or disease-risk
results. Missing values are not zero.

### Dataset

Manifest and filesystem reconciliation verified:

- Original dataset: 9,084 images
- Prepared dataset: 9,083 images
- One exact duplicate excluded
- Train: 6,358 images
- Validation: 1,363 images
- Test: 1,362 images
- Split seed: `20261202`
- Classes: Healthy, Alternaria, Apple-Mosaic

### Model

Verified model artifact:

- Path: `artifacts/baseline_cnn/baseline_cnn_best.keras`
- Input: `(None, 224, 224, 3)`
- Internal rescaling: 1/255
- Output: `(None, 3)`
- Class mapping: Healthy, Alternaria, Apple-Mosaic
- Test accuracy: 94.13%
- Macro F1: 0.9308
- Best validation accuracy: 94.35% at epoch 14

These are dataset-based metrics. No external or field validation is claimed.

### Dependencies

Verified `.venv312` environment:

- Python 3.12.3
- TensorFlow 2.21.0
- Keras 3.15.1
- NumPy 2.5.4
- Pandas 3.1.0
- Pillow 13.0.0
- Streamlit 1.66.1

`pip check` reports no broken requirements.

## 6. Unresolved issues

- Folder-derived image labels are not independently scientifically verified.
- The evaluation is dataset-based, not external or real-world field validation.
- Rainfall values do not include a dedicated measurement period in the database.
- Native Windows GPU support is unavailable; TensorFlow is documented as CPU-only.
- Proposed future database tables and indexes remain unimplemented.
- Some reports contain intentionally historical asset hashes or database states.
  The reconciliation notes distinguish those snapshots from current facts.

## 7. Files changed

### Created

- `README.md`
- `DOCUMENTATION_RECONCILIATION_REPORT.md`

### Modified

- `DATABASE_DESIGN.md`
- `DATASET_AUDIT_REPORT.md`
- `artifacts/baseline_cnn/STREAMLIT_INTEGRATION_REPORT.md`
- `MIGRATION_CHECKLIST.md`
- `TRAINING_READINESS_REPORT.md`
- `ENVIRONMENTAL_ASSESSMENT_IMPLEMENTATION_REPORT.md`
- `artifacts/baseline_cnn/evaluation/TEST_EVALUATION_REPORT.md`
- `prepared_dataset/INDEPENDENT_VERIFICATION_REPORT.md`
- `prepared_dataset/SPLIT_VERIFICATION_REPORT.md`

No other files were changed.

## 8. Verification results

Documentation references were checked against:

- Application source modules
- Read-only SQLite schema inspection
- Model configuration and class mapping
- Prepared-dataset manifest
- Existing model evaluation and training reports
- Existing test suite results
- Reconciled `requirements.txt`

Manifest-derived counts:

- 9,084 manifest rows
- 9,083 included rows
- 1 excluded duplicate row
- Train 6,358
- Validation 1,363
- Test 1,362

Combined relevant test verification from Step 10C:

- 67 tests run
- 67 tests passed

The documentation changes did not run migrations, database initialization,
package installation, model training, or dataset preparation.

## 9. Protected files and assets

Read-only post-documentation hashes:

- `treeguard.db`: `6BAA10E0C1A06872816CECC0EF432267137E2F93DE5AC88D441B349B066783D7`
- `baseline_cnn_best.keras`: `529500D7BD5E1F94A2EE0BF2ACC633C7E1A55CA000238FF0F12B0D0AE426F856`

The original dataset has 9,084 files. Per-file SHA-256 values match the
prepared-dataset manifest and 0 manifest mismatches were found.

Confirmed protected assets remain unchanged:

- `treeguard.db`
- `dataset/`
- `prepared_dataset/manifest.csv` and prepared-image files
- `artifacts/baseline_cnn/baseline_cnn_best.keras`
- Python application source files
- Test files
- `requirements.txt`
