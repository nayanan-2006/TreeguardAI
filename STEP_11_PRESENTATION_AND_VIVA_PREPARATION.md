# Step 11A: Presentation and Viva Preparation

## Purpose

This document prepares a technically accurate project presentation for TreeGuard
AI. It describes the implemented application, the verified model and dataset
results, the testing approach, and the project's limitations. It does not turn
planned ideas into implemented features.

Individual contribution details are intentionally marked for personalization.

---

## 1. Project overview

### Problem statement

Tree care information can be spread across observation records, maintenance
tasks, and environmental measurements. TreeGuard AI provides a local Streamlit
interface for registering trees, recording observations, reviewing environmental
measurement completeness, prioritizing rule-based maintenance, managing tasks,
and running an experimental three-class leaf-image classifier.

The two analytical areas are deliberately separate:

- Environmental assessment summarizes recorded measurement completeness.
- Leaf-image classification produces a saved-CNN class score for an uploaded
  apple leaf image.

Environmental results do not feed the CNN. CNN predictions do not alter
environmental assessments or maintenance records.

### Motivation

The project demonstrates how a local database application can combine:

- structured tree and maintenance data;
- optional environmental observations;
- missing-value handling;
- rule-based operational screening;
- a separate experimental image classifier;
- a reproducible Python environment and test suite.

### Project objectives

The implemented objectives are to:

1. register and review trees;
2. store health observations and optional environmental measurements;
3. preserve SQL `NULL` for unavailable environmental values;
4. report latest and historical environmental data availability;
5. support rule-based maintenance prioritization and task status management;
6. load and use a saved baseline CNN for experimental leaf-image classification;
7. test database behavior, Streamlit pages, environmental logic, and image
   preprocessing using temporary databases and AppTest.

The application is not a certified arboriculture system and does not provide
scientific environmental risk assessment or definitive disease diagnosis.

### Intended users and use cases

Possible users are students, project demonstrators, nursery or campus staff,
and researchers reviewing tree records. A typical workflow is:

1. register a tree;
2. record health observations and optional environmental values;
3. review the latest observation and data-completeness status;
4. inspect rule-based maintenance priority;
5. create or update a maintenance task;
6. optionally upload a leaf image for experimental classification.

Individual contribution to personalize:

- [Developer: describe own implementation and documentation work]

---

## 2. System architecture

### Application architecture

TreeGuard AI is a monolithic Streamlit application using local Python modules
and SQLite.

```text
Streamlit app.py
    ├── Database access and initialization
    │   └── database.py
    ├── Environmental completeness logic
    │   └── environmental_assessment.py
    └── Leaf-image preprocessing and inference
        └── leaf_classifier.py
            └── .keras CNN model

SQLite treeguard.db
    ├── trees
    ├── observations
    └── maintenance
```

### Mermaid architecture diagram

```mermaid
flowchart LR
    U[User] --> ST[Streamlit app.py]
    ST --> DBH[Database helpers database.py]
    ST --> EA[Environmental assessment environmental_assessment.py]
    ST --> LC[Leaf classifier leaf_classifier.py]
    DBH --> SQL[(SQLite treeguard.db)]
    SQL --> DBH
    LC --> IMG[Uploaded JPG, JPEG, or PNG]
    LC --> MODEL[baseline_cnn_best.keras]
    MODEL --> SCORES[Three softmax scores]
    SCORES --> ST
```

This diagram describes implemented components only. It does not include
prediction, risk-assessment, or migration tables that have only been proposed
in design documentation.

### Streamlit interface

`app.py` defines page configuration, navigation, forms, tables, charts,
messages, and task-status controls. It calls database and helper functions
rather than embedding all analysis in one module.

### SQLite database

`database.py` resolves `treeguard.db` beside the module file. It enables
foreign-key enforcement with `PRAGMA foreign_keys = ON`, creates missing core
tables, validates environmental columns, and can add missing environmental
columns to existing databases.

The database module also contains parameterized observation-insertion and
read-only assessment-history helpers.

### Environmental assessment module

`environmental_assessment.py` contains pure functions that convert an assessment
record into a completeness status and summarize historical measurement counts.
It does not calculate scientific risk or disease probability.

### Leaf-image classification module

`leaf_classifier.py`:

- loads the saved `.keras` model;
- verifies the class mapping;
- validates JPEG/PNG image content;
- converts images to RGB;
- resizes them to 224 x 224;
- creates a `(1, 224, 224, 3)` NumPy batch;
- validates model probability output.

