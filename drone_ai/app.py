
from pathlib import Path
from uuid import uuid4
from threading import Thread

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from drone_ai.plant_detector import detector
from drone_ai.recommendations import get_recommendations


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_ROOT / "dataset"

ALLOWED_ZONES = {"ZONE_A", "ZONE_B", "ZONE_C"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

app = FastAPI(title="Green Guardian Drone Inspection API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount(
    "/dataset",
    StaticFiles(directory=DATASET_DIR),
    name="dataset"
)

inspections = {}


class InspectionRequest(BaseModel):
    image_filename: str


@app.get("/")
def home():
    return {
        "message": "Green Guardian Drone Inspection API",
        "status": "running"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "ai_status": detector.status
    }


@app.get("/api/images")
def list_images():
    images = []

    for folder in ("healthy", "diseased"):
        folder_path = DATASET_DIR / folder

        if folder_path.exists():
            for image_path in folder_path.iterdir():
                if (
                    image_path.is_file()
                    and image_path.suffix.lower() in ALLOWED_EXTENSIONS
                ):
                    images.append({
                        "filename": image_path.name,
                        "category": folder
                    })

    return {"images": images}


def process_inspection(inspection_id, image_path):
    inspections[inspection_id]["status"] = "PROCESSING"

    result = detector.inspect(image_path)

    if result["status"] == "FAILED":
        inspections[inspection_id].update({
            "status": "FAILED",
            "result": result
        })
        return

    detections = result.get("detections", [])

    if result["status"] == "AI_UNAVAILABLE":
        recommendations = [
            "The image was received, but AI predictions are unavailable.",
            "Configure trained YOLO weights before making disease predictions."
        ]
    else:
        recommendations = get_recommendations(detections)

    inspections[inspection_id].update({
        "status": result["status"],
        "ai_status": result.get("ai_status"),
        "detections": detections,
        "recommendations": recommendations
    })


@app.post("/api/zones/{zone_id}/inspect")
def start_inspection(zone_id: str, request: InspectionRequest):
    zone_id = zone_id.upper()

    if zone_id not in ALLOWED_ZONES:
        raise HTTPException(status_code=400, detail="Invalid zone.")

    filename = Path(request.image_filename).name

    if filename != request.image_filename:
        raise HTTPException(status_code=400, detail="Invalid image filename.")

    image_path = None

    for folder in ("healthy", "diseased"):
        candidate = DATASET_DIR / folder / filename

        if candidate.is_file() and candidate.suffix.lower() in ALLOWED_EXTENSIONS:
            image_path = candidate
            break

    if image_path is None:
        raise HTTPException(status_code=404, detail="Image not found in dataset.")

    inspection_id = str(uuid4())

    inspections[inspection_id] = {
        "inspection_id": inspection_id,
        "zone_id": zone_id,
        "status": "REQUESTED",
        "image_filename": filename
    }

    Thread(
        target=process_inspection,
        args=(inspection_id, image_path),
        daemon=True
    ).start()

    return inspections[inspection_id]


@app.get("/api/inspections/{inspection_id}")
def get_inspection(inspection_id: str):
    inspection = inspections.get(inspection_id)

    if inspection is None:
        raise HTTPException(status_code=404, detail="Inspection not found.")

    return inspection
