# Baseline CNN Training Report

Final status: PASS

## 1. Model architecture

Compact sequential CNN: input 224 x 224 x 3; rescale inputs by 1/255; Conv2D(16, 3 x 3, ReLU, same) + 2 x 2 max pooling; Conv2D(32, 3 x 3, ReLU, same) + 2 x 2 max pooling; Conv2D(64, 3 x 3, ReLU, same) + 2 x 2 max pooling; global average pooling; Dense(64, ReLU); Dropout(0.25); Dense(3, softmax).

## 2. Dataset splits and class counts

| Split | Healthy | Alternaria | Apple-Mosaic | Total |
|---|---:|---:|---:|---:|
| train | 1766 | 1766 | 2826 | 6358 |
| validation | 379 | 378 | 606 | 1363 |
| test | 378 | 379 | 605 | 1362 |

The test counts above come from the already-approved independent split verification. The test directory was not opened, loaded, or used for training, validation, tuning, or model selection. Only training and validation directories were accessed.

## 3. Training configuration

- Python: `3.12.3` at `C:\Users\nayan\TreeguardAi\.venv312\Scripts\python.exe`.
- TensorFlow: `2.21.0`; Keras: `3.15.1`.
- Device: CPU; no GPU configuration attempted.
- Image size: 224 x 224 x 3; RGB; model preprocessing rescales pixel values by 1/255 to [0,1].
- Batch size: 32; class order: `['Healthy', 'Alternaria', 'Apple-Mosaic']`.
- Optimizer: Adam (learning rate 0.001); loss: sparse categorical cross-entropy; metric: sparse categorical accuracy.
- Maximum epochs: 20; actual epochs completed: 18; random seed: 20261202.
- Data loading is batched from disk; no full-dataset caching or augmentation was used.
- EarlyStopping: monitor `val_loss`, patience 4, restore best weights.
- ModelCheckpoint: best full model by minimum `val_loss` in Keras `.keras` format.
- Training start: 2026-12-03T00:05:11+05:30.
- Training duration (model.fit only): 1390.91 seconds (23.18 minutes).

## 4. Epoch-by-epoch metrics

| Epoch | Training loss | Training accuracy | Validation loss | Validation accuracy |
|---:|---:|---:|---:|---:|
| 1 | 0.861833 | 0.598930 | 0.666545 | 0.704329 |
| 2 | 0.628852 | 0.705882 | 0.526227 | 0.750550 |
| 3 | 0.532134 | 0.763448 | 0.451820 | 0.790902 |
| 4 | 0.498523 | 0.778547 | 0.449548 | 0.809978 |
| 5 | 0.428882 | 0.810160 | 0.368310 | 0.848129 |
| 6 | 0.373103 | 0.835640 | 0.309737 | 0.865004 |
| 7 | 0.349000 | 0.848065 | 0.272851 | 0.865004 |
| 8 | 0.306194 | 0.868669 | 0.258728 | 0.893617 |
| 9 | 0.273695 | 0.886128 | 0.235466 | 0.890682 |
| 10 | 0.265472 | 0.889116 | 0.241090 | 0.876009 |
| 11 | 0.254195 | 0.893677 | 0.188330 | 0.928100 |
| 12 | 0.238999 | 0.903429 | 0.214119 | 0.919296 |
| 13 | 0.242256 | 0.900440 | 0.259283 | 0.894351 |
| 14 | 0.215460 | 0.910978 | 0.156878 | 0.943507 |
| 15 | 0.229832 | 0.907046 | 0.180856 | 0.926632 |
| 16 | 0.198435 | 0.921988 | 0.162499 | 0.941306 |
| 17 | 0.190218 | 0.925448 | 0.158141 | 0.936904 |
| 18 | 0.185782 | 0.929066 | 0.158714 | 0.934703 |

## 5. Best validation epoch and metrics

- Best checkpoint (minimum validation loss): epoch 14; validation loss 0.156878; validation accuracy 0.943507.
- Highest validation accuracy across completed epochs: epoch 14; 0.943507 (validation loss 0.156878).

## 6. Overfitting observations

- At the best-validation-loss epoch, training loss was 0.215460 and validation loss was 0.156878 (validation-minus-training gap -0.058582).
- Final completed epoch: training loss 0.185782, validation loss 0.158714. Training loss decreased from epoch 1, while validation loss was higher than its minimum after epoch 14.
- This pattern is consistent with some overfitting after the best validation epoch; the checkpoint preserves the minimum-validation-loss model.

## 7. Saved artifacts

- best_model: `C:\Users\nayan\TreeguardAi\artifacts\baseline_cnn\baseline_cnn_best.keras` - present
- history: `C:\Users\nayan\TreeguardAi\artifacts\baseline_cnn\training_history.csv` - present
- plot: `C:\Users\nayan\TreeguardAi\artifacts\baseline_cnn\training_curves.png` - present
- mapping: `C:\Users\nayan\TreeguardAi\artifacts\baseline_cnn\class_mapping.json` - present
- summary: `C:\Users\nayan\TreeguardAi\artifacts\baseline_cnn\model_summary.txt` - present
- config: `C:\Users\nayan\TreeguardAi\artifacts\baseline_cnn\training_config.json` - present
- Training report: `C:\Users\nayan\TreeguardAi\BASELINE_CNN_TRAINING_REPORT.md`.

## 8. Model reload and prediction verification

- Reloaded saved .keras model: True
- Model input shape: (None, 224, 224, 3)
- Model output shape: (None, 3)
- Three output classes: True
- Validation sample prediction shape: (32, 3)
- Probability values finite: True
- Probability sums approximately 1: True
- Validation sample size: 32

## 9. Errors, warnings, and limitations

- Errors: none
- Warnings:
  - No GPU device is available; training is CPU-only.
  - Keras warned that the `shuffle=True` fit argument is ignored for a `tf.data.Dataset`; the training dataset itself was shuffled with the fixed seed.
- No test accuracy or test metrics are reported; test data was reserved for a separate evaluation stage.
- Results are from one CPU baseline run and are subject to seed, software, and hardware variability.

## 10. Final status

**PASS**