The saved model itself applies the 1/255 rescaling layer.

### Component interaction

- Streamlit collects user input.
- Database functions execute parameterized SQLite operations.
- The environmental module reads result records and calculates completeness.
- The maintenance pages calculate rule-based screening scores and read/write task
  records.
- The classifier module preprocesses an uploaded image and validates the output
  of the saved CNN.

---

## 3. Feature explanations

### 3.1 Dashboard

The Dashboard shows:

- registered tree count;
- latest health-record count;
- rule-based count of trees needing attention;
- pending, overdue, and completed maintenance tasks;
- latest health distribution;
- latest warning-sign table.

The attention count applies simple conditions to the latest observation:

- health status is Poor or Critical;
- `damage_observed` is 1;
- soil moisture is Dry or Waterlogged.

This is displayed as recorded-data screening, not a diagnosis or ML prediction.

### 3.2 Register Tree

The page contains a form for species, location, planting date, initial condition,
and notes. Submission requires non-empty species and location. Planting date is
limited to today or earlier in the UI.

Successful submission inserts a row into `trees`.

### 3.3 Tree Registry

The registry lists tree ID, species, location, planting date, initial condition,
and notes in descending tree-ID order. It shows an information message when no
trees exist.

### 3.4 Health Monitoring

The page:

- requires at least one registered tree;
- lists registered trees by ID, species, and location;
- collects observation date, health status, soil moisture, watering, damage,
  and notes;
- accepts optional temperature, humidity, and rainfall values;
- validates measurement ranges;
- displays recent observations.

Optional missing values are stored as SQL `NULL`. Zero is retained as a recorded
value.

### 3.5 General Environmental Condition Assessment

The assessment page is read-only in its database helpers. It:

- includes registered trees with no observations;
- selects the latest observation by observation date descending and observation
  ID descending;
- reports four latest-observation statuses;
- reports 0/3 through 3/3 completeness;
- reports historical non-NULL counts separately;
- displays chronological stored observation history;
- explicitly states that completeness does not indicate health, environmental
  suitability, or disease risk.

### 3.6 Maintenance Prioritization

The page obtains the latest observation for each tree and calculates a
rule-based screening score:

- Critical health: +5
- Poor health: +4
- Fair health: +2
- Dry soil: +2
- Waterlogged soil: +2
- Damage observed: +3
- No health observation: +2

The priority is High at 6 or more, Medium at 3 to 5, and Low below 3. The page
also allows maintenance-task creation and lists existing tasks.

This is a rule-based operational screen, not an ML prediction or diagnosis.

### 3.7 Maintenance Task Management

The page lists tasks with species, location, task, priority, due date, status,
notes, and overdue information. Users can update an existing task status to
Pending, In Progress, or Completed.

### 3.8 Leaf Image Classification

The page accepts JPG, JPEG, or PNG uploads. It verifies the image, converts it
to RGB, resizes it, loads the cached saved model, and displays the predicted
class, confidence, and all three class scores.

The page warns that the result is experimental and not an expert diagnosis.

---

## 4. Database explanation

### Tables and relationships

The current database has three user tables:

| Table | Primary purpose |
|---|---|
| `trees` | Registered tree records |
| `observations` | Health observations and optional environmental values |
| `maintenance` | Maintenance tasks |

`sqlite_sequence` is an internal SQLite table and is not an application table.

The relationships are:

- one `trees` row -> many `observations` rows;
- one `trees` row -> many `maintenance` rows;
- `observations.tree_id` references `trees.tree_id`;
- `maintenance.tree_id` references `trees.tree_id`.

### Important columns

#### `trees`

- `tree_id`: integer primary key
- `species`: required text
- `location`: required text
- `planting_date`: required text
- `initial_condition`: required text
- `notes`: optional text

#### `observations`

- `observation_id`: integer primary key
- `tree_id`: required foreign key
- `observation_date`: required text
- `health_status`: required text
- `soil_moisture`: optional text
- `watering_done`: integer flag
- `damage_observed`: integer flag
- `notes`: optional text
- `temperature_c`: nullable REAL
- `humidity_pct`: nullable REAL
- `rainfall_mm`: nullable REAL

#### `maintenance`

