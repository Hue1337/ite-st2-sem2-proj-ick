import cv2


class CameraError(RuntimeError):
    """Raised when the camera cannot provide a usable frame."""


class Camera:
    def __init__(self, device_index: int = 0) -> None:
        self.device_index = device_index
        self._capture = None

    def start(self) -> None:
        if self._capture is not None and self._capture.isOpened():
            return

        capture = cv2.VideoCapture(self.device_index)
        if not capture.isOpened():
            capture.release()
            raise CameraError(
                f"Nie można otworzyć kamery (urządzenie {self.device_index})."
            )
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        capture.set(cv2.CAP_PROP_FPS, 24)
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self._capture = capture

    def read_frame(self):
        if self._capture is None or not self._capture.isOpened():
            raise CameraError("Kamera nie jest uruchomiona.")

        success, frame = self._capture.read()
        if not success or frame is None:
            raise CameraError("Nie udało się odczytać obrazu z kamery.")
        return frame

    def stop(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.stop()
