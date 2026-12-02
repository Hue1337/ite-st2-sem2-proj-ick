from pathlib import Path

import numpy as np


class FaceTemplateStore:
    # Zapisuje wzorzec biometryczny wskazanego użytkownika.
    def save(self, embedding, user_id: str) -> None:
        pass

    # Odczytuje wzorzec biometryczny wskazanego użytkownika.
    def load(self, user_id: str):
        pass

    # Sprawdza istnienie wzorca biometrycznego użytkownika.
    def exists(self, user_id: str) -> bool:
        pass
