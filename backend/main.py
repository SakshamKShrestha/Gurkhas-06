from pathlib import Path
import asyncio
import random
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.schemas import SensorReading, InspectionResult
from backend.edge_processor import analyze_reading
from backend.config import ZONES

from backend.alert_manager import (
    process_alerts,
    get_alerts,
    acknowledge_alert,
    correct_alert,
    restore_alerts
)

from backend.control_manager import (
    request_correction,
    get_controls,
    restore_controls
)

from backend.database import (
    initialize_database,
    initialize_inspections,
    save_reading,
    load_latest_readings,
    get_zone_history
)

from backend.cloud_sync import (
    sync_reading,
    sync_alert,
    sync_inspection
)

from backend.sync_worker import periodic_cloud_sync
from backend.auth import (
    authentication_middleware,
    SUPABASE_URL,
    SUPABASE_PUBLISHABLE_KEY
)

from backend.database import save_inspection
from drone_ai.plant_detector import detector
from drone_ai.recommendations import get_recommendations

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_ROOT / 'dataset'
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png'}

class InspectionRequest(BaseModel):
    image_filename: str

from backend.inspection_manager import (
    create_inspection,
    get_inspections,
    get_inspection,
    start_inspection,
    complete_inspection,
    fail_inspection,
    restore_inspections
)


latest_readings = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    initialize_inspections()

    latest_readings.update(load_latest_readings())

    restore_alerts()
    restore_controls()
    restore_inspections()

    print("[DATABASE] SQLite initialized successfully")

    sync_task = asyncio.create_task(periodic_cloud_sync())

    print("[CLOUD] Automatic synchronization worker started")

    try:
        yield

    finally:
        sync_task.cancel()

        with suppress(asyncio.CancelledError):
            await sync_task

        print("[CLOUD] Synchronization worker stopped")


app = FastAPI(
    title="Green Guardian API",
    description="Smart greenhouse monitoring system",
    version="1.0.0",
    lifespan=lifespan
)


