
# Green Guardian - API Contract

## 1. Architecture

- IoT simulation: C++
- Communication: HTTP REST API
- Data format: JSON
- Edge device: Laptop
- Backend: Python FastAPI
- Local database: SQLite
- Cloud database: Supabase PostgreSQL
- AI recognition: YOLO
- Frontend: HTML, CSS, JavaScript

Base URL: http://localhost:8000

## 2. Greenhouse Zones

- ZONE_A
- ZONE_B
- ZONE_C

Each zone maintains independent environmental conditions.
Sensor readings are generated every 5 seconds.

## 3. Sensor Data Format

{
    "sensor_id": "ESP32_001",
    "zone_id": "ZONE_A",
    "timestamp": "2026-11-30T06:00:00Z",
    "temperature": 34.5,
    "humidity": 65.2,
    "soil_moisture": 48.7,
    "leaf_wetness": 15.3,
    "co2": 820
}

All timestamps must use UTC.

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

## 5. Alert Severity

- GREEN: 0 environmental issues
- YELLOW: 1-2 environmental issues
- RED: 3 or more environmental issues

Repeated readings of the same environmental issue
must not create duplicate active alerts.

## 6. Alert Status

- OPEN
- ACKNOWLEDGED
- VERIFYING
- RESOLVED

Environmental alerts are resolved after three consecutive
valid readings confirm that the affected condition is normal.

Invalid or missing readings do not count toward recovery.

## 7. API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/sensors | Submit sensor readings |
| GET | /api/zones | Retrieve all zones |
| GET | /api/zones/{zone_id} | Retrieve one zone |
| GET | /api/alerts | Retrieve alerts |
| POST | /api/alerts/{id}/acknowledge | Acknowledge alert |
| POST | /api/alerts/{id}/correct | Request simulated corrective action |
| GET | /api/zones/{zone_id}/control | Retrieve pending simulation commands |
| POST | /api/zones/{zone_id}/inspect | Request drone inspection |
| GET | /api/inspections/{id} | Retrieve inspection results |
| GET | /api/zones/{zone_id}/history | Retrieve historical readings |

## 8. Drone Inspection Workflow

1. Farmer selects an affected zone.
2. Farmer requests drone inspection.
3. Simulated drone retrieves a prepared plant image.
4. YOLO performs image recognition.
5. AI results and recommendations are displayed.
6. Inspection results are stored in the database.

Drone inspection is manually activated by the farmer.

Inspection statuses:

- REQUESTED
- PROCESSING
- COMPLETED
- FAILED

Completing an inspection does not automatically resolve
an environmental alert.

## 9. Team Responsibilities

### Saksham - IoT, Edge and Backend

- C++ sensor simulation
- Three-zone environmental states
- HTTP communication
- FastAPI backend
- Environmental validation
- Risk detection
- Alert management
- Corrective action and recovery
- SQLite database
- Supabase integration

### Archana - Drone, AI and Frontend

- Simulated drone controller
- Plant image dataset
- YOLO integration
- Image recognition
- Recommended actions
- Farmer dashboard
- Dashboard controls
- Inspection result visualization

### Shared Responsibilities

- System integration
- End-to-end testing
- Documentation
- GitHub collaboration
- Trello management
- Final presentation and demonstration
