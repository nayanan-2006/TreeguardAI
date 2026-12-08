import json
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError


PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_PATH = (
    PROJECT_ROOT
    / "artifacts"
    / "baseline_cnn"
    / "baseline_cnn_best.keras"
)
CLASS_MAPPING_PATH = (
    PROJECT_ROOT
    / "artifacts"
    / "baseline_cnn"
    / "class_mapping.json"
)
EXPECTED_CLASS_MAPPING = {
    "0": "Healthy",
    "1": "Alternaria",
    "2": "Apple-Mosaic",
}
IMAGE_SIZE = (224, 224)


def load_leaf_classifier():
    from tensorflow import keras

    with CLASS_MAPPING_PATH.open("r", encoding="utf-8") as mapping_file:
        class_mapping = json.load(mapping_file)

    if class_mapping != EXPECTED_CLASS_MAPPING:
        raise ValueError(
            "The saved class mapping does not match the expected class order."
        )

    model = keras.models.load_model(MODEL_PATH, compile=False)
    if tuple(model.input_shape) != (None, 224, 224, 3):
        raise ValueError(
            f"Unexpected model input shape: {model.input_shape}"
        )
    if tuple(model.output_shape) != (None, 3):
        raise ValueError(
            f"Unexpected model output shape: {model.output_shape}"
        )

    class_names = [
        class_mapping[str(index)]
        for index in range(len(EXPECTED_CLASS_MAPPING))
    ]
    return model, class_names


def read_uploaded_image(image_bytes):
    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image_format = image.format
            image.verify()
    except (
        Image.DecompressionBombError,
        OSError,
        UnidentifiedImageError,
    ) as error:
        raise ValueError(
            "Upload a readable JPG, JPEG, or PNG image."
        ) from error

    if image_format not in {"JPEG", "PNG"}:
        raise ValueError("The uploaded file content is not JPEG or PNG.")

    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image.load()
            return image.convert("RGB")
    except (
        Image.DecompressionBombError,
        OSError,
        UnidentifiedImageError,
    ) as error:
        raise ValueError(
            "The uploaded image is corrupted or cannot be decoded."
        ) from error


def preprocess_image(image):
    resized = image.convert("RGB").resize(
        IMAGE_SIZE,
        Image.Resampling.BILINEAR
    )
    pixels = np.asarray(resized, dtype=np.float32)

    if pixels.shape != (224, 224, 3):
        raise ValueError(
            f"Unexpected preprocessed image shape: {pixels.shape}"
        )

    return np.expand_dims(pixels, axis=0)


def predict_probabilities(model, image_batch):
    if image_batch.shape != (1, 224, 224, 3):
        raise ValueError(
            f"Unexpected model input batch shape: {image_batch.shape}"
        )

    probabilities = np.asarray(model.predict(image_batch, verbose=0))
    if probabilities.shape != (1, 3):
        raise ValueError(
            f"Unexpected model output shape: {probabilities.shape}"
        )

    probabilities = probabilities[0]
    if not np.isfinite(probabilities).all():
        raise ValueError("The model returned non-finite class scores.")
    if np.any(probabilities < 0) or not np.isclose(
        probabilities.sum(),
        1.0,
        atol=1e-5
    ):
        raise ValueError(
            "The model output is not a valid three-class probability vector."
        )

    return probabilities
