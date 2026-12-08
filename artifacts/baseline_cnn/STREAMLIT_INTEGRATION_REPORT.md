# Streamlit Image Classification Integration Report

## Summary

Added a "Leaf Image Classification" page to the existing Streamlit app. It
loads and uses the existing baseline CNN; it does not train, tune, or modify
the saved model. Existing navigation pages and database behavior are
preserved.

## Files inspected

- `app.py` - existing single-file Streamlit app and sidebar navigation.
- `database.py` - SQLite connection and `CREATE TABLE IF NOT EXISTS`
  initialization. No database changes were needed.
- `requirements.txt` and `test_app.py`.
- `artifacts/baseline_cnn/model_summary.txt`.
- `artifacts/baseline_cnn/class_mapping.json`.
- `artifacts/baseline_cnn/training_config.json`.
- `BASELINE_CNN_TRAINING_REPORT.md`.
- `artifacts/baseline_cnn/evaluation/TEST_EVALUATION_REPORT.md`.
- `artifacts/baseline_cnn/evaluation/evaluation_summary.json`.

The app previously exposed six sidebar-radio pages and had no file uploader
or image-classification flow. The saved model accepts `(None, 224, 224, 3)`
and returns `(None, 3)`. The verified class order is Healthy, Alternaria,
Apple-Mosaic.

## Files changed

- `app.py` - added the seventh navigation option, a lazily used cached model
  resource, upload/result UI, class scores, and the experimental-use
  disclaimer.
- `leaf_classifier.py` - added image validation, RGB preprocessing, model and
  mapping verification, and prediction-output validation.
- `test_leaf_classifier.py` - added focused unit tests for valid/corrupt
  uploads, preprocessing, and prediction validation.
- `artifacts/baseline_cnn/STREAMLIT_INTEGRATION_REPORT.md` - this report.

No dependency manifest, model, training configuration, evaluation result,
dataset image, or application database was modified.

## Image processing and prediction

1. The uploader accepts `.jpg`, `.jpeg`, and `.png`; Pillow verifies the file
   contents and decodes the image. Invalid or corrupted content is shown as a
   user-facing error.
2. Valid images are converted to RGB and resized to 224 x 224 using bilinear
   interpolation. The resulting input is a `float32` batch of shape
   `(1, 224, 224, 3)` with pixel values still in the `[0, 255]` range.
3. The existing model is loaded lazily and cached with Streamlit
   `cache_resource`. Its input/output shapes and the JSON class mapping are
   checked. The mapping must be exactly:
   - 0: Healthy
   - 1: Alternaria
   - 2: Apple-Mosaic
4. The model's existing `Rescaling(1/255)` layer performs normalization.
   The integration does not normalize the uploaded pixels a second time.
5. Prediction output must contain three finite, non-negative scores that sum
   approximately to one. The UI displays the predicted class, its model
   confidence score, and the scores for all three classes.

The score is a model output, not the probability that a tree biologically has
a disease. The result is experimental and is not a substitute for expert
assessment. Folder-derived class labels have not been independently
scientifically verified.

## Tests and results

- `.\.venv312\Scripts\python.exe -m unittest test_leaf_classifier.py -v`:
  **5 tests passed**.
- Python syntax compilation for `app.py`, `leaf_classifier.py`, and
  `test_leaf_classifier.py`: **passed**.
- Loaded the existing Keras model and checked input `(None, 224, 224, 3)`,
  output `(None, 3)`, and the exact mapping: **passed**.
- Ran the preprocessing and model on one existing test image from each class.
  All outputs had three finite scores summing approximately to one:
  - Healthy `lpu_rdp_h1.jpeg` -> Healthy
    (`[0.9851, 0.0149, 0.0000]`)
  - Alternaria `lpu_rdp_alt1002.jpeg` -> Alternaria
    (`[0.0188, 0.9687, 0.0125]`)
  - Apple-Mosaic `lpu_rdp_m1000.jpeg` -> Apple-Mosaic
    (`[0.0001, 0.0041, 0.9959]`)
- Corrupt image bytes and GIF content were rejected with `ValueError`; the
  uploader accepts only JPG/JPEG/PNG extensions and the Streamlit page
  displays a validation error for invalid content.
- End-to-end `AppTest` upload of `lpu_rdp_h1.jpeg` displayed a Healthy
  prediction, confidence metric, and three probability bars. A corrupt PNG
  upload displayed the validation error and caused no app exception.
- Streamlit `AppTest` started the app, found all seven navigation choices,
  visited each page without app exceptions, and found the classifier uploader:
  **passed**.
- Started `streamlit run app.py` in a temporary working directory with a copy
  of the database; the Streamlit `/_stcore/health` endpoint returned HTTP 200
  and `ok`. The server and temporary copy were then removed.
- The app test used a temporary copy of `treeguard.db`; that copy was removed.
  The original database SHA-256 remained
  `C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9`.
- No training or validation images were used for integration checks; the
  three sample images came from the existing test split and were used only
  for inference, not tuning.

## Limitations and warnings

- The classifier supports only the three mapped classes and the existing
  trained model.
- The dataset's folder labels have not been scientifically confirmed, and
  test-set performance does not establish real-world field diagnostic
  performance.
- The reconciled `requirements.txt` now lists the directly used runtime
  packages Streamlit, Pandas, NumPy, Pillow, and TensorFlow at the verified
  `.venv312` versions. No packages were installed or upgraded during this
  integration check.
- Streamlit emitted deprecation warnings for the existing app's
  `use_container_width` arguments on existing pages. The app and all pages
  still ran successfully; those unrelated calls were not changed.
- AppTest emitted its expected bare-mode `ScriptRunContext` warning; the
  actual Streamlit server started and passed its HTTP health check.
- TensorFlow reported that native Windows GPU support is unavailable; the
  integration smoke test ran on CPU.

## Manual testing instructions

From PowerShell:

```powershell
Set-Location C:\Users\nayan\TreeguardAi
.\.venv312\Scripts\python.exe -m streamlit run app.py
```

In the app, select **Leaf Image Classification** in the sidebar and upload a
JPG, JPEG, or PNG leaf image. Check that the image, predicted class,
predicted-class score, and all three class-score bars appear. To test invalid
input handling, rename no files; instead, upload a corrupt image whose file
extension is `.jpg` or `.png` and verify that the app displays an error
without crashing.
