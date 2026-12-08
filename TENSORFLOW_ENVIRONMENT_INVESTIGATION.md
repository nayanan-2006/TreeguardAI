# TensorFlow Environment Investigation

**Investigation date:** 2026-12-02  
**Scope:** Read-only environment diagnostics. No packages, source files, datasets, or databases were changed, and no model was trained.

## Summary

The previously preferred `.venv312` environment currently imports TensorFlow 2.21.0 and Keras 3.15.1 successfully. A CPU TensorFlow operation and a Keras layer call both completed. No exception or traceback occurred for those current `.venv312` tests.

Windows Code Integrity logs confirm that Windows Application Control (WDAC) blocked native TensorFlow `.pyd` extensions in earlier attempts, including an earlier attempt in `.venv312`. The current `.venv312` core CPU tests do not reproduce that failure, so the earlier block is not currently preventing the tested TensorFlow/Keras operations. This does not establish that every optional TensorFlow native extension is allowed.

The alternate `.venv` environment is less suitable: it uses Python 3.14.7 and TensorFlow 2.22.0rc0. Its TensorFlow import behavior was inconsistent across tests, and Keras import failed when Windows Application Control blocked `_pywrap_tfprof.pyd`.

## Environment details

### Preferred `.venv312`

- Python: **3.12.3**, 64-bit
- Executable: `C:\Users\nayan\TreeguardAi\.venv312\Scripts\python.exe`
- Virtual environment: Yes; base interpreter is under `C:\Users\nayan\AppData\Local\Programs\Python\Python312`
- OS: Windows 11, build 26200
- TensorFlow: **2.21.0**
- Keras: **3.15.1**
- NumPy: **2.5.4**
- h5py: **3.14.0**
- protobuf: **7.36.2**
- grpcio: **1.85.0**
- ml-dtypes: **0.6.0**
- `pip check`: `No broken requirements found.`

TensorFlow metadata declares Python `>=3.10`; Keras declares `>=3.11`. The installed TensorFlow requirements include NumPy `>=1.26.0`, h5py `>=3.11.0,<3.15.0`, protobuf `>=6.31.1,<8.0.0`, grpcio `>=1.24.3,<2.0`, and ml-dtypes `>=0.5.1,<1.0.0`. The installed Python and package versions satisfy those declared ranges.

### Alternate `.venv`

- Python: **3.14.7**, 64-bit
- Executable: `C:\Users\nayan\TreeguardAi\.venv\Scripts\python.exe`
- TensorFlow: **2.22.0rc0** (release candidate)
- `keras` distribution: not installed as a stable distribution; `keras-nightly` **3.16.0.dev2026102903** is installed
- NumPy: **2.5.4**
- h5py: **3.15.1**
- protobuf: **7.36.2**
- grpcio: **1.85.0**
- ml-dtypes: **0.6.0**
- PyTorch and JAX: not installed
- `pip check`: `No broken requirements found.`

Although TensorFlow metadata declares Python `>=3.10`, this environment uses a prerelease TensorFlow and nightly Keras. Windows Application Control blocks native extensions in this environment, so it is not a dependable alternative for this project.

## Import and runtime tests

### Current `.venv312` results

An isolated import test completed successfully:

- `import tensorflow`: **passed**, version 2.21.0
- `tf.config.list_physical_devices()`: found `/physical_device:CPU:0`
- `tf.sysconfig.get_build_info()`: `is_cuda_build=False`
- CPU matrix operation: **passed**, result `10.0`
- `import keras`: **passed**, version 3.15.1, backend `tensorflow`
- Calling a Keras `Dense` layer on a small in-memory tensor: **passed**, output shape `(2, 1)`

TensorFlow emitted a warning that GPU support is unavailable for native Windows TensorFlow versions `>=2.11`; the installed build is CPU-only. No model training was run.

There was **no current `.venv312` import error or traceback** to capture. The corresponding historical Windows Code Integrity event is described below.

### `.venv` alternate import results

