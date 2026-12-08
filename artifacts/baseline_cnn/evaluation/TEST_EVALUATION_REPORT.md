# TreeGuard AI Test Evaluation Report

> **Reconciliation note:** Database and dataset hashes in this report record the
> state at the time of evaluation. They are historical measurements and must
> not be interpreted as the only supported current asset-hash values.

## Result

**Overall status: PASS**

This evaluation used only the untouched test split. The saved model was loaded without retraining or tuning. Each test image was predicted once in the successful recovery pass. An earlier inference pass completed but artifact writing failed; this recovery pass was authorized, and its outputs are the results reported here.

## Model and evaluation setup

- Model: `C:\Users\nayan\TreeguardAi\artifacts\baseline_cnn\baseline_cnn_best.keras`
- Model SHA-256 before/after: `529500D7BD5E1F94A2EE0BF2ACC633C7E1A55CA000238FF0F12B0D0AE426F856` / `529500D7BD5E1F94A2EE0BF2ACC633C7E1A55CA000238FF0F12B0D0AE426F856` (unchanged: **True**)
- Input/output shapes: `(None, 224, 224, 3)` / `(None, 3)`
- Class mapping: 0 = Healthy, 1 = Alternaria, 2 = Apple-Mosaic
- Device: CPU; batch size 32; RGB resized to 224 x 224.
- Preprocessing: saved model `Rescaling(1/255)` layer; no test augmentation or full-dataset caching.
- Test sample count: 1,362; class counts: Healthy 378, Alternaria 379, Apple-Mosaic 605.
- One prediction pass in this report; no training or validation images were accessed.

## Test metrics

- Overall test accuracy: **94.1263%** (1282/1362)
- Test sparse categorical cross-entropy loss: **0.165164**
- Correctly classified: 1282; incorrectly classified: 80.

| Class / average | Precision | Recall | F1-score | Support |
|---|---:|---:|---:|---:|
| Healthy | 0.8949 | 0.9233 | 0.9089 | 378 |
| Alternaria | 0.9141 | 0.8707 | 0.8919 | 379 |
| Apple-Mosaic | 0.9869 | 0.9967 | 0.9918 | 605 |
| macro avg | 0.9320 | 0.9302 | 0.9308 | 1362 |
| weighted avg | 0.9411 | 0.9413 | 0.9410 | 1362 |

Undefined precision/recall/F1 values are set to 0 (zero-division handling). All classes have test support.

## Confusion matrix

Rows are actual classes; columns are predicted classes.

| Actual \ Predicted | Healthy | Alternaria | Apple-Mosaic |
|---|---:|---:|---:|
| Healthy | 349 | 29 | 0 |
| Alternaria | 41 | 330 | 8 |
| Apple-Mosaic | 0 | 2 | 603 |

![Test confusion matrix](confusion_matrix.png)

![Per-class test metrics](per_class_metrics.png)

## Misclassification patterns

- Actual **Alternaria** predicted as **Healthy**: 41 image(s).
- Actual **Healthy** predicted as **Alternaria**: 29 image(s).
- Actual **Alternaria** predicted as **Apple-Mosaic**: 8 image(s).

Counts describe model outcomes only. Possible contributing factors include visual patterns, image backgrounds, dataset limitations, or label quality; these results do not establish a biological explanation.

## Integrity checks

- Test files evaluated: 1,362 unique paths; expected class counts matched: **True**.
- Model SHA-256 unchanged: **True**.
- Database SHA-256 before/after: `C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9` / `C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9`; expected `C7BF5FD24A6AB44D82205D8CAB8FFBDE7AF5E3B4FFDD743C6A76AC2A7B80B3A9`; integrity passed: **True**.
- No model, source dataset, prepared dataset, database, or application files were modified.

## Comparison with previous validation results

These are **test-set results**, distinct from the previous best validation accuracy of 94.35% and validation loss of 0.156878 at epoch 14. The test set was not used for training, model selection, or tuning. No post-test model changes were made.

## Limitations

- The dataset has only three folder-derived classes.
- Folder labels have not been independently scientifically verified.
- Results on this dataset do not establish real-world field diagnostic performance.
- No external dataset or field validation has been performed.
