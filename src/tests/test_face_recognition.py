import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np

from modules.biometric.face.embedding_utils import normalize_embedding
from modules.biometric.face.detector import FaceDetector
from modules.biometric.face.enrollment import FaceEnrollment
from modules.biometric.face.face_manager import FaceManager
from modules.biometric.face.template_store import (
    FaceTemplateStore,
    TemplateNotFoundError,
    TemplateStoreError,
)
from modules.biometric.face.verifier import FaceVerifier


class EnrollmentAndVerificationTests(unittest.TestCase):
    def test_enrollment_averages_and_normalizes_twenty_samples(self):
        samples = [np.array([3.0, 4.0], dtype=np.float32) for _ in range(20)]

        reference = FaceEnrollment().register(samples)

        self.assertTrue(np.allclose(reference, [0.6, 0.8]))
        self.assertAlmostEqual(float(np.linalg.norm(reference)), 1.0, places=6)

    def test_enrollment_rejects_incomplete_sample_set(self):
        with self.assertRaisesRegex(ValueError, "dokładnie 20"):
            FaceEnrollment().register([np.array([1.0, 0.0]) for _ in range(19)])

    def test_verifier_returns_similarity_and_threshold_decision(self):
        verifier = FaceVerifier(threshold=0.8)

        same_score, same_match = verifier.compare([1.0, 0.0], [1.0, 0.0])
        other_score, other_match = verifier.compare([1.0, 0.0], [0.0, 1.0])

        self.assertAlmostEqual(same_score, 1.0)
        self.assertTrue(same_match)
        self.assertAlmostEqual(other_score, 0.0)
        self.assertFalse(other_match)

    def test_normalization_rejects_zero_and_non_finite_vectors(self):
        for value in ([0.0, 0.0], [float("nan"), 1.0]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_embedding(value)

    def test_manager_reuses_detected_faces_when_generating_embedding(self):
        face = object()
        detector = Mock()
        recognizer = Mock()
        recognizer.generate_embedding.return_value = np.array([1.0, 0.0])
        manager = FaceManager(detector=detector, recognizer=recognizer)

        result = manager.generate_embedding(
            np.zeros((10, 10, 3), dtype=np.uint8),
            detected_faces=[face],
        )

        detector.detect.assert_not_called()
        recognizer.generate_embedding.assert_called_once_with(face)
        self.assertTrue(np.array_equal(result, [1.0, 0.0]))

    def test_detector_geometry_returns_boxes_without_face_recognition(self):
        boxes = np.array([[10.0, 20.0, 50.0, 60.0, 0.99]], dtype=np.float32)
        landmarks = np.array([[[15.0, 25.0]] * 5], dtype=np.float32)
        detector_model = Mock()
        detector_model.detect.return_value = (boxes, landmarks)
        detector = FaceDetector()
        detector._analysis = SimpleNamespace(det_model=detector_model)

        geometry = detector.detect_geometry(
            np.zeros((80, 80, 3), dtype=np.uint8)
        )

        self.assertEqual(len(geometry), 1)
        self.assertTrue(np.array_equal(geometry[0][0], boxes[0, :4]))
        self.assertTrue(np.array_equal(geometry[0][1], landmarks[0]))
        detector_model.detect.assert_called_once()


class TemplateStoreTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "reference_embedding.npy"
        self.store = FaceTemplateStore(self.path, embedding_dimension=2)

    def tearDown(self):
        self.directory.cleanup()

    def test_save_and_load_round_trip_normalized_template(self):
        self.store.save([3.0, 4.0])

        self.assertTrue(self.store.exists())
        self.assertTrue(np.allclose(self.store.load(), [0.6, 0.8]))

    def test_invalid_save_does_not_replace_existing_template(self):
        self.store.save([1.0, 0.0])

        with self.assertRaisesRegex(ValueError, "2 wymiarów"):
            self.store.save([1.0, 0.0, 0.0])

        self.assertTrue(np.allclose(self.store.load(), [1.0, 0.0]))

    def test_load_reports_missing_and_malformed_templates(self):
        with self.assertRaises(TemplateNotFoundError):
            self.store.load()

        np.save(self.path, np.array([1.0, 0.0, 0.0], dtype=np.float32))
        with self.assertRaises(TemplateStoreError):
            self.store.load()


if __name__ == "__main__":
    unittest.main()
