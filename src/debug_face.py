import sys
import threading
import time

import cv2
from PySide6.QtCore import QThread, QTimer, Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from modules.biometric.face.camera import CameraError
from modules.biometric.face.detector import ModelInitializationError
from modules.biometric.face.face_manager import (
    FaceManager,
    FaceNotFoundError,
    MultipleFacesError,
)
from modules.biometric.face.recognizer import EmbeddingError
from modules.biometric.face.template_store import TemplateNotFoundError


class CameraCaptureWorker(QThread):
    error_occurred = Signal(str)

    frame_interval = 1.0 / 24.0

    def __init__(self, camera) -> None:
        super().__init__()
        self.camera = camera
        self._stop_requested = threading.Event()
        self._frame_lock = threading.Lock()
        self._latest_frame = None

    def latest_frame(self):
        with self._frame_lock:
            if self._latest_frame is None:
                return None
            return self._latest_frame.copy()

    def request_stop(self) -> None:
        self._stop_requested.set()

    def run(self) -> None:
        try:
            self.camera.start()
            next_frame_at = time.monotonic()
            while not self._stop_requested.is_set():
                frame = self.camera.read_frame()
                with self._frame_lock:
                    self._latest_frame = frame.copy()

                next_frame_at += self.frame_interval
                delay = next_frame_at - time.monotonic()
                if delay > 0:
                    self._stop_requested.wait(delay)
                else:
                    next_frame_at = time.monotonic()
        except CameraError as exc:
            if not self._stop_requested.is_set():
                self.error_occurred.emit(str(exc))
        except Exception as exc:
            self.error_occurred.emit(f"Błąd przechwytywania kamery: {exc}")
        finally:
            self.camera.stop()


