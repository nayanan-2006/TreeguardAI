# DATASET_AUDIT_REPORT.md

> **Reconciliation note:** This audit records the original source-dataset state
> before the prepared split was created. It correctly reports 9,084 original
> images and an exact duplicate pair, but statements that no held-out split
> existed describe the audit-time state. A prepared 9,083-image split with seed
> `20261202` now exists under `prepared_dataset/`.

## 1. Dataset location

### Primary likely dataset

- Absolute path: `C:\Users\nayan\TreeguardAi\dataset`
- This is the primary image dataset because it is the only project folder containing image files and it contains all three folders matching the intended class names: `Healthy`, `Alternaria`, and `Apple-Mosaic`.
- Total candidate dataset images: 9,084

### Other candidate locations

- `C:\Users\nayan\TreeguardAi\data`
  - Contains 7 non-image research/data files: 3 CSV files and 4 R files.
  - It contains no image files and is not a candidate leaf-image dataset.
- `C:\Users\nayan\TreeguardAi\images`: absent
- `C:\Users\nayan\TreeguardAi\train`: absent
- `C:\Users\nayan\TreeguardAi\validation`: absent
- `C:\Users\nayan\TreeguardAi\val`: absent
- `C:\Users\nayan\TreeguardAi\test`: absent
- No additional image-bearing candidate folders were identified outside `dataset`.

## 2. Folder structure

