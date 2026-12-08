# Step 10C - Dependency Audit and Reconciliation

## Environment

- Project: `C:\Users\nayan\TreeguardAi`
- Python: CPython 3.12.3
- Platform: Windows AMD64
- Environment: `.venv312`
- Environment executable: `C:\Users\nayan\TreeguardAi\.venv312\Scripts\python.exe`

No package installation or uninstallation was required.

## Existing declarations

Before reconciliation, `requirements.txt` contained:

- `streamlit`
- `pandas`

No `pyproject.toml`, `setup.py`, `setup.cfg`, or Pipfile dependency declarations were found at the project root.

## Application and test imports

Direct third-party application and test imports:

- `streamlit`
- `pandas`
- `numpy`
- `PIL` / Pillow
- `tensorflow`

Supporting/test imports include the Python standard library only. The migration-test environment also uses existing project modules and standard-library packages.

The following packages are installed but are not direct application or test imports:

- `scikit-learn`
- `scipy`
- `matplotlib`
- `seaborn`

They were not added to `requirements.txt` because direct runtime dependencies should remain explicit and neither scikit-learn nor the plotting packages are imported by the application or tests.

## Installed package versions

| Package | Installed version |
|---|---:|
| streamlit | 1.66.1 |
| pandas | 3.1.0 |
| numpy | 2.5.4 |
| pillow | 13.0.0 |
| tensorflow | 2.21.0 |
| keras | 3.15.1 |
| scikit-learn | 1.9.1 |
| scipy | 1.18.1 |
| pyarrow | 26.0.0 |

## Compatibility assessment

The existing `.venv312` package set passes `python -m pip check`.

Compatibility observations:

- TensorFlow 2.21.0 supplies and uses Keras 3.15.1.
- TensorFlow requires NumPy `>=1.26.0`; installed NumPy 2.5.4 satisfies it.
- TensorFlow requires H5py `>=3.11.0,<3.15.0`; installed H5py 3.14.0 satisfies it.
- TensorFlow requires Keras `>=3.12.0`; installed Keras 3.15.1 satisfies it.
- TensorFlow requires NumPy but TensorFlow does not require the separate Keras declaration at application level because application code accesses Keras through TensorFlow.
- Streamlit 1.66.1 requires NumPy `<3,>=1.25.0`, Pandas `<4,>=1.5.3`, and Pillow `<14,>=9.2.0`; installed versions satisfy these constraints.
- Pandas 3.1.0 is compatible with Python 3.12 and requires NumPy `>=2.0.2` for Python below 3.14; NumPy 2.5.4 satisfies it.
- SciPy 1.18.1 requires NumPy `<2.8,>=2.0.0`; NumPy 2.5.4 satisfies it.
- scikit-learn 1.9.1 requires NumPy `>=1.24.1` and SciPy `>=1.10.0`; installed versions satisfy those constraints.

No incompatible package pair was found. Native Windows TensorFlow CPU use is available; native Windows GPU use is not supported by TensorFlow 2.21.0.

## Changes made

`requirements.txt` was reconciled to list the directly imported application/test runtime dependencies and pin them to versions already proven in `.venv312`:

- `numpy==2.5.4`
- `pandas==3.1.0`
- `pillow==13.0.0`
- `streamlit==1.66.1`
- `tensorflow==2.21.0`

No Keras declaration was added because application code imports Keras through `tensorflow.keras`, and TensorFlow 2.21.0 declares and uses a compatible Keras dependency.

Justification:

- The previous file omitted NumPy, Pillow, and TensorFlow despite direct runtime use.
- Pinning the current working versions prevents a clean environment from selecting an untested major or incompatible package combination.
- Transitive dependencies remain resolved by package metadata.

## Verification commands and results

### Package consistency

Command:

```powershell
.\\.venv312\\Scripts\\python.exe -B -m pip check
```

Result: `No broken requirements found.`

### Key package imports

Command:

```powershell
.\\.venv312\\Scripts\\python.exe -B -c "import tensorflow, keras, numpy, pandas, PIL, sklearn, scipy, streamlit"
```

Result: all imports succeeded.

Actual versions:

- TensorFlow 2.21.0
- Keras 3.15.1
- NumPy 2.5.4
- Pandas 3.1.0
- Pillow 13.0.0
- scikit-learn 1.9.1
- SciPy 1.18.1
- Streamlit 1.66.1

### TensorFlow CPU smoke test

TensorFlow 2.21.0 loaded successfully, exposed one CPU device, and computed a one-element tensor addition successfully.

### Database initialization tests

Command:

```powershell
.\\.venv312\\Scripts\\python.exe -B -m unittest test_database_initialization
```

Result: `Ran 35 tests` and `OK`.

### Combined requested environmental tests

Command:

```powershell
.\\.venv312\\Scripts\\python.exe -B -m unittest test_database_initialization test_environmental_assessment test_environmental_observations test_leaf_classifier
```

Result: `Ran 67 tests` and `OK`.

## Protected assets

- `treeguard.db` was not initialized, migrated, or written.
- Dataset directories and files were not modified.
- Trained model files were not modified.
- Application source files were not modified.

Only `requirements.txt` and this report were created or changed.

Post-verification read-only hashes:

- `treeguard.db`: `6BAA10E0C1A06872816CECC0EF432267137E2F93DE5AC88D441B349B066783D7`
- `baseline_cnn_best.keras`: `529500D7BD5E1F94A2EE0BF2ACC633C7E1A55CA000238FF0F12B0D0AE426F856`
- Original dataset: 9,084 files; 0 SHA-256 mismatches against `prepared_dataset/manifest.csv`

## Remaining risks

- Exact upper-/minor-version pins may become maintenance-sensitive, but they currently reproduce the verified environment.
- TensorFlow native Windows GPU support is unavailable; CPU inference is the supported mode on this platform.
- Streamlit emitted dependency deprecation warnings during tests, but no test failures occurred.
