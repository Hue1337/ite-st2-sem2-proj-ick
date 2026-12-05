import numpy as np

from .embedding_utils import normalize_embedding


class FaceVerifier:
    def __init__(self, threshold: float = 0.5) -> None:
        if not -1.0 <= threshold <= 1.0:
            raise ValueError("Próg podobieństwa musi należeć do zakresu [-1, 1].")
        self.threshold = float(threshold)

    def compare(self, embedding, reference_embedding) -> tuple:
        sample = normalize_embedding(embedding)
        reference = normalize_embedding(reference_embedding)
        if sample.shape != reference.shape:
            raise ValueError("Porównywane embeddingi muszą mieć jednakowy wymiar.")

        similarity = float(np.clip(np.dot(sample, reference), -1.0, 1.0))
        return similarity, similarity >= self.threshold

    def verify(self, embedding, reference_embedding) -> bool:
        return self.compare(embedding, reference_embedding)[1]
