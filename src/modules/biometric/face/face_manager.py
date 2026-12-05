import numpy as np

from .camera import Camera
from .detector import FaceDetector
from .embedding_utils import normalize_embedding
from .enrollment import FaceEnrollment
from .recognizer import FaceRecognizer
from .template_store import FaceTemplateStore, TemplateNotFoundError
from .verifier import FaceVerifier


class FaceNotFoundError(RuntimeError):
    """Raised when a frame contains no face."""


class MultipleFacesError(RuntimeError):
    """Raised when a frame contains more than one face."""


class FaceManager:
    def __init__(
        self,
        camera: Camera = None,
        detector: FaceDetector = None,
        recognizer: FaceRecognizer = None,
        enrollment: FaceEnrollment = None,
        verifier: FaceVerifier = None,
        template_store: FaceTemplateStore = None,
    ) -> None:
        self.camera = camera if camera is not None else Camera()
        self.detector = detector if detector is not None else FaceDetector()
        self.recognizer = recognizer if recognizer is not None else FaceRecognizer()
        self.enrollment = (
            enrollment if enrollment is not None else FaceEnrollment(sample_count=20)
        )
        self.verifier = verifier if verifier is not None else FaceVerifier()
        self.template_store = (
            template_store if template_store is not None else FaceTemplateStore()
        )

    def initialize(self) -> None:
        self.detector.initialize()

    def detect_faces(self, frame: np.ndarray) -> list:
        return self.detector.detect(frame)

    def detect_face_geometry(self, frame: np.ndarray) -> list:
        return self.detector.detect_geometry(frame)

    def generate_embedding(
        self,
        frame: np.ndarray,
        detected_faces: list = None,
    ) -> np.ndarray:
        faces = (
            self.detect_faces(frame)
            if detected_faces is None
            else detected_faces
        )
        if not faces:
            raise FaceNotFoundError("Nie wykryto twarzy. Spójrz w kamerę.")
        if len(faces) > 1:
            raise MultipleFacesError(
                "W kadrze wykryto więcej niż jedną twarz. Pozostaw jedną osobę."
            )
        return self.recognizer.generate_embedding(faces[0])

    def register_user(self, samples: list) -> np.ndarray:
        reference_embedding = self.enrollment.register(samples)
        self.template_store.save(reference_embedding)
        return reference_embedding

    def verify_user(self, samples: list) -> tuple:
        if not self.template_store.exists():
            raise TemplateNotFoundError(
                "Brak wzorca twarzy. Najpierw zarejestruj użytkownika."
            )

        verification_embedding = FaceEnrollment(sample_count=5).register(samples)
        reference_embedding = self.template_store.load()
        return self.verifier.compare(verification_embedding, reference_embedding)