app.middleware("http")(authentication_middleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.get("/")
async def home():
    return FileResponse(PROJECT_ROOT / "frontend" / "index.html")


@app.get("/api/auth/config")
async def auth_config():
    return {
        "supabase_url": SUPABASE_URL,
        "supabase_publishable_key": SUPABASE_PUBLISHABLE_KEY
    }


@app.post("/api/sensors")
async def receive_sensor_data(
    reading: SensorReading,
    background_tasks: BackgroundTasks
):
    previous = latest_readings.get(reading.zone_id)

    if previous:
        previous_reading = SensorReading.model_validate(previous)

        if reading.timestamp <= previous_reading.timestamp:
            return previous

    analysis = analyze_reading(reading)

    result = {
        **reading.model_dump(mode="json"),
        **analysis
    }

    save_reading(result)

    latest_readings[reading.zone_id] = result

    process_alerts(reading, analysis)

    background_tasks.add_task(sync_reading, result.copy())

    for alert in get_alerts():
        if alert["zone_id"] == reading.zone_id:
            background_tasks.add_task(sync_alert, alert.copy())

    return result


@app.get("/api/zones")
async def get_zones():
    return [
        latest_readings.get(
            zone,
            {"zone_id": zone, "severity": "UNKNOWN"}
        )
        for zone in ZONES
    ]


@app.get("/api/zones/{zone_id}")
async def get_zone(zone_id: str):
    if zone_id not in ZONES:
        raise HTTPException(
            status_code=404,
            detail="Zone not found"
        )

    return latest_readings.get(
        zone_id,
        {"zone_id": zone_id, "severity": "UNKNOWN"}
    )


@app.get("/api/alerts")
async def list_alerts():
    return get_alerts()


@app.post("/api/alerts/{alert_id}/acknowledge")
async def acknowledge(
    alert_id: str,
    background_tasks: BackgroundTasks
):
    alert = acknowledge_alert(alert_id)

    if alert is None:
        raise HTTPException(
            status_code=404,
            detail="Alert not found"
        )

    background_tasks.add_task(sync_alert, alert.copy())

    return alert


@app.post("/api/alerts/{alert_id}/correct")
async def correct(
    alert_id: str,
    background_tasks: BackgroundTasks
):
    alert = correct_alert(alert_id)

    if alert is None:
        raise HTTPException(
            status_code=404,
            detail="Alert not found"
        )

    if alert["status"] == "VERIFYING":
        request_correction(
            alert["zone_id"],
            alert["parameter"]
        )

    background_tasks.add_task(sync_alert, alert.copy())

    return alert


@app.get("/api/zones/{zone_id}/control")
async def zone_control(zone_id: str):
    if zone_id not in ZONES:
        raise HTTPException(
            status_code=404,
            detail="Zone not found"
        )

    return get_controls(zone_id)


@app.get("/api/zones/{zone_id}/history")
async def zone_history(
    zone_id: str,
    limit: int = Query(default=100, ge=1, le=1000)
):
    if zone_id not in ZONES:
        raise HTTPException(
            status_code=404,
            detail="Zone not found"
        )

    return get_zone_history(zone_id, limit)


async def process_drone_inspection(inspection_id: str, image_path: Path):
    inspection = start_inspection(inspection_id)
    if inspection is None:
        return

    async def update_flight(stage, progress):
        inspection["flight_status"] = stage
        inspection["flight_progress"] = progress
        save_inspection(inspection)

    try:
        await update_flight("TAKING_OFF", 10)
        await asyncio.sleep(2)

        await update_flight("TRAVELING_TO_ZONE", 30)
        await asyncio.sleep(5)

        await update_flight("CAPTURING_IMAGE", 55)

        inspection["image_path"] = (
            f"/dataset/{image_path.parent.name}/{image_path.name}"
        )
        save_inspection(inspection)

        await asyncio.sleep(3)

        await update_flight("RETURNING_TO_BASE", 75)

        await asyncio.sleep(4)

        await update_flight("ANALYZING_IMAGE", 90)
        result = detector.inspect(image_path)

        if result["status"] == "FAILED":
            fail_inspection(inspection_id)
            inspection["flight_status"] = "FAILED"
            save_inspection(inspection)
            return

        detections = [
            {"label": item["class"], "confidence": item["confidence"]}
            for item in result.get("detections", [])
        ]

        if result["status"] == "AI_UNAVAILABLE":
            recommendations = [
                "The image was received, but AI predictions are unavailable.",
                "Configure the trained YOLO model before making predictions."
            ]
        else:
            recommendations = get_recommendations(result.get("detections", []))

        completed = complete_inspection(
            inspection_id,
            f"/dataset/{image_path.parent.name}/{image_path.name}",
            detections,
            recommendations
        )

        if completed is not None:
            completed["ai_status"] = result.get("ai_status", result["status"])
            completed["flight_status"] = "COMPLETED"
            completed["flight_progress"] = 100
            save_inspection(completed)
            sync_inspection(completed.copy())

    except Exception as error:
        print(f"[DRONE] Inspection failed: {error}")
        fail_inspection(inspection_id)
        inspection["flight_status"] = "FAILED"
        save_inspection(inspection)


@app.get("/api/health")
async def api_health():
    return {
        "status": "healthy",
        "ai_status": detector.status,
        "database": "SQLite + Supabase"
    }


@app.get("/api/images")
async def list_dataset_images():
    images = []
    for folder in ("healthy", "diseased"):
        folder_path = DATASET_DIR / folder
        if folder_path.exists():
            for image_path in folder_path.iterdir():
                if image_path.is_file() and image_path.suffix.lower() in ALLOWED_EXTENSIONS:
                    images.append({
                        "filename": image_path.name,
                        "category": folder
                    })
    return {"images": images}


@app.post("/api/zones/{zone_id}/inspect")
async def request_inspection(
    zone_id: str,
    background_tasks: BackgroundTasks
):
    if zone_id not in ZONES:
        raise HTTPException(status_code=404, detail="Zone not found")

    candidates = []
    for folder in ("healthy", "diseased"):
        folder_path = DATASET_DIR / folder
        if folder_path.exists():
            candidates.extend(
                image for image in folder_path.iterdir()
                if image.is_file()
                and image.suffix.lower() in ALLOWED_EXTENSIONS
            )

    if not candidates:
        raise HTTPException(
            status_code=503,
            detail="No sample plant images are available for the drone camera."
        )

    inspection = create_inspection(zone_id)
    if inspection is None:
        raise HTTPException(status_code=404, detail="Zone not found")

    if inspection["status"] == "REQUESTED":

        image_path = random.choice(candidates)
        inspection["flight_status"] = "DRONE_READY"
        inspection["flight_progress"] = 0
        save_inspection(inspection)

        background_tasks.add_task(
            process_drone_inspection, inspection["id"], image_path
        )

    background_tasks.add_task(sync_inspection, inspection.copy())

    response = inspection.copy()
    response["inspection_id"] = response["id"]
    return response


@app.get("/api/inspections")
async def list_inspections():
    return get_inspections()


@app.get("/api/inspections/{inspection_id}")
async def inspection_details(inspection_id: str):
    inspection = get_inspection(inspection_id)

    if inspection is None:
        raise HTTPException(
            status_code=404,
            detail="Inspection not found"
        )

    return inspection


@app.post("/api/inspections/{inspection_id}/start")
async def begin_inspection(
    inspection_id: str,
    background_tasks: BackgroundTasks
):
    inspection = get_inspection(inspection_id)

    if inspection is None:
        raise HTTPException(
            status_code=404,
            detail="Inspection not found"
        )

    if inspection["status"] != "REQUESTED":
        raise HTTPException(
            status_code=409,
            detail="Inspection is not awaiting processing"
        )

    inspection = start_inspection(inspection_id)

    background_tasks.add_task(
        sync_inspection, inspection.copy()
    )

    return inspection


@app.post("/api/inspections/{inspection_id}/complete")
async def submit_inspection(
    inspection_id: str,
    result: InspectionResult,
    background_tasks: BackgroundTasks
):
    inspection = get_inspection(inspection_id)

    if inspection is None:
        raise HTTPException(
            status_code=404,
            detail="Inspection not found"
        )

    if inspection["status"] != "PROCESSING":
        raise HTTPException(
            status_code=409,
            detail="Inspection is not processing"
        )

    inspection = complete_inspection(
        inspection_id,
        result.image_path,
        [d.model_dump() for d in result.detections],
        result.recommendations
    )

    background_tasks.add_task(
        sync_inspection, inspection.copy()
    )

    return inspection


@app.post("/api/inspections/{inspection_id}/fail")
async def inspection_failed(
    inspection_id: str,
    background_tasks: BackgroundTasks
):
    inspection = get_inspection(inspection_id)

    if inspection is None:
        raise HTTPException(
            status_code=404,
            detail="Inspection not found"
        )

    if inspection["status"] not in ("REQUESTED", "PROCESSING"):
        raise HTTPException(
            status_code=409,
            detail="Inspection has already finished"
        )

    inspection = fail_inspection(inspection_id)

    background_tasks.add_task(
        sync_inspection, inspection.copy()
    )

    return inspection

# Serve dataset images and the frontend from this same FastAPI application.
app.mount("/dataset", StaticFiles(directory=str(DATASET_DIR)), name="dataset")


# Frontend served by the home route above.


app.mount('/', StaticFiles(directory=str(PROJECT_ROOT / 'frontend')), name='frontend')