- `maintenance_id`: integer primary key
- `tree_id`: required foreign key
- `task`: required text
- `priority`: required text
- `due_date`: optional text
- `status`: optional text with application values Pending, In Progress,
  Completed
- `notes`: optional text

### Foreign-key enforcement

`get_connection()` executes `PRAGMA foreign_keys = ON` and verifies that SQLite
reports foreign-key enforcement as enabled. If unavailable, it raises an
operational error and closes the connection.

The application should therefore reject invalid observation or maintenance
`tree_id` values according to SQLite foreign-key constraints.

### Environmental fields

| Field | Type | Accepted range | SQL meaning |
|---|---|---:|---|
| `temperature_c` | REAL | -10 to 60 inclusive | NULL = not recorded |
| `humidity_pct` | REAL | 0 to 100 inclusive | NULL = not recorded |
| `rainfall_mm` | REAL | 0 to 500 inclusive | NULL = not recorded |

The ranges are data-entry guardrails. They are not scientific disease-risk
thresholds.

### NULL handling

Python `None` is passed to SQLite and stored as SQL `NULL`. The application
never converts missing measurements to zero or copies older values into a newer
record.

Valid values of zero are recorded values, not missing values.

### Initialization behaviour

`initialize_database()`:

- creates missing core tables;
- adds missing environmental columns;
- validates column types, nullability, defaults, and CHECK constraints;
- commits only after validation succeeds;
- rolls back on an exception.

For an existing database, `initialize_database()` does not infer or backfill
historical environmental values.

---

## 5. Environmental assessment explanation

### Input measurements

The assessment uses temperature, humidity, and rainfall from observations.
Optional measurements are nullable.

### Validation and ranges

The application validates finite numeric values within:

- temperature: -10 to 60
- humidity: 0 to 100
- rainfall: 0 to 500

Zero is valid for humidity and rainfall. A NULL value means not recorded.

### Completeness statuses

| Status | Exact condition | Completeness |
|---|---|---|
| Insufficient Data | No observation exists | N/A |
| No Environmental Measurements | Latest observation exists, all three values are NULL | 0/3 |
| Partially Recorded | One or two latest values are non-NULL | 1/3 or 2/3 |
| Measurements Available | All three latest values are non-NULL | 3/3 |

### Latest-record selection

The database selects the latest observation with:

1. `observation_date` descending;
2. `observation_id` descending as the tie-breaker.

This prevents a newer incomplete observation from being silently filled from
older records.

### What it does

It reports:

- latest observation completeness;
- historical non-NULL measurement counts;
- observations containing any or all measurements;
- chronological stored observation history;
- trees that have no observations.

### What it does not conclude

It does not conclude:

- tree health;
- environmental suitability;
- environmental safety;
- disease risk;
- trends or causal relationships;
- scientific validity of environmental thresholds.

Rainfall periods are not stored separately, so rainfall values from different
observations should not automatically be treated as equivalent periods.

---

## 6. Machine learning explanation

### Dataset classes and provenance

The original image dataset contains:

- Healthy: 2,523
- Alternaria: 2,523
- Apple-Mosaic: 4,038
- Original total: 9,084 JPEG images

The labels are folder-derived. The project reports state that independent
scientific verification of the folder labels was not performed.

One exact SHA-256 duplicate pair was identified in Apple-Mosaic:

- suffixed copy excluded;
- unsuffixed canonical copy retained.

The exact duplicate pair is not assumed to represent a biological difference.

### Duplicate handling

The prepared dataset excludes only the approved exact duplicate copy and retains
the unsuffixed canonical file. The independent verification found no exact
SHA-256 duplicate across prepared splits.

No perceptual-similarity duplicates were selected for exclusion.

### Train, validation, and test split

Deterministic stratified split using seed `20261202`:

| Split | Healthy | Alternaria | Apple-Mosaic | Total |
|---|---:|---:|---:|---:|
| Train | 1,766 | 1,766 | 2,826 | 6,358 |
| Validation | 379 | 378 | 606 | 1,363 |
| Test | 378 | 379 | 605 | 1,362 |
| Prepared total | 2,523 | 2,523 | 4,037 | 9,083 |

One source Apple-Mosaic duplicate was removed before preparing the split.

The test directory was reserved and was not used for training, validation,
tuning, or model selection.

### CNN architecture

The saved compact sequential CNN is verified as:

1. Rescaling 1/255
2. Conv2D 16 filters, 3 x 3, ReLU, same padding
3. 2 x 2 max pooling
4. Conv2D 32 filters, 3 x 3, ReLU, same padding
5. 2 x 2 max pooling
6. Conv2D 64 filters, 3 x 3, ReLU, same padding
7. 2 x 2 max pooling
8. Global average pooling
9. Dense 64, ReLU
10. Dropout 0.25
11. Dense 3, softmax

The saved model summary records 27,939 parameters, all trainable.

### Input preprocessing

`read_uploaded_image()`:

- accepts content identified by Pillow as JPEG or PNG;
- rejects corrupt, unsupported, or other formats;
- converts supported images to RGB.

`preprocess_image()`:

- converts to RGB;
- resizes to 224 x 224;
- converts to `float32`;
- creates a `(1, 224, 224, 3)` NumPy batch.

The saved model applies `Rescaling(1/255)`. Application preprocessing does not
manually divide pixels by 255 again.

### Output interpretation

The model output is a three-element softmax vector:

- index 0: Healthy;
- index 1: Alternaria;
- index 2: Apple-Mosaic.

The highest score selects the displayed predicted class. The UI presents the
score as model confidence or predicted-class confidence, not a biological
probability of a definitive disease.

The values sum to approximately 1.0 and should be compared as softmax scores,
not expert diagnostic probabilities.

### Training configuration

Verified training settings include:

- Python 3.12.3
- TensorFlow 2.21.0
- Keras 3.15.1
- CPU
- 32 batch size
- 224 x 224 x 3 RGB input
- Adam learning rate 0.001
- sparse categorical cross-entropy
- maximum 20 epochs
- actual 18 epochs
- EarlyStopping monitoring validation loss with patience 4
- restore best weights
- seed 20261202
- no augmentation
- no full-dataset caching

The best validation checkpoint was epoch 14:

- validation accuracy: 94.35%;
- validation loss: 0.156878.

### Evaluation metrics

The held-out test split contained 1,362 images. Verified test results:

- test accuracy: 94.1263%;
- correct: 1,282;
- incorrect: 80;
- test loss: 0.165164;
- macro precision: 0.9320;
- macro recall: 0.9302;
- macro F1: 0.9308;
- weighted precision: 0.9411;
- weighted recall: 0.9413;
- weighted F1: 0.9410.

Per-class test F1 scores:

- Healthy: 0.908854;
- Alternaria: 0.891892;
- Apple-Mosaic: 0.991776.

The confusion matrix is:

| Actual \ Predicted | Healthy | Alternaria | Apple-Mosaic |
|---|---:|---:|---:|
| Healthy | 349 | 29 | 0 |
| Alternaria | 41 | 330 | 8 |
| Apple-Mosaic | 0 | 2 | 603 |

These are dataset-split results. They do not establish real-world field
diagnostic performance.

### Model limitations

- folder labels are not independently scientifically verified;
- a held-out dataset test is not external or field validation;
- image backgrounds and capture conditions may affect learned features;
- the project has only three folder-derived classes;
- one direct inference does not demonstrate evaluation performance;
- the model has no biological or expert diagnosis layer;
- output can be affected by image quality and domain shift.

---

## 7. Technology stack

| Technology | Use in this project | Why it is used |
|---|---|---|
| Python 3.12.3 | Runtime and testing | Verified in `.venv312` |
| Streamlit 1.66.1 | User interface | Rapid local web UI, forms, tables, charts, AppTest |
| SQLite | Local persistence | Lightweight relational storage for trees, observations, tasks |
| Pandas 3.1.0 | DataFrames and display | Reads SQL tables and prepares Streamlit tables/charts |
| NumPy 2.5.4 | Image arrays and model outputs | Forms image batches and validates probabilities |
| Pillow 13.0.0 | Image verification and conversion | Opens, verifies, converts, and resizes uploads |
| TensorFlow 2.21.0 | Saved CNN runtime | Loads and runs the `.keras` model on CPU |
| Keras 3.15.1 | Model layers and loading | Defines/loads the saved CNN; application loads it through TensorFlow |
| unittest | Automated regression tests | Covers database, environmental logic, observations, and classifier |
| Streamlit AppTest | Streamlit workflow tests | Runs app pages against temporary databases |
| SQLite PRAGMA | Integrity and foreign-key checks | Verifies records and referential enforcement |

The reconciled `requirements.txt` is the dependency declaration for the direct
runtime packages. It pins the versions verified in `.venv312`.

