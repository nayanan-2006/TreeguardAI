# TreeGuard AI Training Readiness Report

> **Reconciliation note:** This report records a training-readiness snapshot.
> The database and environment hash values below describe that snapshot.
> The original database has since received its current environmental-schema
> migration and should be checked using the current read-only SHA-256 recorded
> in the reconciliation reports.

Final result: PASS

## Environment verification

- Python: 3.12.3
- Executable: `C:\Users\nayan\TreeguardAi\.venv312\Scripts\python.exe`
- Virtual environment: True
- TensorFlow: 2.21.0
- Keras: 3.15.1
- Keras backend: tensorflow
- NumPy: 2.5.4; h5py: 3.14.0; protobuf: 7.36.2; grpcio: 1.85.0; ml-dtypes: 0.6.0.

## TensorFlow CPU test

- Physical devices: ["PhysicalDevice(name='/physical_device:CPU:0', device_type='CPU')"]
- CPU available: True; CUDA/GPU devices: [].
- Matrix multiplication result: 10.0.
- No model, fit call, checkpoint, or model weights were created.

## Prepared dataset counts

| Split | Healthy | Alternaria | Apple-Mosaic | Total |
|---|---:|---:|---:|---:|
| train | 1766 | 1766 | 2826 | 6358 |
| validation | 379 | 378 | 606 | 1363 |
| test | 378 | 379 | 605 | 1362 |
| **Total** | **2523** | **2523** | **4037** | **9083** |

## Image dimensions and channels

- Measured dimensions: `{(256, 256): 9083}`.
- Original modes: `{'RGB': 9083}`.
- Images loaded and converted to RGB: 9083/9,083.
- Unreadable images: 0.

## Batch-loading test

- Requested class order: `['Healthy', 'Alternaria', 'Apple-Mosaic']`.
- Batch image shape: `(32, 224, 224, 3)`.
- Batch label shape: `(32,)`.
- Batch dtypes: images `<dtype: 'float32'>`, labels `<dtype: 'int32'>`.
- Observed integer label IDs: `[0]`; mapping: 0=Healthy, 1=Alternaria, 2=Apple-Mosaic.
- Batch values finite: `True`; pixel value range `0.0` to `255.0`.

## Dataset integrity

- Prepared image count: 9083; expected 9,083.
- Original dataset file count: 9084; expected 9,084.
- Original dataset inventory SHA-256: `921b6001e4ef27f09cd27bb77d916040068665620e70aa5a03dd663f3c7be9d1`; expected `921b6001e4ef27f09cd27bb77d916040068665620e70aa5a03dd663f3c7be9d1`.
- Original database SHA-256: `c7bf5fd24a6ab44d82205d8cab8ffbde7af5e3b4ffdd743c6a76ac2a7b80b3a9`; expected `c7bf5fd24a6ab44d82205d8cab8ffbde7af5e3b4ffdd743c6a76ac2a7b80b3a9`.

## Errors, warnings, and check results

Warnings:
- No GPU device is available; TensorFlow will run on CPU.

- [x] **Python interpreter:** 3.12.3 at C:\Users\nayan\TreeguardAi\.venv312\Scripts\python.exe; virtual environment=True.
- [x] **TensorFlow and Keras import:** TensorFlow 2.21.0; Keras 3.15.1; Keras backend=tensorflow.
- [x] **TensorFlow CPU device:** Physical devices: ["PhysicalDevice(name='/physical_device:CPU:0', device_type='CPU')"]; CPU devices: ["PhysicalDevice(name='/physical_device:CPU:0', device_type='CPU')"].
- [x] **TensorFlow CPU matrix multiplication:** Result=10.0; CPU device available=True.
- [x] **Train/validation/test directory accessibility:** All 3 split roots and all 9 expected class directories are present.
- [x] **Prepared dataset total and per-class counts:** Total=9083; per split/class: train/Healthy=1766, train/Alternaria=1766, train/Apple-Mosaic=2826, validation/Healthy=379, validation/Alternaria=378, validation/Apple-Mosaic=606, test/Healthy=378, test/Alternaria=379, test/Apple-Mosaic=605.
- [x] **Image dimensions and channels:** Dimensions={(256, 256): 9083}; source modes={'RGB': 9083}; RGB conversions=9083/9083.
- [x] **All prepared images load and convert to RGB:** 9083/9083 converted to RGB; unreadable=0.
- [x] **Batch shape and size:** images=(32, 224, 224, 3); labels=(32,); image dtype=<dtype: 'float32'>; label dtype=<dtype: 'int32'>.
- [x] **Batch values finite:** All batch image values finite=True; observed range=[0.000, 255.000].
- [x] **Class order and label encoding:** class_names=['Healthy', 'Alternaria', 'Apple-Mosaic']; integer IDs map 0=Healthy, 1=Alternaria, 2=Apple-Mosaic; batch label IDs=[0]. File-path/label cross-check=True.
- [x] **Original dataset count and inventory hash:** Files=9084; class counts={'Alternaria': 2523, 'Apple-Mosaic': 4038, 'Healthy': 2523}; inventory SHA-256=921b6001e4ef27f09cd27bb77d916040068665620e70aa5a03dd663f3c7be9d1; expected=921b6001e4ef27f09cd27bb77d916040068665620e70aa5a03dd663f3c7be9d1.
- [x] **Original database SHA-256:** Actual=c7bf5fd24a6ab44d82205d8cab8ffbde7af5e3b4ffdd743c6a76ac2a7b80b3a9; expected=c7bf5fd24a6ab44d82205d8cab8ffbde7af5e3b4ffdd743c6a76ac2a7b80b3a9.

## Training readiness conclusion

The existing `.venv312` environment is ready for a baseline CPU CNN training experiment, subject to future user approval to begin training. The environment is CPU-only; training performance was not benchmarked.
