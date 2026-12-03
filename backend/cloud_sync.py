import os
from pathlib import Path
from threading import RLock

from dotenv import load_dotenv
from supabase import create_client
from supabase.client import ClientOptions

from backend.config import ZONES
from backend.database import (
    get_connection,
    decode_reading,
    load_alerts,
    load_inspections,
    load_controls
)


load_dotenv(Path(__file__).resolve().parent.parent / ".env")

supabase = None
cloud_lock = RLock()


def initialize_cloud():
    global supabase

    with cloud_lock:
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")

        if not url or not key:
            print("[CLOUD] Credentials missing. Local mode enabled.")
            return False

        try:
            supabase = create_client(
                url,
                key,
                options=ClientOptions(
                    postgrest_client_timeout=5
                )
            )

            supabase.table("sensor_readings").select(
                "id"
            ).limit(1).execute()

            print("[CLOUD] Supabase connected successfully")
            return True

        except Exception:
            supabase = None
            print("[CLOUD] Connection unavailable. Local mode enabled.")
            return False


def upload_records(table, records, conflict):
    global supabase

    if not records:
        return True

    with cloud_lock:
        if supabase is None:
            if not initialize_cloud():
                return False

        try:
            supabase.table(table).upsert(
                records,
                on_conflict=conflict
            ).execute()

            return True

        except Exception:
            supabase = None
            print(f"[CLOUD] {table} sync failed. Local data retained.")
            return False


def sync_reading(reading):
    return upload_records(
        "sensor_readings",
        [reading],
        "sensor_id,zone_id,timestamp"
    )


def sync_alert(alert):
    with cloud_lock:
        latest = next(
            (
                item for item in load_alerts()
                if item["id"] == alert["id"]
            ),
            alert
        )

        return upload_records(
            "alerts",
            [latest],
            "id"
        )


def sync_inspection(inspection):
    with cloud_lock:
        latest = next(
            (
                item for item in load_inspections()
                if item["id"] == inspection["id"]
            ),
            inspection
        )

        return upload_records(
            "inspections",
            [latest],
            "id"
        )
def sync_control(zone_id, parameter, target):
    return upload_records(
        "controls",
        [{
            "zone_id": zone_id,
            "parameter": parameter,
            "target": target
        }],
        "zone_id,parameter"
    )


def load_cloud_controls():
    global supabase

    with cloud_lock:
        if supabase is None:
            if not initialize_cloud():
                return None

        try:
            response = supabase.table("controls").select(
                "zone_id,parameter,target"
            ).execute()

            return response.data

        except Exception:
            supabase = None
            print("[CLOUD] Controls unavailable. Using local data.")
            return None


def sync_all_local_data():
    with cloud_lock:
        try:
            connection = get_connection()

            try:
                rows = connection.execute("""
                    SELECT * FROM sensor_readings
                    ORDER BY id
                """).fetchall()
            finally:
                connection.close()

            readings = [
                decode_reading(row) for row in rows
            ]

            # Upload readings in batches
            batch_size = 100

            for index in range(0, len(readings), batch_size):
                batch = readings[index:index + batch_size]

                if not upload_records(
                    "sensor_readings",
                    batch,
                    "sensor_id,zone_id,timestamp"
                ):
                    return False

            if not upload_records(
                "alerts", load_alerts(), "id"
            ):
                return False

            if not upload_records(
                "inspections", load_inspections(), "id"
            ):
                return False
            if not upload_records(
    "controls", load_controls(), "zone_id,parameter"
):
             return False

            print("[CLOUD] Local data synchronized successfully")
            return True

        except Exception:
            print("[CLOUD] Synchronization failed. Local data retained.")
            return False