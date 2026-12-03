import json
import random
import time
import urllib.request
from datetime import datetime, timezone

import os

API_URL = os.getenv(
    "GREEN_GUARDIAN_API_URL",
    "http://127.0.0.1:8000/api/sensors"
)

ZONES = {
    "ZONE_A": {
        "temperature": (23, 27),
        "humidity": (55, 65),
        "soil_moisture": (45, 60),
        "leaf_wetness": (10, 25),
        "co2": (450, 700)
    },
    "ZONE_B": {
        "temperature": (33, 36),
        "humidity": (85, 95),
        "soil_moisture": (15, 25),
        "leaf_wetness": (70, 90),
        "co2": (900, 1100)
    },
    "ZONE_C": {
        "temperature": (16, 20),
        "humidity": (50, 65),
        "soil_moisture": (25, 29),
        "leaf_wetness": (15, 30),
        "co2": (500, 800)
    }
}

def generate_reading(zone, ranges):
    return {
        "sensor_id": f"SIM_SENSOR_{zone[-1]}",
        "zone_id": zone,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature": round(random.uniform(*ranges["temperature"]), 2),
        "humidity": round(random.uniform(*ranges["humidity"]), 2),
        "soil_moisture": round(random.uniform(*ranges["soil_moisture"]), 2),
        "leaf_wetness": round(random.uniform(*ranges["leaf_wetness"]), 2),
        "co2": round(random.uniform(*ranges["co2"]), 2)
    }

print("Green Guardian live sensor bridge started.")
print("Sending readings every 5 seconds. Press Ctrl+C to stop.")

while True:
    for zone, ranges in ZONES.items():
        reading = generate_reading(zone, ranges)
        payload = json.dumps(reading).encode("utf-8")

        request = urllib.request.Request(
            API_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                result = json.loads(response.read().decode("utf-8"))
                print(
                    f'{zone}: {result["severity"]} | '
                    f'Temp: {result["temperature"]} | '
                    f'Issues: {result["issue_count"]}'
                )
        except Exception as error:
            print(f"{zone}: ERROR - {error}")

    time.sleep(5)
