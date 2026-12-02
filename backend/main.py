import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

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
    return {
        "project": "Green Guardian",
        "status": "Backend is running",
        "database": "SQLite + Supabase"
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


@app.post("/api/zones/{zone_id}/inspect")
async def request_inspection(
    zone_id: str,
    background_tasks: BackgroundTasks
):
    inspection = create_inspection(zone_id)

    if inspection is None:
        raise HTTPException(
            status_code=404,
            detail="Zone not found"
        )

    background_tasks.add_task(
        sync_inspection, inspection.copy()
    )

    return inspection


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