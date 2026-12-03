from pathlib import Path

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None


PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "best.pt"


class PlantDetector:
    def __init__(self):
        self.model = None
        self.status = "MODEL_NOT_CONFIGURED"

        if YOLO is None:
            self.status = "YOLO_NOT_INSTALLED"
        elif not MODEL_PATH.exists():
            self.status = "MODEL_WEIGHTS_NOT_FOUND"
        else:
            try:
                self.model = YOLO(str(MODEL_PATH))
                self.status = "READY"
            except Exception as error:
                self.status = f"MODEL_LOAD_ERROR: {error}"

    def inspect(self, image_path):
        image_path = Path(image_path)

        if not image_path.is_file():
            return {
                "status": "FAILED",
                "message": "Plant image was not found."
            }

        if self.model is None:
            return {
                "status": "AI_UNAVAILABLE",
                "ai_status": self.status,
                "message": "YOLO model is not available. No prediction was made.",
                "detections": []
            }

        try:
            results = self.model.predict(
                source=str(image_path),
                conf=0.25,
                device="cpu",
                verbose=False
            )

            detections = []

            for result in results:
                for box in result.boxes:
                    class_id = int(box.cls[0])
                    confidence = float(box.conf[0])

                    detections.append({
                        "class": self.model.names[class_id],
                        "confidence": round(confidence, 3)
                    })

            message = (
                "Possible plant disease detected. Verify the result "
                "with a closer inspection."
                if detections
                else "No supported disease was detected. This does not "
                     "confirm that the plant is healthy."
            )

            return {
                "status": "COMPLETED",
                "ai_status": "READY",
                "detections": detections,
                "message": message
            }

        except Exception as error:
            return {
                "status": "FAILED",
                "message": str(error),
                "detections": []
            }


detector = PlantDetector()