The alternate environment produced inconsistent outcomes: one isolated TensorFlow import failed, while a later isolated TensorFlow import listed the CPU device successfully. Keras import failed. These results, combined with the Code Integrity events, mean that success from a top-level TensorFlow import alone should not be treated as proof that all native components work.

The complete traceback from the failing TensorFlow import was:

```text
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    import tensorflow as tf; print(tf.__version__); print(tf.config.list_physical_devices())
    ^^^^^^^^^^^^^^^^^^^^^^^
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\__init__.py", line 55, in <module>
    from tensorflow._api.v2 import compat
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\__init__.py", line 8, in <module>
    from tensorflow._api.v2.compat import v1
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\__init__.py", line 30, in <module>
    from tensorflow._api.v2.compat.v1 import compat
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\compat\__init__.py", line 8, in <module>
    from tensorflow._api.v2.compat.v1.compat import v1
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\compat\v1\__init__.py", line 47, in <module>
    from tensorflow._api.v2.compat.v1 import lite
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\lite\__init__.py", line 9, in <module>
    from tensorflow._api.v2.compat.v1.lite import experimental
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\lite\experimental\__init__.py", line 8, in <module>
    from tensorflow._api.v2.compat.v1.lite.experimental import authoring
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\lite\experimental\authoring\__init__.py", line 8, in <module>
    from tensorflow.lite.python.authoring.authoring import compatible # line: 263
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\lite\python\authoring\authoring.py", line 42, in <module>
    from tensorflow.lite.python import convert
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\lite\python\convert.py", line 27, in <module>
    from tensorflow.compiler.mlir.lite.python import wrap_converter
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\compiler\mlir\lite\python\wrap_converter.py", line 19, in <module>
    from tensorflow.compiler.mlir.lite.python import _pywrap_converter_api
ImportError: DLL load failed while importing _pywrap_converter_api: An Application Control policy has blocked this file.
```

The separate Keras import failed with this complete traceback:

```text
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    import keras; print("Keras",keras.__version__); print("Backend",keras.backend.backend())
    ^^^^^^^^^^^^
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\__init__.py", line 7, in <module>
    from keras import _tf_keras as _tf_keras
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\_tf_keras\__init__.py", line 1, in <module>
    from keras._tf_keras import keras
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\_tf_keras\keras\__init__.py", line 7, in <module>
    from keras import activations as activations
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\activations\__init__.py", line 7, in <module>
    from keras.src.activations import deserialize as deserialize
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\__init__.py", line 1, in <module>
    from keras.src import activations
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\activations\__init__.py", line 1, in <module>
    from keras.src.activations.activations import celu
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\activations\activations.py", line 1, in <module>
    from keras.src import backend
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\backend\__init__.py", line 1, in <module>
    from keras.src.backend.config import backend
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\backend\config.py", line 471, in <module>
    set_nnx_enabled(_NNX_ENABLED)
    ~~~~~~~~~~~~~~~^^^^^^^^^^^^^^
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\backend\config.py", line 257, in set_nnx_enabled
    from keras.src.backend.common import global_state
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\backend\common\__init__.py", line 2, in <module>
    from keras.src.backend.common.dtypes import result_type
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\backend\common\dtypes.py", line 5, in <module>
    from keras.src.backend.common.variables import standardize_dtype
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\backend\common\variables.py", line 11, in <module>
    from keras.src.utils.module_utils import tensorflow as tf
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\utils\__init__.py", line 1, in <module>
    from keras.src.utils.audio_dataset_utils import audio_dataset_from_directory
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\utils\audio_dataset_utils.py", line 4, in <module>
    from keras.src.utils import dataset_utils
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\utils\dataset_utils.py", line 10, in <module>
    from keras.src import tree
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\tree\__init__.py", line 1, in <module>
    from keras.src.tree.tree_api import assert_same_paths
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\tree\tree_api.py", line 13, in <module>
    from keras.src.tree import optree_impl as tree_impl
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\keras\src\tree\optree_impl.py", line 13, in <module>
    from tensorflow.python.trackable.data_structures import ListWrapper
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\__init__.py", line 55, in <module>
    from tensorflow._api.v2 import compat
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\__init__.py", line 8, in <module>
    from tensorflow._api.v2.compat import v1
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\__init__.py", line 30, in <module>
    from tensorflow._api.v2.compat.v1 import compat
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\compat\__init__.py", line 8, in <module>
    from tensorflow._api.v2.compat.v1.compat import v1
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\compat\v1\__init__.py", line 58, in <module>
    from tensorflow._api.v2.compat.v1 import profiler
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\_api\v2\compat\v1\profiler\__init__.py", line 8, in <module>
    from tensorflow.python.profiler.model_analyzer import Profiler # line: 121
  File "C:\Users\nayan\TreeguardAi\.venv\Lib\site-packages\tensorflow\python\profiler\model_analyzer.py", line 29, in <module>
    from tensorflow.python.util import _pywrap_tfprof as print_mdl
ImportError: DLL load failed while importing _pywrap_tfprof: An Application Control policy has blocked this file.
```

