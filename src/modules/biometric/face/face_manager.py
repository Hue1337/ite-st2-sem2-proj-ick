from .camera import Camera
from .detector import FaceDetector
from .enrollment import FaceEnrollment
from .recognizer import FaceRecognizer
from .template_store import FaceTemplateStore
from .verifier import FaceVerifier


class FaceManager:
    # Koordynuje proces rejestracji twarzy użytkownika.
    def register_user(self):
        pass

    # Koordynuje proces weryfikacji tożsamości użytkownika.
    def verify_user(self) -> bool:
        pass