---

## 8. Demonstration plan

This is a planned sequence for an authorized live demonstration. It does not
require execution during preparation.

### Step 1: Project and environment

Show:

- project folder;
- `.venv312`;
- `README.md`;
- `requirements.txt`.

Explain that the app uses Python 3.12.3 and local SQLite.

### Step 2: Dashboard

Show registered-tree count, latest health records, attention count, task counts,
and the latest-health chart. Explain that dashboard screening indicators are
rules and recorded data, not diagnoses.

### Step 3: Register Tree

Use non-empty species and location values. Explain that planting date and
initial condition are captured and a parameterized insert writes to `trees`.

### Step 4: Tree Registry

Show that the newly registered tree appears with the stored fields.

### Step 5: Health Monitoring

Demonstrate:

- one observation with all environmental fields;
- one observation with a blank optional measurement;
- zero as a recorded value, if appropriate;
- invalid range rejection as the UI or test behavior.

Explain that missing values are SQL `NULL`, not zero.

### Step 6: Environmental Assessment

Show:

- latest observation status;
- completeness;
- trees without observations;
- historical measurement counts;
- chronological history.

State explicitly that completeness is data availability, not tree health or
disease risk.

### Step 7: Maintenance Prioritization

Explain the displayed priority score and reasons. Show that it is rule-based.
Create a maintenance task and show it in the task register.

### Step 8: Maintenance Task Management

Update a task status and show the count changes and overdue screen.

### Step 9: Leaf Image Classification

Upload a JPG, JPEG, or PNG sample. Show the model class, confidence, and
three class scores. Explain that the result is experimental and not an expert
diagnosis.

### Step 10: Verification summary

Mention:

- 67 relevant tests passed;
- database integrity and foreign-key checks passed;
- model and database hashes remained unchanged;
- dataset/manifest reconciliation passed;
- native Windows TensorFlow GPU support is unavailable;
- no external field validation was performed.

Do not claim that a live server startup was browser-tested during the audit.

---

## 9. Viva preparation

### Python and Streamlit

**Q: Why Streamlit?**

A: It provides a Python-native interface for forms, tables, charts, navigation,
and rapid local demonstration. It avoids separate frontend and backend
framework implementation.

**Q: Does Streamlit run application logic?**

A: Streamlit executes `app.py` and uses imported Python modules for database,
assessment, and classifier operations.

**Q: What is a rerun?**

A: Streamlit reruns the script after many widget interactions. The application
uses `st.rerun()` after successful writes so updated records appear.

### SQLite and database design

**Q: Why SQLite?**

A: It is local, lightweight, relational, and suitable for the project's
single-instance desktop-style application.

**Q: What is the database path?**

A: `database.py` resolves `treeguard.db` beside its own file. Tests can replace
`DB_NAME` and operate on temporary databases.

**Q: Why foreign-key enforcement?**

A: It prevents observations or maintenance tasks from referencing a nonexistent
tree. `get_connection()` enables it and verifies the PRAGMA result.

**Q: Why are environmental fields nullable?**

A: Their absence can represent a genuinely unrecorded measurement. SQL `NULL`
preserves missing data. Zero is a valid separate value.

**Q: Why is there no separate migration table now?**

A: The current database has only `trees`, `observations`, and `maintenance`;
`DATABASE_DESIGN.md` proposes migration infrastructure and additional future
tables. Those proposals are not implemented.

### OOP

**Q: Is this project object-oriented?**

A: It is primarily procedural and function/module based. Streamlit, SQLite
Row objects, Pandas objects, PIL images, NumPy arrays, and the Keras model are
objects used by the application, but the project does not have a major custom
domain-class hierarchy.

**Q: Where is encapsulation used?**

A: Responsibility is separated into modules:

- `app.py` for UI;
- `database.py` for persistence;
- `environmental_assessment.py` for completeness calculations;
- `leaf_classifier.py` for image preprocessing and model loading.

Tests use helper classes and temporary-database fixtures, but the application
architecture is not a custom OOP hierarchy.

### Data validation and missing values

**Q: How are invalid ranges handled?**

A: `validate_environmental_measurements()` converts values to floats, rejects
non-finite values and values outside the documented ranges, and raises a
field-specific `ValueError`.

**Q: How are missing observations handled?**

A: A tree with no observations is shown as Insufficient Data and N/A for latest
values. An observation with all environmental fields missing is 0/3.

