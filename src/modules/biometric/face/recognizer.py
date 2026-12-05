import numpy as np

from .embedding_utils import normalize_embedding


class EmbeddingError(RuntimeError):
    """Raised when InsightFace does not return a usable face embedding."""


class FaceRecognizer:
    def generate_embedding(self, face) -> np.ndarray:
        embedding = getattr(face, "normed_embedding", None)
        if embedding is None:
            embedding = getattr(face, "embedding", None)
        if embedding is None:
            raise EmbeddingError("Model nie zwrócił embeddingu dla twarzy.")

        try:
            return normalize_embedding(embedding)
        except ValueError as exc:
            raise EmbeddingError(f"Niepoprawny embedding twarzy: {exc}") from exc