The traceback traversed the `keras-nightly` package and TensorFlow's compatibility/profiler imports before reaching the blocked extension. In `.venv312`, the stable Keras import and layer call succeeded.

## Application Control and likely cause

Read-only inspection of `Microsoft-Windows-CodeIntegrity/Operational` found Code Integrity events **3077** and **3033** identifying native TensorFlow extension files that did not meet Enterprise signing requirements or violated the configured policy:

- Earlier `.venv312` event: `tensorflow\python\client\_pywrap_tf_session.pyd`
- `.venv` events: `tensorflow\python\data\experimental\service\_pywrap_utils_exp.pyd`, `tensorflow\compiler\mlir\lite\python\_pywrap_converter_api.pyd`, and `tensorflow\python\util\_pywrap_tfprof.pyd`
- The recorded policy ID was `{0283ac0f-fff1-49ae-ada1-8a933130cad6}`.

### Confirmed findings

- Windows Application Control has blocked TensorFlow native `.pyd` modules in recorded attempts. The alternate environment's tracebacks explicitly say: `An Application Control policy has blocked this file.`
- Current `.venv312` imports TensorFlow and Keras and executes basic CPU operations successfully.
- `pip check` reports no broken dependency requirements in either environment.
- No PyTorch or JAX backend is installed.

### Likely cause and limitations

The earlier import failure is consistent with **Windows Application Control blocking particular native TensorFlow extensions**, not an ordinary missing-DLL message. The Code Integrity logs provide direct evidence for that cause. The `.venv312` core test currently succeeds, so the earlier failure is not reproducible for the operations tested. Optional TensorFlow features may still encounter a policy block; this investigation did not exercise every extension or API.

No evidence from the current tests points to Python 3.12 incompatibility or a declared NumPy/h5py/protobuf dependency conflict in `.venv312`. `pip check` and successful CPU operations support that assessment, but do not prove compatibility for every TensorFlow operation.

## CPU training and available alternatives

- **CPU training:** Technically available in `.venv312` based on successful TensorFlow CPU execution and a Keras layer call. Actual training, throughput, and memory use were not tested.
- **GPU:** No CUDA build or GPU device is available. TensorFlow reports that native Windows GPU support is unavailable for versions `>=2.11`.
- **Keras as an independent alternative:** Keras imports in `.venv312`, but its active backend is TensorFlow. It is not an independent backend here.
- **Other frameworks:** PyTorch and JAX are absent. The alternate `.venv` is not recommended because it uses Python 3.14 with prerelease TensorFlow/nightly Keras and has confirmed Application Control blocks.

## Recommended next action

Use the existing `.venv312` for any future approved CPU-based model work; do not switch to `.venv`. No environment changes are necessary to resolve the current basic CPU import test. If a later TensorFlow operation is blocked, request review by the authorized Windows administrator of the specific Code Integrity event and signing policy. Do not disable or bypass Application Control.

No package or environment changes have been made. Approval is required before any proposed environment change or policy-related remediation.