class FaceWorker(QThread):
    overlay_changed = Signal(object)
    status_changed = Signal(str)
    result_changed = Signal(str)
    operation_finished = Signal()
    error_occurred = Signal(str)

    sample_interval = 1.0
    overlay_interval = 0.2
    operation_timeout = 120.0

    def __init__(
        self,
        manager: FaceManager,
        camera_worker: CameraCaptureWorker,
    ) -> None:
        super().__init__()
        self.manager = manager
        self.camera_worker = camera_worker
        self._stop_requested = threading.Event()
        self._face_lines_enabled = threading.Event()
        self._operation_lock = threading.Lock()
        self._pending_operation = None
        self._busy = False

    def request_operation(self, operation: str) -> bool:
        if operation not in ("register", "verify"):
            raise ValueError(f"Nieznana operacja: {operation}")
        with self._operation_lock:
            if self._busy:
                return False
            self._busy = True
            self._pending_operation = operation
        return True

    def request_stop(self) -> None:
        self._stop_requested.set()

    def set_face_lines_enabled(self, enabled: bool) -> None:
        if enabled:
            self._face_lines_enabled.set()
        else:
            self._face_lines_enabled.clear()

    def _finish_operation(self) -> None:
        with self._operation_lock:
            self._busy = False
            self._pending_operation = None
        self.operation_finished.emit()

    def run(self) -> None:
        operation = None
        embeddings = []
        sample_count = 0
        next_sample_at = 0.0
        operation_started_at = 0.0
        next_overlay_detection_at = 0.0
        try:
            self.status_changed.emit("Uruchamiam lokalny model ArcFace...")
            self.manager.initialize()
            self.status_changed.emit("Kamera i model gotowe.")

            while not self._stop_requested.is_set():
                now = time.monotonic()

                if operation is None:
                    with self._operation_lock:
                        operation = self._pending_operation
                        self._pending_operation = None
                    if operation is not None:
                        embeddings = []
                        sample_count = 20 if operation == "register" else 5
                        next_sample_at = 0.0
                        operation_started_at = now
                        self.result_changed.emit("")
                        if operation == "verify":
                            try:
                                self.manager.template_store.load()
                            except TemplateNotFoundError as exc:
                                self.error_occurred.emit(str(exc))
                                operation = None
                                self._finish_operation()
                                continue
                        self.status_changed.emit(
                            "Rozpoczynam rejestrację."
                            if operation == "register"
                            else "Rozpoczynam porównywanie z zapisanym wzorcem."
                        )

                if operation is not None and (
                    now - operation_started_at >= self.operation_timeout
                ):
                    self.error_occurred.emit(
                        f"Nie udało się zebrać {sample_count} poprawnych próbek "
                        f"w ciągu {self.operation_timeout:.0f} sekund. "
                        "Wzorzec nie został zmieniony."
                    )
                    operation = None
                    self._finish_operation()

                sample_due = (
                    operation is not None
                    and now >= next_sample_at
                    and not self._stop_requested.is_set()
                )
                show_face_lines = self._face_lines_enabled.is_set()
                detection_due = (
                    show_face_lines and now >= next_overlay_detection_at
                )
                if not sample_due and not detection_due:
                    self._stop_requested.wait(0.01)
                    continue

                frame = self.camera_worker.latest_frame()
                if frame is None:
                    self._stop_requested.wait(0.01)
                    continue

                try:
                    if sample_due:
                        detected_faces = self.manager.detect_faces(frame)
                    else:
                        detected_faces = self.manager.detect_face_geometry(frame)
                except Exception as exc:
                    self.error_occurred.emit(
                        f"Nie udało się wykryć twarzy: {exc}"
                    )
                    if sample_due:
                        operation = None
                        self._finish_operation()
                    detected_faces = []
                else:
                    if detection_due:
                        if sample_due:
                            overlay_faces = _serialize_faces(detected_faces)
                        else:
                            overlay_faces = _serialize_geometry(detected_faces)
                        self.overlay_changed.emit(overlay_faces)
                        next_overlay_detection_at = (
                            time.monotonic() + self.overlay_interval
                        )

                if sample_due and operation is not None:
                    next_sample_at = time.monotonic() + self.sample_interval
                    try:
                        embedding = self.manager.generate_embedding(
                            frame,
                            detected_faces=detected_faces,
                        )
                    except (FaceNotFoundError, MultipleFacesError, EmbeddingError) as exc:
                        self.status_changed.emit(str(exc))
                    except Exception as exc:
                        self.error_occurred.emit(
                            f"Nie udało się przetworzyć próbki: {exc}"
                        )
                        operation = None
                        self._finish_operation()
                    else:
                        embeddings.append(embedding)
                        self.status_changed.emit(
                            f"Zebrano poprawną próbkę {len(embeddings)}/{sample_count}."
                        )
                        if len(embeddings) == sample_count:
                            try:
                                if operation == "register":
                                    self.manager.register_user(embeddings)
                                    self.result_changed.emit(
                                        "Wzorzec referencyjny został zapisany."
                                    )
                                    self.status_changed.emit("Rejestracja zakończona.")
                                else:
                                    similarity, matched = self.manager.verify_user(
                                        embeddings
                                    )
                                    decision = (
                                        "zgodność"
                                        if matched
                                        else "brak zgodności"
                                    )
                                    self.result_changed.emit(
                                        f"Wynik podobieństwa: "
                                        f"{similarity * 100:.1f}% — {decision} "
                                        f"(próg PoC: "
                                        f"{self.manager.verifier.threshold:.2f})."
                                    )
                                    self.status_changed.emit(
                                        "Porównywanie zakończone."
                                    )
                            except Exception as exc:
                                self.error_occurred.emit(
                                    f"Nie udało się zakończyć operacji: {exc}"
                                )
                            operation = None
                            self._finish_operation()

                time.sleep(0.005)
        except (CameraError, ModelInitializationError) as exc:
            self.error_occurred.emit(str(exc))
            if self._busy:
                self._finish_operation()
        except Exception as exc:
            self.error_occurred.emit(f"Wystąpił błąd modułu twarzy: {exc}")
            if self._busy:
                self._finish_operation()
        finally:
            self.camera_worker.request_stop()


class FaceDebugWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Face Recognition PoC")
        self.resize(800, 650)

        self.preview = QLabel("Oczekiwanie na obraz z kamery...")
        self.preview.setMinimumSize(640, 480)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setStyleSheet("background-color: #202020; color: white;")
        self.overlay_faces = []

        self.status_label = QLabel("Uruchamianie...")
        self.status_label.setWordWrap(True)
        self.result_label = QLabel("")
        self.result_label.setWordWrap(True)

        self.register_button = QPushButton("Rejestruj")
        self.verify_button = QPushButton("Porównaj z danymi")
        self.face_lines_button = QPushButton("Pokaż linie twarzy")
        self.face_lines_enabled = False
        self.register_button.clicked.connect(
            lambda: self._request_operation("register")
        )
        self.verify_button.clicked.connect(
            lambda: self._request_operation("verify")
        )
        self.face_lines_button.clicked.connect(self._toggle_face_lines)

        buttons = QHBoxLayout()
        buttons.addWidget(self.register_button)
        buttons.addWidget(self.verify_button)
        buttons.addWidget(self.face_lines_button)
        layout = QVBoxLayout()
        layout.addWidget(self.preview)
        layout.addLayout(buttons)
        layout.addWidget(self.status_label)
        layout.addWidget(self.result_label)
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.manager = FaceManager()
        self.camera_worker = CameraCaptureWorker(self.manager.camera)
        self.worker = FaceWorker(self.manager, self.camera_worker)
        self.camera_worker.error_occurred.connect(self._camera_error)
        self.worker.overlay_changed.connect(self._set_overlay_faces)
        self.worker.status_changed.connect(self.status_label.setText)
        self.worker.result_changed.connect(self.result_label.setText)
        self.worker.operation_finished.connect(self._enable_buttons)
        self.worker.error_occurred.connect(self._show_error)
        self.worker.finished.connect(self._worker_stopped)
        self.camera_worker.start()
        self.worker.start()

        self.preview_timer = QTimer(self)
        self.preview_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.preview_timer.setInterval(round(1000 / 24))
        self.preview_timer.timeout.connect(self._refresh_preview)
        self.preview_timer.start()

    def _request_operation(self, operation: str) -> None:
        if self.worker.request_operation(operation):
            self.register_button.setEnabled(False)
            self.verify_button.setEnabled(False)

    def _toggle_face_lines(self) -> None:
        self.face_lines_enabled = not self.face_lines_enabled
        self.worker.set_face_lines_enabled(self.face_lines_enabled)
        self.face_lines_button.setText(
            "Ukryj linie twarzy"
            if self.face_lines_enabled
            else "Pokaż linie twarzy"
        )

    def _enable_buttons(self) -> None:
        if self.worker.isRunning():
            self.register_button.setEnabled(True)
            self.verify_button.setEnabled(True)

    def _set_overlay_faces(self, faces) -> None:
        self.overlay_faces = faces

    def _refresh_preview(self) -> None:
        frame = self.camera_worker.latest_frame()
        if frame is None:
            return
        if self.face_lines_enabled:
            _draw_face_lines(frame, self.overlay_faces)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width, channels = rgb_frame.shape
        image = QImage(
            rgb_frame.data,
            width,
            height,
            channels * width,
            QImage.Format.Format_RGB888,
        )
        pixmap = QPixmap.fromImage(image).scaled(
            self.preview.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
        self.preview.setPixmap(pixmap)

    def _show_error(self, message: str) -> None:
        self.status_label.setText(f"Błąd: {message}")

    def _camera_error(self, message: str) -> None:
        self._show_error(message)
        self.worker.request_stop()

    def _worker_stopped(self) -> None:
        self.register_button.setEnabled(False)
        self.verify_button.setEnabled(False)
        self.face_lines_button.setEnabled(False)

    def closeEvent(self, event) -> None:
        self.worker.request_stop()
        self.camera_worker.request_stop()
        self.worker.wait()
        self.camera_worker.wait()
        super().closeEvent(event)


def main() -> int:
    application = QApplication(sys.argv)
    window = FaceDebugWindow()
    window.show()
    return application.exec()


def _serialize_faces(faces):
    serialized = []
    if not faces:
        return serialized
    for face in faces:
        box = getattr(face, "bbox", None)
        try:
            if box is None or len(box) != 4:
                continue
            coordinates = tuple(float(value) for value in box)
            raw_landmarks = getattr(face, "kps", None)
            landmarks = tuple(
                tuple(float(value) for value in point)
                for point in (raw_landmarks if raw_landmarks is not None else ())
                if len(point) == 2
            )
        except (TypeError, ValueError, OverflowError):
            continue
        serialized.append((coordinates, landmarks))
    return serialized


def _serialize_geometry(faces):
    serialized = []
    for box, landmarks in faces:
        try:
            coordinates = tuple(float(value) for value in box)
            points = tuple(
                tuple(float(value) for value in point)
                for point in (landmarks if landmarks is not None else ())
            )
        except (TypeError, ValueError, OverflowError):
            continue
        serialized.append((coordinates, points))
    return serialized


def _draw_face_lines(frame, faces) -> None:
    if not faces:
        cv2.putText(
            frame,
            "Brak wykrytej twarzy",
            (12, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2,
        )
        return

    for box, landmarks in faces:
        try:
            left, top, right, bottom = (int(value) for value in box)
        except (TypeError, ValueError, OverflowError):
            continue
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.putText(
            frame,
            "Wykryta twarz",
            (left, max(20, top - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2,
        )

        for point in landmarks:
            try:
                x, y = (int(value) for value in point)
            except (TypeError, ValueError, OverflowError):
                continue
            cv2.circle(frame, (x, y), 3, (0, 200, 255), -1)


if __name__ == "__main__":
    raise SystemExit(main())
