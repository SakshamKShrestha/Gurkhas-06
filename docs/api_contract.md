# Green Guardian - API Contract

## 1. Architecture

- IoT simulation: C++
- Communication: HTTP REST API / libcurl
- Data format: JSON
- Edge device: Laptop
- Backend: Python FastAPI
- Local database: SQLite
- Cloud database: Supabase PostgreSQL
- AI recognition: YOLO
- Frontend: HTML, CSS, JavaScript

Base URL: http://127.0.0.1:8000
Interactive API documentation: http://127.0.0.1:8000/docs

## 2. Greenhouse Zones

| Zone | Sensor ID | Initial Severity |
|---|---|---|
| ZONE_A | ESP32_001 | GREEN |
| ZONE_B | ESP32_002 | YELLOW |
| ZONE_C | ESP32_003 | RED |

Each zone maintains independent environmental conditions.
Sensor readings are generated approximately every 5 seconds.

## 3. Sensor Data Format

POST /api/sensors

```json
{
    "sensor_id": "ESP32_001",
    "zone_id": "ZONE_A",
    "timestamp": "2026-12-02T05:00:00Z",
    "temperature": 25,
    "humidity": 60,
    "soil_moisture": 50,
    "leaf_wetness": 15,
    "co2": 800
}
```

All simulator timestamps use UTC.

The backend validates incoming readings and rejects
invalid data. Duplicate or older timestamps do not
advance environmental recovery verification.

## 4. Environmental Thresholds

| Parameter | Minimum | Maximum |
|---|---|---|
| Temperature (C) | 18 | 30 |
| Humidity (%) | 40 | 80 |
| Soil Moisture (%) | 30 | 70 |
| Leaf Wetness Index | 5 | 35 |
| CO2 (ppm) | 400 | 1200 |

These are configurable demonstration thresholds.
Values equal to the boundaries are considered normal.

Configuration file: backend/config.py

## 5. Alert Severity

- GREEN: 0 environmental issues
- YELLOW: 1-2 environmental issues
- RED: 3 or more environmental issues
- UNKNOWN: No sensor reading available

Repeated readings of the same environmental problem
do not create duplicate active alerts.

Each environmental parameter has its own alert.

## 6. Alert Lifecycle

OPEN -> ACKNOWLEDGED -> VERIFYING -> RESOLVED

- OPEN: Environmental problem detected.
- ACKNOWLEDGED: Farmer acknowledges the problem.
- VERIFYING: Farmer requests corrective action.
- RESOLVED: Three consecutive valid readings confirm
  the affected parameter has returned to normal.

Acknowledgment is optional before corrective action.

Invalid, duplicate or older readings do not count
toward recovery verification.

Corrective action affects only the selected zone
and environmental parameter.

Environmental severity is calculated separately
from the alert lifecycle.

## 7. Complete API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Backend status |
| POST | /api/sensors | Submit sensor readings |
| GET | /api/zones | Retrieve all zones |
| GET | /api/zones/{zone_id} | Retrieve one zone |
| GET | /api/alerts | Retrieve all alerts |
| POST | /api/alerts/{id}/acknowledge | Acknowledge alert |
| POST | /api/alerts/{id}/correct | Request corrective action |
| GET | /api/zones/{zone_id}/control | Retrieve correction targets |
| GET | /api/zones/{zone_id}/history | Retrieve historical readings |
| POST | /api/zones/{zone_id}/inspect | Request drone inspection |
| GET | /api/inspections | Retrieve all inspections |
| GET | /api/inspections/{id} | Retrieve one inspection |
| POST | /api/inspections/{id}/start | Begin processing |
| POST | /api/inspections/{id}/complete | Submit AI results |
| POST | /api/inspections/{id}/fail | Report inspection failure |

## 8. Zone Response Example

GET /api/zones/ZONE_B

```json
{
    "sensor_id": "ESP32_002",
    "zone_id": "ZONE_B",
    "timestamp": "2026-12-02T05:00:00Z",
    "temperature": 35,
    "humidity": 60,
    "soil_moisture": 50,
    "leaf_wetness": 15,
    "co2": 800,
    "severity": "YELLOW",
    "issue_count": 1,
    "issues": [
        {
            "parameter": "temperature",
            "value": 35,
            "condition": "HIGH",
            "message": "temperature is above normal range"
        }
    ]
}
```

GET /api/zones returns an array containing all three zones.

When no reading exists, a zone returns its zone_id
and severity UNKNOWN.

## 9. Alert Response Example

GET /api/alerts

Returns an array of alert records.

```json
{
    "id": "generated-alert-uuid",
    "zone_id": "ZONE_B",
    "parameter": "temperature",
    "condition": "HIGH",
    "message": "temperature is above normal range",
    "value": 35,
    "severity": "YELLOW",
    "status": "OPEN",
    "created_at": "2026-12-02T05:00:00Z",
    "updated_at": "2026-12-02T05:00:00Z",
    "resolved_at": null,
    "normal_readings": 0,
    "last_reading_timestamp": "2026-12-02T05:00:00Z"
}
```

The dashboard must use the actual alert ID returned
by the backend when acknowledging or correcting alerts.

Acknowledgment and correction requests do not require
a JSON request body.

## 10. Simulator Control

GET /api/zones/ZONE_B/control

Example response:

```json
{
    "zone_id": "ZONE_B",
    "corrections": {
        "temperature": 24
    }
}
```

The simulator retrieves correction targets before
generating updated environmental readings.

Correction targets are persisted in SQLite.

## 11. Drone Inspection Workflow