**Q: Does the application calculate trends?**

A: No. The application shows chronological stored rows and counts, but it does
not infer trends or fill missing values.

### CNN and image preprocessing

**Q: What is the CNN input?**

A: A `(224, 224, 3)` RGB image batch.

**Q: Is preprocessing performed twice?**

A: No. The application resizes and converts to float pixels. The saved model
contains the 1/255 rescaling layer.

**Q: What is softmax?**

A: Softmax converts the final dense output into three non-negative scores that
sum to approximately 1.0. They are interpreted as model class scores, not
definitive biological probabilities.

**Q: What is global average pooling?**

A: It reduces each feature map to a spatial average before the dense output
layers.

**Q: How many parameters does it have?**

A: The saved model summary reports 27,939 parameters, all trainable.

### Model evaluation

**Q: What is the test accuracy?**

A: 94.1263% on the 1,362-image held-out test split.

**Q: What is the macro F1 score?**

A: 0.9308.

**Q: What was the best validation epoch?**

A: Epoch 14 with 94.35% validation accuracy and 0.156878 validation loss.

**Q: How does model inference differ from model evaluation?**

A: Inference is a prediction for one or a batch of images. Evaluation compares
predictions with held-out labels and computes accuracy, loss, precision, recall,
and F1 over the test set.

**Q: Can model output diagnose a real disease?**

A: No. Folder labels and test performance do not establish external or field
diagnostic validity.

### Dataset splitting and duplicate handling

**Q: Why is a split needed?**

A: To keep separate data for training, model selection, and final test
evaluation.

**Q: What seed was used?**

A: 20261202.

**Q: How were duplicates handled?**

A: The suffixed Apple-Mosaic duplicate was excluded and the unsuffixed canonical
copy retained. Independent verification found no cross-split exact-SHA-256
duplicates.

**Q: Why is Apple-Mosaic larger in the split?**

A: It contained more original source images: 4,038 before the duplicate
exclusion.

### Integration and testing

**Q: What is a unit test?**

A: A focused test of functions or classes. Examples include range validation,
preprocessing shape, or probability validation.

**Q: What is AppTest?**

A: Streamlit's testing interface runs app pages in a test context and verifies
navigation and UI behavior. The application test database is isolated.

**Q: What is an integration test?**

A: A test that combines multiple parts, such as database initialization,
observation insertion, and page data retrieval across the application.

**Q: What is a model smoke test?**

A: A limited runtime check that the model loads and returns a plausible output.
It does not calculate evaluation metrics or replace test-set evaluation.

**Q: How many tests passed?**

A: The final mandatory integration command ran 67 tests and passed.

**Q: Did `test_app.py` run tests?**

A: No. It is a standalone Streamlit demo script and the unittest discovery
command found zero test methods.

### Limitations and future scope

**Q: What are the main limitations?**

A:

- no external or field validation;
- folder-derived labels;
- no separate rainfall-period field;
- no scientific environmental thresholds;
- native Windows GPU support unavailable;
- live browser-server startup was not performed in the audit;
- some proposed database tables and indexes are not implemented.

**Q: What future improvements require separate authorization?**

A: Scientifically reviewed thresholds, field validation, additional data
collection, prediction persistence, external model validation, live-browser
verification, and optional warning cleanup are examples. They are proposals,
not current features.

---

## 10. Project limitations and future improvements

### Current limitations

1. The image classes are folder-derived and not independently scientifically
   verified.
2. Test accuracy is dataset-based and not field validation.
3. Environmental completeness does not quantify tree health or environmental
   safety.
4. Maintenance prioritization is a simple rule-based score.
5. Rainfall periods are not stored as dedicated observation metadata.
6. The database has no prediction or risk-assessment tables.
7. Native Windows TensorFlow GPU support is unavailable.
8. Live browser-server startup against the original database was deliberately
   not executed during Step 10E.
9. The standalone `test_app.py` adds no unittest coverage.
10. Streamlit `use_container_width` and other warnings appear in tests.

### Proposed future improvements

These items are not implemented:

- scientifically justified environmental thresholds;
- field-data collection and external model validation;
- dedicated rainfall measurement-period fields;
- persistent classifier results;
- a scientific risk-assessment module;
- maintenance status-history tracking;
- migration-version tracking;
- additional database indexes based on measured query needs;
- live-browser validation;
- deprecation-warning cleanup.

