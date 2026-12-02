from datetime import datetime, timezone
from uuid import uuid4

from backend.config import ZONES
from backend.database import save_inspection, load_inspections


inspections = {}


def restore_inspections():
    inspections.clear()

    for inspection in load_inspections():
        inspections[inspection["id"]] = inspection


def current_time():
    return datetime.now(timezone.utc).isoformat()


def create_inspection(zone_id):
    if zone_id not in ZONES:
        return None

    # Prevent duplicate active inspections
    for inspection in inspections.values():
        if (
            inspection["zone_id"] == zone_id
            and inspection["status"] in (
                "REQUESTED", "PROCESSING"
            )
        ):
            return inspection

    inspection_id = str(uuid4())

    inspection = {
        "id": inspection_id,
        "zone_id": zone_id,
        "status": "REQUESTED",
        "image_path": None,
        "detections": [],
        "recommendations": [],
        "created_at": current_time(),
        "completed_at": None
    }

    inspections[inspection_id] = inspection

    save_inspection(inspection)

    return inspection


def get_inspections():
    return list(inspections.values())


def get_inspection(inspection_id):
    return inspections.get(inspection_id)


def start_inspection(inspection_id):
    inspection = inspections.get(inspection_id)

    if inspection is None:
        return None

    if inspection["status"] == "REQUESTED":
        inspection["status"] = "PROCESSING"
        save_inspection(inspection)

    return inspection


def complete_inspection(
    inspection_id,
    image_path,
    detections,
    recommendations
):
    inspection = inspections.get(inspection_id)

    if inspection is None:
        return None

    if inspection["status"] != "PROCESSING":
        return inspection

    inspection["image_path"] = image_path
    inspection["detections"] = detections
    inspection["recommendations"] = recommendations
    inspection["status"] = "COMPLETED"
    inspection["completed_at"] = current_time()

    save_inspection(inspection)

    return inspection


def fail_inspection(inspection_id):
    inspection = inspections.get(inspection_id)

    if inspection is None:
        return None

    if inspection["status"] in ("REQUESTED", "PROCESSING"):
        inspection["status"] = "FAILED"
        inspection["completed_at"] = current_time()

        save_inspection(inspection)

    return inspection