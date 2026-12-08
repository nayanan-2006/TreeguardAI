import unittest
from io import BytesIO

import numpy as np
from PIL import Image

from leaf_classifier import (
    predict_probabilities,
    preprocess_image,
    read_uploaded_image,
)


class FakeModel:
    def __init__(self, probabilities):
        self.probabilities = probabilities
        self.input_batch = None

    def predict(self, image_batch, verbose=0):
        self.input_batch = image_batch
        return np.asarray([self.probabilities], dtype=np.float32)


class LeafClassifierTests(unittest.TestCase):
    def test_uploaded_image_is_verified_and_converted_to_rgb(self):
        source = Image.new("RGBA", (16, 8), (20, 120, 40, 100))
        buffer = BytesIO()
        source.save(buffer, format="PNG")

        decoded = read_uploaded_image(buffer.getvalue())

        self.assertEqual(decoded.mode, "RGB")
        self.assertEqual(decoded.size, (16, 8))

    def test_corrupted_and_unsupported_uploads_are_rejected(self):
        with self.assertRaises(ValueError):
            read_uploaded_image(b"not an image")

        gif_buffer = BytesIO()
        Image.new("RGB", (4, 4)).save(gif_buffer, format="GIF")
        with self.assertRaises(ValueError):
            read_uploaded_image(gif_buffer.getvalue())

    def test_preprocessing_resizes_to_rgb_without_normalizing_twice(self):
        source = Image.new("RGBA", (12, 6), (0, 128, 255, 255))

        batch = preprocess_image(source)

        self.assertEqual(batch.shape, (1, 224, 224, 3))
        self.assertEqual(batch.dtype, np.float32)
        np.testing.assert_allclose(batch[0, 0, 0], [0, 128, 255])
        self.assertGreater(float(batch.max()), 1.0)

    def test_prediction_output_is_validated_and_keeps_three_classes(self):
        model = FakeModel([0.2, 0.3, 0.5])
        batch = np.zeros((1, 224, 224, 3), dtype=np.float32)

        probabilities = predict_probabilities(model, batch)

        self.assertEqual(probabilities.shape, (3,))
        self.assertAlmostEqual(float(probabilities.sum()), 1.0)
        self.assertIs(model.input_batch, batch)

    def test_invalid_probability_output_is_rejected(self):
        model = FakeModel([0.2, 0.3, 0.4])
        batch = np.zeros((1, 224, 224, 3), dtype=np.float32)

        with self.assertRaises(ValueError):
            predict_probabilities(model, batch)


if __name__ == "__main__":
    unittest.main()
