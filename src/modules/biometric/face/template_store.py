import os
import tempfile
from pathlib import Path

import numpy as np

from .embedding_utils import normalize_embedding


class TemplateStoreError(RuntimeError):
    """Raised when a face template cannot be saved or loaded."""


class TemplateNotFoundError(TemplateStoreError):
    """Raised when no registered face template exists."""


class FaceTemplateStore:
    def __init__(
        self,
        path: Path = None,
        embedding_dimension: int = 512,
    ) -> None:
        if embedding_dimension <= 0:
            raise ValueError("Wymiar embeddingu musi być większy od zera.")
        project_root = Path(__file__).resolve().parents[3]
        self.path = Path(path) if path is not None else (
            project_root / "data" / "face" / "reference_embedding.npy"
        )
        self.embedding_dimension = embedding_dimension

    def save(self, embedding, user_id: str = "default") -> None:
        self._validate_user_id(user_id)
        vector = normalize_embedding(embedding)
        if vector.shape != (self.embedding_dimension,):
            raise ValueError(
                f"Wzorzec musi mieć {self.embedding_dimension} wymiarów."
            )

        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                prefix=self.path.name + ".",
                suffix=".tmp",
                dir=self.path.parent,
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                np.save(temporary_file, vector, allow_pickle=False)
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            temporary_path.replace(self.path)
        except OSError as exc:
            raise TemplateStoreError(
                f"Nie udało się zapisać wzorca twarzy w {self.path}: {exc}"
            ) from exc
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

    def load(self, user_id: str = "default") -> np.ndarray:
        self._validate_user_id(user_id)
        if not self.path.is_file():
            raise TemplateNotFoundError(
                f"Nie znaleziono wzorca twarzy: {self.path}"
            )

        try:
            embedding = np.load(self.path, allow_pickle=False)
        except (OSError, ValueError, EOFError) as exc:
            raise TemplateStoreError(
                f"Nie udało się odczytać wzorca twarzy z {self.path}: {exc}"
            ) from exc

        if (
            not isinstance(embedding, np.ndarray)
            or embedding.dtype.kind != "f"
            or embedding.shape != (self.embedding_dimension,)
            or not np.all(np.isfinite(embedding))
        ):
            raise TemplateStoreError(
                "Plik wzorca ma nieprawidłowy typ, kształt lub wartości."
            )

        norm = float(np.linalg.norm(embedding))
        if not np.isclose(norm, 1.0, atol=1e-3):
            raise TemplateStoreError("Wzorzec w pliku nie jest znormalizowany.")
        return embedding.astype(np.float32, copy=False)

    def exists(self, user_id: str = "default") -> bool:
        self._validate_user_id(user_id)
        return self.path.is_file()

    @staticmethod
    def _validate_user_id(user_id: str) -> None:
        if not isinstance(user_id, str) or not user_id:
            raise ValueError("Identyfikator użytkownika musi być niepustym tekstem.")