Future database proposals in `DATABASE_DESIGN.md` must not be described as
current database tables.

---

## 11. Two-minute project explanation

"TreeGuard AI is a local Streamlit application that combines tree and maintenance
record management with an experimental leaf-image classifier.

The application registers trees and stores observations in SQLite. An observation
can include health status, soil moisture, watering, damage, notes, and optional
temperature, humidity, and rainfall measurements. Missing measurements are
stored as SQL NULL and are never replaced with zero or copied from older
observations.

The application also calculates latest-observation environmental completeness
and historical measurement coverage. It has statuses for insufficient data,
no measurements, partial measurements, and all measurements available. This
module reports data availability only; it does not calculate disease risk or
tree-health suitability.

The maintenance module uses a transparent rule-based score to rank recent
recorded warning signs and allows task creation and status updates.

Separately, the classifier uses a saved TensorFlow/Keras compact CNN to classify
uploaded leaf images as Healthy, Alternaria, or Apple-Mosaic. Images are resized
to 224 by 224, RGB, and preprocessed through the model's rescaling layer.

The original dataset had 9,084 images, and one exact duplicate was removed
before creating 9,083 prepared images. On the held-out test split, the saved
model reached 94.1263% accuracy and 0.9308 macro F1. This is dataset-based
evaluation, not external field validation.

The 67 relevant database, environmental, Streamlit, and classifier tests pass.
Database integrity and foreign-key checks pass. The most important limitation
is that environmental completeness and model output must not be presented as
definitive health or scientific diagnoses."

Individual contribution to personalize:

- [Developer: replace this bracketed section with an accurate description of
  personal implementation, testing, or documentation work.]

---

## 12. Five-minute project explanation

"TreeGuard AI is a Python project that provides a local interface for tree-health
recording, environmental observation tracking, maintenance management, and
experimental leaf-image classification.

The user starts on a Dashboard that summarizes registered trees, recent health
records, rule-based attention indicators, and maintenance tasks. The app includes
registration and registry pages, a health-monitoring form, an environmental
completeness page, maintenance prioritization and task management, and a leaf
classifier.

SQLite provides persistence. The database has trees, observations, and
maintenance tables. Observation and maintenance rows reference trees through
foreign keys. The database module enables foreign-key enforcement and validates
the schema. The three environmental fields are nullable REAL values:
temperature from minus 10 to 60, humidity from 0 to 100, and rainfall from 0 to
500. These are data-entry ranges, not scientific thresholds.

Health observations store the health status, soil moisture, watering and damage
flags, notes, and optional environmental values. SQL NULL preserves missing
measurements. Zero is a valid measured value and is not confused with missing
data.

The environmental assessment module uses the latest observation selected by
observation date and observation ID. It reports one of four statuses:
Insufficient Data, No Environmental Measurements, Partially Recorded, or
Measurements Available. It also summarizes counts of historical recorded
measurements and displays the observation history. It does not infer missing
values, calculate trends, or classify tree health or environmental risk.

The maintenance module provides transparent rule-based prioritization based on
health status, soil moisture, damage, and absence of a health observation. It
allows creation and status updates for maintenance tasks. The priority score is
not a machine-learning prediction or confirmed diagnosis.

The image classifier is separate from all database assessment modules. It uses
a compact saved CNN trained on a prepared apple-leaf dataset. The original
dataset contained 9,084 JPEG images across Healthy, Alternaria, and Apple-Mosaic.
One exact duplicate was removed, resulting in 9,083 prepared images. A
deterministic split with seed 20261202 produced 6,358 training, 1,363 validation,
and 1,362 test images.

The CNN uses 224 by 224 RGB input, an internal rescaling layer, three
convolution/pooling stages, global average pooling, a dense layer, dropout, and
a three-class softmax output. Training used CPU, sparse categorical
cross-entropy, Adam with learning rate 0.001, batch size 32, and a maximum of
20 epochs. The best checkpoint was epoch 14 with 94.35% validation accuracy.

On the held-out test split, the model achieved 94.1263% accuracy and 0.9308
macro F1. Per-class F1 values were 0.9089 for Healthy, 0.8919 for Alternaria,
and 0.9918 for Apple-Mosaic. These results describe performance on this folder-
derived dataset. They do not prove real-world diagnostic performance or
independently verified scientific label quality.