1. Farmer selects an affected greenhouse zone.
2. Dashboard sends POST /api/zones/{zone_id}/inspect.
3. Backend returns an inspection ID and REQUESTED status.
4. AG's drone controller retrieves the inspection.
5. Drone controller calls POST /api/inspections/{id}/start.
6. Simulated drone retrieves a prepared plant image.
7. YOLO performs actual image inference.
8. AI generates detection results and recommendations.
9. Drone controller submits the results using
   POST /api/inspections/{id}/complete.
10. Backend stores results in SQLite and synchronizes
    them to Supabase.
11. Dashboard retrieves and displays the inspection.

Inspection statuses:

- REQUESTED
- PROCESSING
- COMPLETED
- FAILED

The backend prevents duplicate active inspections
for the same zone.

Completing a drone inspection does not automatically
resolve an environmental alert.

The drone controller and actual YOLO inference
must be implemented by AG.

## 12. AI Inspection Result Format

POST /api/inspections/{id}/complete

Content-Type: application/json

```json
{
    "image_path": "images/zone_c.jpg",
    "detections": [
        {
            "label": "Leaf disease",
            "confidence": 0.92
        }
    ],
    "recommendations": [
        "Inspect affected leaves",
        "Improve greenhouse ventilation"
    ]
}
```

This is an example payload, not an actual AI result.

Confidence must be between 0 and 1.

The dashboard can convert confidence into a percentage.

The image_path must reference an image accessible
to the frontend. AG is responsible for providing
the image and making it available to the dashboard.

The backend stores the image reference, not the
image file itself.

## 13. Dashboard Integration Guide (AG)

API base URL:

```javascript
const API_URL = "http://127.0.0.1:8000";
```

Retrieve greenhouse zones:

```javascript
const response = await fetch(`${API_URL}/api/zones`);
const zones = await response.json();
```

Retrieve alerts:

```javascript
const response = await fetch(`${API_URL}/api/alerts`);
const alerts = await response.json();
```

Request drone inspection:

```javascript
const response = await fetch(
    `${API_URL}/api/zones/ZONE_C/inspect`,
    { method: "POST" }
);

const inspection = await response.json();
```

Request corrective action:

```javascript
await fetch(
    `${API_URL}/api/alerts/${alertId}/correct`,
    { method: "POST" }
);
```

Recommended dashboard refresh interval: 5 seconds.

History example:

GET /api/zones/ZONE_A/history?limit=100

The history endpoint returns newest readings first.
The supported limit range is 1-1000.

Supported local frontend ports:

- 5500
- 3000
- 5173

Both localhost and 127.0.0.1 are permitted.

The dashboard should run through a local HTTP server,
not by directly opening an HTML file.

The frontend communicates with FastAPI, not directly
with Supabase using the backend secret key.

The backend currently binds to the local computer.
Running components across separate computers requires
additional network configuration.

## 14. Database Architecture

SQLite is the primary local storage system.

Local database:

backend/green_guardian.db

Local tables:

- sensor_readings
- alerts
- controls
- inspections

Supabase cloud tables:

- sensor_readings
- alerts
- inspections

Incoming readings are stored locally before
cloud synchronization.

The synchronization worker periodically attempts
to upload local records to Supabase, with a
60-second interval between synchronization cycles.

Unique identifiers and upserts prevent duplicate
cloud records.

Cloud credentials are stored in the private .env file.

Never expose the Supabase secret key in frontend
JavaScript, screenshots, or GitHub.

## 15. Error Handling

| HTTP Status | Meaning |
|---|---|
| 200 | Successful request |
| 404 | Zone, alert or inspection not found |
| 409 | Invalid inspection state transition |
| 422 | Invalid request data |

The frontend should check response.ok before
processing successful API responses.

## 16. Team Responsibilities

### SKS - IoT, Edge and Backend

- C++ sensor simulation
- Three-zone environmental states
- Two-way HTTP communication
- FastAPI backend
- Environmental validation
- Risk detection and severity calculation
- Alert management
- Corrective action and recovery
- SQLite database
- Supabase integration
- Cloud synchronization
- Drone inspection API
- Backend testing and documentation

### AG - Drone, AI and Frontend

- Simulated drone controller
- Plant image dataset
- YOLO integration
- Actual AI image inference
- Recommended actions
- Farmer dashboard
- Dashboard controls
- Inspection result visualization
- Frontend API integration
- Image accessibility and display

### Shared Responsibilities

- System integration
- End-to-end testing
- Documentation
- GitHub collaboration
- Trello management
- Final presentation and demonstration

## 17. Implementation and Testing Status

Verified:

- Three-zone sensor generation
- Automatic HTTP communication
- Environmental severity calculation
- Duplicate alert prevention
- Alert acknowledgment
- Corrective action and automatic recovery
- SQLite sensor history persistence
- Supabase sensor and alert storage
- Drone inspection API with mock AI results
- Supabase inspection storage
- Dashboard CORS configuration
- Periodic cloud synchronization

Remaining verification:

- Automatic cloud reconnection after internet outage
- Complete alert, control and inspection restart tests
- Integration with AG's actual dashboard
- Integration with actual YOLO inference
- Full end-to-end system testing

## 18. Current Limitations

- Sensors and drone movement are simulated.
- Environmental thresholds are for demonstration.
- Corrective actions modify simulated conditions.
- AI results require AG's actual YOLO implementation.
- Cloud synchronization is designed for a small
  demonstration database.
- The local API is intended for a trusted development
  environment and does not implement user authentication.