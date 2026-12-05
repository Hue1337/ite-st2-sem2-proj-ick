import numpy as np


class ModelInitializationError(RuntimeError):
    """Raised when the local InsightFace/ONNX pipeline cannot be started."""


class FaceDetector:
    def __init__(
        self,
        model_name: str = "buffalo_l",
        detection_size: tuple = (640, 640),
    ) -> None:
        self.model_name = model_name
        self.detection_size = detection_size
        self._analysis = None

    def initialize(self) -> None:
        if self._analysis is not None:
            return

        try:
            import onnxruntime as ort
            from insightface.app import FaceAnalysis
        except ImportError as exc:
            raise ModelInitializationError(
                "Brakuje InsightFace lub ONNX Runtime. Zainstaluj zależności "
                "z pliku requirements.txt."
            ) from exc

        if "CPUExecutionProvider" not in ort.get_available_providers():
            raise ModelInitializationError(
                "ONNX Runtime nie udostępnia CPUExecutionProvider."
            )

        analysis = FaceAnalysis(
            name=self.model_name,
            providers=["CPUExecutionProvider"],
            allowed_modules=["detection", "recognition"],
        )
        analysis.prepare(ctx_id=-1, det_size=self.detection_size)
        self._analysis = analysis

    def detect(self, frame):
        if not isinstance(frame, np.ndarray) or frame.ndim != 3:
            raise ValueError("Klatka musi być obrazem NumPy w formacie BGR.")
        if frame.size == 0:
            raise ValueError("Otrzymano pustą klatkę obrazu.")

        self.initialize()
        return self._analysis.get(frame)

    def detect_geometry(self, frame):
        if not isinstance(frame, np.ndarray) or frame.ndim != 3:
            raise ValueError("Klatka musi być obrazem NumPy w formacie BGR.")
        if frame.size == 0:
            raise ValueError("Otrzymano pustą klatkę obrazu.")

        self.initialize()
        boxes, landmarks = self._analysis.det_model.detect(
            frame,
            max_num=0,
            metric="default",
        )
        if boxes.shape[0] == 0:
            return []

        if landmarks is None:
            return [(box[:4], None) for box in boxes]
        return [
            (box[:4], landmarks[index])
            for index, box in enumerate(boxes)
        ]