The project uses Python 3.12.3 in `.venv312`, Streamlit, Pandas, NumPy, Pillow,
TensorFlow, and Keras. Testing covered database initialization and constraints,
environmental status logic, observation insertion and retrieval, Streamlit
navigation, maintenance workflows, and image preprocessing. The mandatory final
integration command ran 67 tests and passed. Read-only database integrity,
foreign-key checks, and protected asset hashes also passed.

Remaining limitations include no external field validation, no dedicated rainfall
period field, no diagnostic claim, no native Windows GPU acceleration, and no
implemented prediction-risk or status-history tables. The project should therefore
be presented as a verified local demonstration and experimental application, not
as a certified tree-health or disease-diagnostic system."

Individual contribution to personalize:

- [Developer: add accurate personal responsibilities and project contribution
  details.]

---

## 13. Claims to avoid

Do not use the following unsupported statements:

- "The app diagnoses tree diseases."
- "The environmental assessment determines whether a tree is healthy or safe."
- "Missing environmental values mean zero or the average of older observations."
- "The rainfall ranges are scientific risk thresholds."
- "The CNN is field-validated."
- "The CNN was tested externally."
- "94.13% accuracy proves the model is medically or biologically reliable."
- "Folder names scientifically prove the disease labels."
- "The app uses the environmental measurements to influence CNN classification."
- "The CNN output is a biological probability."
- "All eight pages were tested in a live browser server."
- "`test_app.py` contains passing unit tests."
- "The proposed `predictions`, `risk_assessment`, and status-history tables exist."
- "The original database had no environmental fields and still has no
  environmental fields."
- "Historical environmental values were reconstructed or backfilled."
- "The application provides expert or certified arborist recommendations."
- "Maintenance prioritization is an ML diagnosis."
- "A direct one-image prediction proves model accuracy."
- "Step 11 or repair work is complete when only Step 11A preparation is finished."

---

## 14. Unverified information

The following details could not be confirmed from source files or approved
reports:

- individual developer contribution percentages or ownership;
- exact live-browser interaction performance;
- external or field diagnostic validity;
- scientific validity of the folder-derived leaf labels;
- scientifically justified environmental thresholds;
- rainfall measurement periods;
- any real-world performance outside the dataset;
- detailed user demographic or field-user requirements;
- an implemented server deployment or cloud deployment;
- implemented future tables such as `predictions`, `risk_assessments`,
  `maintenance_status_history`, or `schema_migrations`;
- any claim that project data should be used for certified agricultural or
  veterinary decisions.

No unsupported value was substituted for these items.

---

## 15. Audit summary

### Files inspected

- `README.md`
- `app.py`
- `database.py`
- `environmental_assessment.py`
- `leaf_classifier.py`
- `test_database_initialization.py`
- `test_environmental_assessment.py`
- `test_environmental_observations.py`
- `test_leaf_classifier.py`
- `test_app.py`
- `requirements.txt`
- `DATABASE_DESIGN.md`
- `ENVIRONMENTAL_ASSESSMENT_IMPLEMENTATION_REPORT.md`
- `DOCUMENTATION_RECONCILIATION_REPORT.md`
- `FINAL_INTEGRATION_TEST_REPORT.md`
- `BASELINE_CNN_TRAINING_REPORT.md`
- `prepared_dataset/INDEPENDENT_VERIFICATION_REPORT.md`
- `prepared_dataset/SPLIT_VERIFICATION_REPORT.md`
- `artifacts/baseline_cnn/training_config.json`
- `artifacts/baseline_cnn/class_mapping.json`
- `artifacts/baseline_cnn/model_summary.txt`
- `artifacts/baseline_cnn/evaluation/evaluation_summary.json`
- `artifacts/baseline_cnn/evaluation/TEST_EVALUATION_REPORT.md`

### New document created

- `STEP_11_PRESENTATION_AND_VIVA_PREPARATION.md`

### Information that could not be verified

- Individual contributions
- Live browser-server deployment and interaction
- External field validity
- Scientific label correctness
- Scientifically justified environmental thresholds
- Rainfall sampling period
- Future proposed database features

### Protected assets and existing files

No protected or existing files were modified:

- `treeguard.db`
- original `dataset/`
- `prepared_dataset/manifest.csv`
- prepared dataset images
- CNN model and model artifacts
- `requirements.txt`
- application source files
- test files
- existing approved reports

The only file created for Step 11A is
`STEP_11_PRESENTATION_AND_VIVA_PREPARATION.md`.
