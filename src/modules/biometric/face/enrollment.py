import numpy as np

from .embedding_utils import normalize_embedding


class FaceEnrollment:
    def __init__(self, sample_count: int = 20) -> None:
        if sample_count <= 0:
            raise ValueError("Liczba próbek musi być większa od zera.")
        self.sample_count = sample_count

    def register(self, samples: list) -> np.ndarray:
        if len(samples) != self.sample_count:
            raise ValueError(
                f"Rejestracja wymaga dokładnie {self.sample_count} "
                f"poprawnych próbek; otrzymano {len(samples)}."
            )

        normalized_samples = [normalize_embedding(sample) for sample in samples]
        dimensions = {sample.shape for sample in normalized_samples}
        if len(dimensions) != 1:
            raise ValueError("Wymiary embeddingów próbek muszą być jednakowe.")

        mean_embedding = np.mean(normalized_samples, axis=0, dtype=np.float32)
        return normalize_embedding(mean_embedding)