```text
C:\Users\nayan\TreeguardAi\dataset
|-- Alternaria
|-- Apple-Mosaic
`-- Healthy
```

The dataset has a flat, single-level class-folder hierarchy. No nested train, validation or test folders exist.

### Dataset contents

| Folder/class | Image count |
|---|---:|
| Alternaria | 2,523 |
| Apple-Mosaic | 4,038 |
| Healthy | 2,523 |
| **Total** | **9,084** |

No empty folders were found.

### Non-image files

- Dataset folder: 0 non-image files
- `data` folder: 7 non-image files
  - `df_height_nov2022.csv`
  - `df_study_details.csv`
  - `df_survival_nov2022.csv`
  - `height_asgr_nlms.r`
  - `height_nlm_functions.r`
  - `script_synthesisanalysis_asgr_mems.r`
  - `script_synthesisanalysis_mortality_models.r`

## 3. Image format distribution

Pillow-identified formats:

| Format | Count | Percentage |
|---|---:|---:|
| JPEG | 9,084 | 100.00% |

File extension distribution:

| Extension | Count |
|---|---:|
| `.jpeg` | 9,084 |

No JPG, PNG, BMP, TIFF, GIF or WebP files were identified in the primary dataset.

## 4. Image dimensions and modes

| Property | Result |
|---|---|
| Minimum dimensions | 256 x 256 |
| Maximum dimensions | 256 x 256 |
| Common dimensions | 256 x 256: 9,084 images |
| Dimension variants | 1 |
| Mode | RGB for all 9,084 images |
| Transparency images | 0 |
| Unusually small images, below 100 pixels in either dimension | 0 |

All measured images are therefore uniform in dimensions and colour mode.

## 5. Corrupt or unreadable images

- Pillow successfully opened and loaded: 9,084 images
- Corrupt/unreadable images: 0
- No unusual dimension or format sample was identified

This confirms readability under Pillow for the current files, but not semantic image quality or label correctness.

## 6. Duplicate-image findings

One exact duplicate group was found using SHA-256 file hashes:

- SHA-256: `1ee2d5139159b97f85197b6fa488231fa7738eb2b53d80b88b8e3dfb6b086df4`
- Count: 2
- Paths:
  - `dataset\Apple-Mosaic\lpu_rdp_m3831-aVDd5x.jpeg`
  - `dataset\Apple-Mosaic\lpu_rdp_m3831.jpeg`

Duplicate statistics:

- Duplicate groups: 1
- Files belonging to duplicate groups: 2
- Unique extra duplicates: 1

The duplicate pair is within the `Apple-Mosaic` class. No train/validation/test split exists, so there is no confirmed cross-split duplicate or cross-split leakage finding.

## 7. Class distribution

| Expected class/folder | Count | Percentage |
|---|---:|---:|
| Healthy | 2,523 | 27.77% |
| Alternaria | 2,523 | 27.77% |
| Apple-Mosaic | 4,038 | 44.45% |
| **Total** | **9,084** | **100.00%** |

Observations:

- All three intended class folders are present.
- Folder names exactly match the three intended labels.
- `Alternaria` and `Healthy` are equal in count.
- `Apple-Mosaic` has 1,515 more images than either minority class.
- Apple-Mosaic/Alternaria ratio: approximately 1.60:1.
- Apple-Mosaic/Healthy ratio: approximately 1.60:1.

The data is moderately imbalanced. It may bias training toward Apple-Mosaic unless stratified sampling or a justified class-weighting/balancing strategy is used during later development.

## 8. Train/validation/test split findings

- No `train`, `validation`, `val`, or `test` folders exist.
- The dataset is currently a single folder-per-class collection.
- No separate held-out validation or test split is present.
- Any future split must be created in a later development step.
- A split should be class-stratified and checked for duplicate-path or exact-hash overlap.

## 9. Environment compatibility

Inspection used the project `.venv312` environment.

Confirmed imports:

- Pillow: 13.0.0
- NumPy: 2.5.4

Both libraries needed for lightweight image inspection are importable. TensorFlow was not loaded or used.

## 10. Dataset suitability assessment

### Positive findings

- All three expected classes are present.
- The dataset contains 9,084 images.
- The smallest class has 2,523 images.
- All images are readable by Pillow.
- All images have uniform 256 x 256 RGB JPEG dimensions.
- No corrupt or transparency-containing images were found.
- No empty class folders were found.

### Limitations

- Apple-Mosaic is about 60% larger than either other class.
- One exact duplicate pair exists.
- No predefined train/validation/test split exists.
- Image-level semantic correctness and label quality were not audited.
- Duplicate detection used exact file hashes only, not perceptual similarity.
- No near-duplicate, visually altered-copy or metadata-analysis check was performed.
- Suitability for final training cannot be confirmed until label quality, duplicate/perceptual-overlap, source provenance and representative split performance are assessed.

### Overall assessment

The dataset is sufficient for a first experimental pipeline, subject to:

- stratification and held-out split design
- duplicate review
- class-imbalance handling
- later label-quality verification

It is not yet proven suitable for final production training.

## 11. Risks and limitations

- Data leakage risk is currently unknown because no split exists.
- The exact duplicate pair should be resolved before any split is finalized.
- The class folders appear to match the expected names, but the audit does not prove every image is correctly labeled.
- The uniform dimensions and format reduce preprocessing variability but do not establish label or source diversity.
- The 60% class-count difference may require evaluation metrics beyond accuracy.
- The external `data` folder contains unrelated tabular and R research data and should not be treated as training images.
- Pillow readability does not detect every possible corruption or encoding anomaly.

## 12. Recommended next steps

No preprocessing or model work should begin yet. Before it does:

1. Decide whether the two exact Apple-Mosaic duplicates should be removed or assigned to only one split.
2. Create deterministic, reproducible, class-stratified train/validation/test splits in a later approved stage.
3. Check exact duplicates and near duplicates across prospective splits before training.
4. Use controlled augmentation or class weighting only if justified by the final split.
5. Evaluate with per-class precision, recall, F1 and a held-out test set, not accuracy alone.
6. Review representative and ambiguous images for label correctness.
7. Do not reuse the unrelated `data` folder for leaf classification training.

## 13. Read-only and preservation verification

Audit operations were read-only:

- No dataset file was opened for visual modification or converted.
- No dataset file was moved, renamed, deleted or reorganized.
- No preprocessing or augmentation was performed.
- No model was trained.
- No project source file was modified.
- No database file was modified.

Before the audit, the original database SHA-256 was:

`C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9`

After the audit, the original database SHA-256 was recalculated as:

`C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9`

The database remained unchanged.

## 14. Files created during this audit

- `C:\Users\nayan\TreeguardAi\DATASET_AUDIT_REPORT.md`
