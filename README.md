# TreeGuard AI

TreeGuard AI is a Streamlit application for recording and reviewing tree-health
and environmental observations. It combines a SQLite-backed monitoring
interface with a separate, experimental leaf-image classifier.

## Implemented features

- **Dashboard:** summaries of registered trees, observations, environmental
  recording completeness, maintenance activity, and a high-level health
  screening view.
- **Register Tree:** create a tree record with species, location, planting
  date, initial condition, and optional notes.
- **Tree Registry:** review registered trees and stored metadata.
- **Health Monitoring:** record observations, optional environmental
  measurements, soil moisture, watering and damage fields, and notes.
- **General Environmental Condition Assessment:** report latest measurement
  completeness and historical data availability for registered trees.
- **Maintenance Prioritization:** prioritize and create maintenance tasks.
- **Maintenance Task Management:** review tasks and update task status.
- **Leaf Image Classification:** upload a JPG, JPEG, or PNG leaf image and
  receive a three-class result from the saved baseline CNN.

Environmental completeness is not a tree-health score, environmental-risk
score, or disease diagnosis. Missing measurements are `NULL`; they are never
converted to zero or inferred from older observations.

## Database

The application uses a SQLite database resolved from
`C:\Users\nayan\TreeguardAi\treeguard.db` for the normal project configuration.
The path is constructed relative to `database.py`, and tests replace the
database name only for isolated temporary databases.

`database.initialize_database()` creates missing core tables and adds missing
environmental columns to an existing `observations` table. It validates the
existing schema and rejects incompatible environmental definitions. It does not
reconstruct historical measurements: existing rows have `NULL` values for
unavailable environmental fields.

Current tables:

| Table | Purpose |
|---|---|
| `trees` | Registered trees |
| `observations` | Health and optional environmental observations |
| `maintenance` | Maintenance tasks |

Environmental columns on `observations`:

| Column | SQLite type | Accepted range | NULL meaning |
|---|---|---|---|
| `temperature_c` | REAL | -10 to 60 inclusive | Not recorded |
| `humidity_pct` | REAL | 0 to 100 inclusive | Not recorded |
| `rainfall_mm` | REAL | 0 to 500 inclusive | Not recorded |

Foreign-key enforcement is enabled in `get_connection()` through
`PRAGMA foreign_keys = ON`. These ranges are application/database input guardrails,
not scientific environmental thresholds or disease-risk conclusions.

## Leaf-image model

- Model file: `artifacts/baseline_cnn/baseline_cnn_best.keras`
- Input: 224 x 224 x 3 RGB images
- Internal preprocessing: model `Rescaling(1/255)` layer
- Output: three class scores
- Classes: Healthy, Alternaria, Apple-Mosaic
- Test accuracy on the held-out dataset test split: 94.13%
- Macro F1 on the test split: 0.9308
- Best validation accuracy: 94.35% at epoch 14

These metrics are dataset-based evaluation results. No external dataset or field
validation has established real-world diagnostic performance. Predictions are
experimental classification suggestions, not definitive diagnoses.

## Dataset

The original leaf-image dataset contains 9,084 images. One exact
SHA-256 duplicate was excluded from the prepared dataset, leaving 9,083
prepared images.

| Split | Images |
|---|---:|
| Train | 6,358 |
| Validation | 1,363 |
| Test | 1,362 |
| **Prepared total** | **9,083** |

The prepared split uses seed `20261202` and preserves the classes Healthy,
Alternaria, and Apple-Mosaic. Provenance and split verification details are in
`prepared_dataset/manifest.csv` and the reports under `prepared_dataset/`.

## Setup

Use the existing project environment on Windows:

```powershell
cd C:\Users\nayan\TreeguardAi
.\.venv312\Scripts\python.exe -m pip install -r requirements.txt
.\.venv312\Scripts\python.exe -m streamlit run app.py
```

The reconciled [requirements.txt](requirements.txt) contains TensorFlow,
NumPy, Pandas, Pillow, and Streamlit versions already verified in
`.venv312`. Do not upgrade or replace packages unless a separate dependency
change is approved.

## Testing

Run the relevant suites with the project interpreter:

```powershell
.\.venv312\Scripts\python.exe -B -m unittest test_database_initialization test_environmental_assessment test_environmental_observations test_leaf_classifier
```

Tests involving database writes use temporary databases or isolated copies;
they do not open `treeguard.db` for application writes.

## Documentation

Implementation and historical verification reports are kept in project-root
Markdown files. Dataset verification artifacts are under `prepared_dataset/`
and `audit_outputs/eda/`. The documentation reconciliation report records
which statements describe current implementation and which remain historical
or proposed.
