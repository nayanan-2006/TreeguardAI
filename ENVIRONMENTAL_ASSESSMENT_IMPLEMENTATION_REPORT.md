# Step 9E: Environmental Assessment Implementation Report

## Summary

Added a read-only General Environmental Condition Assessment page. It reports
recording completeness for the latest observation and historical measurement
coverage. It does not assess tree health or environmental suitability, predict
disease, calculate risk scores, or infer trends.

## Files created and modified

- `app.py` — added the assessment page to navigation and implemented summary,
  tree-wise, historical coverage, and observation-history views.
- `database.py` — added read-only tree assessment and dated observation-history
  queries. Both use `PRAGMA query_only = ON`; the history query parameterizes
  the selected tree ID.
- `environmental_assessment.py` — added pure helpers for latest-measurement
  status/completeness and separate historical coverage summaries.
- `test_environmental_assessment.py` — added isolated-copy database and
  Streamlit tests.
- `ENVIRONMENTAL_ASSESSMENT_IMPLEMENTATION_REPORT.md` — this report.

No schema, application data, model, or dataset files were changed.

## Assessment status logic

Only the latest observation is used for status. It is selected by
`observation_date` descending, then `observation_id` descending:

| Status | Condition | Completeness |
|---|---|---|
| Insufficient Data | No observation exists | N/A |
| No Environmental Measurements | Latest observation has three NULL environmental fields | 0/3 |
| Partially Recorded | Latest observation has one or two non-NULL environmental fields | 1/3 or 2/3 |
| Measurements Available | Latest observation has all three fields non-NULL | 3/3 |

Zero is treated as a recorded value. NULL is shown as **Not recorded** when an
observation exists. A tree with no observations displays N/A for latest
measurement values and completeness. Older observations are never used to fill
missing values in the latest observation.

## Database query and page behavior

The assessment query starts from `trees` and left-joins aggregate historical
counts and the latest observation, so registered trees without observations
remain in the result. It returns the latest date and measurements, observation
count, non-NULL counts for each environmental field, and counts of observations
with any or all three environmental measurements.

The page displays:

- Overall counts for all five requested coverage categories, shown against the
  total registered-tree denominator.
- A per-tree table with latest date, status, completeness, values, and
  historical observation count.
- Separate historical measurement counts with the observation count shown as
  the denominator; no percentages are calculated.
- A selectable tree history in chronological order, showing stored values
  without filling missing fields.
- The required explanation that the statuses describe measurement completeness
  only and do not indicate tree health, environmental suitability, or disease
  risk.

The page also notes that rainfall values may cover different periods because
the application has no dedicated rainfall-period field. It does not calculate
trends or make scientific interpretations.

## Tests and regression results

Executed with the requested interpreter and command:

```powershell
C:\Users\nayan\TreeguardAi\.venv312\Scripts\python.exe -B -m unittest test_environmental_assessment test_environmental_observations test_leaf_classifier
```

Result: **32 tests passed**.

Coverage includes all four latest-observation statuses, completeness values,
zero values, latest-date tie-breaking, no cross-observation filling,
historical counts, tree inclusion without observations, chronological history,
and record non-mutation. Streamlit tests visited all eight navigation pages.
Existing environmental observation, tree-registration, maintenance, and leaf
classifier tests also passed. Tests that write records use temporary database
copies.

Streamlit emitted bare-mode and deprecated-API warnings during UI tests; these
did not cause failures.

## Database, model, and dataset integrity

| Check | Before | After | Result |
|---|---|---|---|
| `treeguard.db` SHA-256 | `6BAA10E0C1A06872816CECC0EF432267137E2F93DE5AC88D441B349B066783D7` | `6BAA10E0C1A06872816CECC0EF432267137E2F93DE5AC88D441B349B066783D7` | Unchanged |
| CNN model SHA-256 | `529500D7BD5E1F94A2EE0BF2ACC633C7E1A55CA000238FF0F12B0D0AE426F856` | `529500D7BD5E1F94A2EE0BF2ACC633C7E1A55CA000238FF0F12B0D0AE426F856` | Unchanged |
| Original dataset inventory | 9,084 files | 9,084 files | Reconciled manifest reports confirm no source-file mismatches |

The original dataset inventory contains 9,084 `.jpeg` image files: 2,523
Healthy, 2,523 Alternaria, and 4,038 Apple-Mosaic. The source paths and
SHA-256 values reconcile exactly with the 9,084 rows in
`prepared_dataset/manifest.csv`, with no source-file mismatches. A historical
statement that a dataset digest covered 9,086 files totaling 110,582,795 bytes
is not reproducible from the retained evidence and is not used as evidence for
the dataset inventory.

The database still contains the four tables `maintenance`, `observations`,
`sqlite_sequence`, and `trees`, with 9 trees, 3 observations, and 2 maintenance
records. All three historical observations still have NULL for the environmental
fields.
`PRAGMA integrity_check` returned `ok`; `PRAGMA foreign_key_check` returned no
violations. The observation table retains its existing schema, including the
three nullable REAL environmental columns. No migration or database write was
performed.

## Known limitations

- Rainfall measurement periods are not stored separately, so rainfall values
  from different observations must not be assumed to cover equal durations.
- The application does not currently have enough measurement-period or
  sampling-frequency information to calculate defensible environmental trends.
- Statuses describe recorded-data completeness only; they are not scientific
  conclusions about the tree or its environment.

## Unfinished work

None for Step 9E.
