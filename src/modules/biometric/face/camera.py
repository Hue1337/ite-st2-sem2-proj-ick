import cv2


class Camera:
    # Uruchamia kamerę i inicjalizuje przechwytywanie obrazu.
    def start(self) -> None:
        pass

    # Pobiera i zwraca aktualną klatkę obrazu.
    def read_frame(self):
        pass

    # Zatrzymuje kamerę i zwalnia zajęte zasoby.
    def stop(self) -> None:
        pass
