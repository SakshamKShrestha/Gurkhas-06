
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

from drone_ai.plant_detector import detector
from drone_ai.recommendations import get_recommendations


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_ROOT / "dataset"

VALID_ZONES = {"ZONE_A", "ZONE_B", "ZONE_C"}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


class DroneController:
    def __init__(self):
        self.inspections = {}

    def list_images(self):
        images = []

        for folder in ("healthy", "diseased"):
            image_folder = DATASET_DIR / folder

            if image_folder.exists():
                for image in image_folder.iterdir():
                    if image.is_file() and image.suffix.lower() in IMAGE_EXTENSIONS:
                        images.append({
                            "filename": image.name,
                            "category": folder
                        })

        return images

    def inspect_zone(self, zone_id, filename):
        zone_id = zone_id.upper()

        if zone_id not in VALID_ZONES:
            raise ValueError("Invalid zone. Use ZONE_A, ZONE_B, or ZONE_C.")

        image_path = None

        # Only allow images stored inside the project dataset folders.
        for folder in ("healthy", "diseased"):
            candidate = DATASET_DIR / folder / filename

            if candidate.is_file() and candidate.suffix.lower() in IMAGE_EXTENSIONS:
                image_path = candidate
                break

        if image_path is None:
            raise FileNotFoundError("Image not found in the plant dataset.")

        inspection_id = str(uuid4())

        inspection = {
            "inspection_id": inspection_id,
            "zone_id": zone_id,
            "status": "PROCESSING",
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        self.inspections[inspection_id] = inspection

        result = detector.inspect(image_path)

        inspection["status"] = result["status"]
        inspection["ai_status"] = result.get("ai_status", "UNKNOWN")
        inspection["detections"] = result.get("detections", [])
        inspection["recommendations"] = get_recommendations(
            inspection["detections"]
        )
        inspection["message"] = result.get("message", "Inspection finished.")

        return inspection

    def get_inspection(self, inspection_id):
        return self.inspections.get(inspection_id)


drone_controller = DroneController()
