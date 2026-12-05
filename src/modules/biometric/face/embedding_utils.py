import numpy as np


def normalize_embedding(embedding) -> np.ndarray:
    try:
        vector = np.asarray(embedding, dtype=np.float32)
    except (TypeError, ValueError) as exc:
        raise ValueError("Embedding musi być poprawnym wektorem liczbowym.") from exc

    if vector.ndim != 1 or vector.size == 0:
        raise ValueError("Embedding musi być niepustym wektorem jednowymiarowym.")
    if not np.all(np.isfinite(vector)):
        raise ValueError("Embedding zawiera niepoprawne wartości.")

    norm = float(np.linalg.norm(vector))
    if norm == 0.0:
        raise ValueError("Embedding nie może być wektorem zerowym.")
    return vector / norm
