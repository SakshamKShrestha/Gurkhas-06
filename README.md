# Green Guardian - Gurkhas-06

## Course
CSCE 4930

## Project Overview

Green Guardian is a smart greenhouse monitoring system
that combines IoT simulation, edge computing, cloud
storage, drone simulation, and artificial intelligence.

The system monitors three independent greenhouse zones,
detects environmental problems, generates alerts, and
allows farmers to request simulated drone inspections.

Plant images are analyzed using YOLO, with detection
results and recommended actions presented through a
farmer dashboard.

Farmers can request simulated corrective actions.
The system verifies environmental recovery before
resolving alerts.

## Team Members and Responsibilities

### Saksham Shrestha (SKS)
Edge, IoT Simulation and Backend Developer

- Three-zone C++ sensor simulation
- HTTP communication using libcurl
- Python FastAPI backend
- Environmental data validation
- Edge computing and risk detection
- Alert severity and lifecycle management
- Corrective action and environmental recovery
- SQLite local database
- Supabase PostgreSQL cloud database
- Automatic cloud synchronization
- Drone inspection API
- Backend testing and API documentation

### Archana Ghimire (AG)
Drone Simulation, AI and Frontend Developer

- Simulated drone controller
- Plant image dataset
- YOLO AI integration
- Plant image recognition
- Recommended corrective actions
- Farmer dashboard
- Environmental and alert visualization
- Dashboard controls
- Frontend API integration

### Shared Responsibilities

- System integration
- End-to-end testing
- Project documentation
- GitHub collaboration
- Final presentation and demonstration

## System Architecture

C++ Sensor Simulator
        |
        | HTTP / JSON
        v
Python FastAPI Backend
        |
        +-- Sensor Validation
        +-- Edge Processing
        +-- Environmental Risk Detection
        +-- Alert Management
        +-- Corrective Commands
        +-- Drone Inspection API
        |
        +-- SQLite Local Database
        |
        +-- Supabase Cloud Database
        |
        | REST API
        v
Farmer Dashboard
        |
        v
Simulated Drone and YOLO AI Analysis

The backend and simulator communicate in both directions.
The simulator submits sensor readings and retrieves
zone-specific corrective commands.

## Technologies Used

| Component | Technology |
|---|---|
| IoT simulation | C++17 |
| Build system | CMake / Ninja |
| Communication | HTTP REST API / libcurl |
| Data format | JSON |
| Edge computing | Python |
| Backend | FastAPI / Uvicorn |
| Local database | SQLite |
| Cloud database | Supabase PostgreSQL |
| Artificial intelligence | YOLO |
| Frontend | HTML, CSS, JavaScript |
| Version control | GitHub |
| Project management | Trello |

## Greenhouse Zones

| Zone | Sensor ID | Initial Condition |
|---|---|---|
| ZONE_A | ESP32_001 | Normal |
| ZONE_B | ESP32_002 | High temperature |
| ZONE_C | ESP32_003 | High temperature, high humidity, low soil moisture |

Each zone generates readings approximately every
five seconds.

Monitored parameters:

- Temperature
- Humidity
- Soil moisture
- Leaf wetness
- CO2

## Environmental Thresholds

| Parameter | Minimum | Maximum |
|---|---|---|
| Temperature (C) | 18 | 30 |
| Humidity (%) | 40 | 80 |
| Soil Moisture (%) | 30 | 70 |
| Leaf Wetness Index | 5 | 35 |
| CO2 (ppm) | 400 | 1200 |

These thresholds are configurable demonstration values
and are not intended as universal agricultural standards.

## Alert Severity

- GREEN: No environmental problems
- YELLOW: One or two environmental problems
- RED: Three or more environmental problems
- UNKNOWN: No sensor readings available

## Alert Lifecycle

OPEN -> ACKNOWLEDGED -> VERIFYING -> RESOLVED

Repeated environmental problems do not generate
duplicate active alerts.

Corrective actions affect only the selected parameter
in the selected greenhouse zone.

Three consecutive valid normal readings are required
to resolve an alert after corrective action.

## Drone Inspection Workflow

1. Farmer selects an affected zone.
2. Farmer requests a drone inspection.
3. Backend creates an inspection request.
4. Drone controller begins processing.
5. Simulated drone retrieves a prepared plant image.
6. YOLO performs image inference.
7. Detection results and recommendations are generated.
8. Results are submitted to the backend.
9. Results are stored in SQLite and Supabase.
10. Dashboard displays inspection results.

Drone inspection is manually activated by the farmer.

Completing an inspection does not automatically
resolve an environmental alert.

## Database and Offline Operation

SQLite provides persistent local storage for:

- Sensor readings
- Environmental alerts
- Corrective commands
- Drone inspections

Supabase provides cloud storage for:

- Sensor readings
- Environmental alerts
- Drone inspections

Records are saved locally before cloud synchronization.

The periodic synchronization worker attempts to upload
local records with a 60-second interval between cycles.

Local edge processing does not require internet access.

## Installation Requirements

- Git
- Python 3.12
- C++17 compatible compiler
- CMake
- Ninja
- libcurl
- Supabase project for optional cloud synchronization

The backend has been developed and tested on Windows
using PowerShell and the MSYS2 UCRT64 toolchain.

## Installation Instructions

### 1. Clone the Repository

```powershell
git clone https://github.com/SakshamKShrestha/Gurkhas-06.git
cd Gurkhas-06
```

During development, the backend is available on:

```powershell
git switch feature/iot-edge-backend
```

### 2. Create the Python Environment

```powershell
py -3.12 -m venv .venv
```

### 3. Install Python Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Configure Supabase

Create a local environment configuration file:

```powershell
Copy-Item .env.example .env
```

Set the following variables in the private .env file:

```env
SUPABASE_URL=
SUPABASE_KEY=
```

Use the base Supabase project URL and a backend
secret API key.

A configured Supabase project with the required
database tables is necessary for cloud synchronization.

The backend can operate locally without cloud credentials.

Never upload the actual .env file or secret API keys
to GitHub.

### 5. Build the C++ Simulator

Ensure CMake, Ninja, the C++ compiler and libcurl
are installed and available.

```powershell
cmake -S . -B build -G Ninja
cmake --build build --parallel 2
```

## Running the System

### Terminal 1 - Start FastAPI

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Backend URL:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

### Terminal 2 - Start Sensor Simulator

```powershell
.\build\sensor_simulator.exe
```

Keep both terminals running.

### Terminal 3 - Test API Requests

Retrieve greenhouse zones:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/zones"
```

Retrieve environmental alerts:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/alerts"
```

Retrieve historical sensor readings:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/zones/ZONE_A/history"
```

## Frontend Integration

The farmer dashboard communicates with FastAPI
using HTTP REST API requests.

Supported local frontend ports:

- 5500
- 3000
- 5173

See docs/api_contract.md for complete API endpoints,
request formats, response examples, and integration
instructions.

Actual dashboard and YOLO integration are handled
by AG.

## Backend File Structure

```text
Gurkhas-06/
|-- backend/
|   |-- main.py
|   |-- schemas.py
|   |-- config.py
|   |-- edge_processor.py
|   |-- alert_manager.py
|   |-- control_manager.py
|   |-- database.py
|   |-- cloud_sync.py
|   |-- sync_worker.py
|   |-- inspection_manager.py
|-- simulator/
|   |-- main.cpp
|   |-- http_client.h
|-- docs/
|   |-- api_contract.md
|-- samples/
|-- CMakeLists.txt
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- README.md
```

## Verified Backend Functionality

- Three-zone sensor generation
- Automatic HTTP sensor transmission
- Environmental validation and severity calculation
- Duplicate alert prevention
- Alert acknowledgment
- Simulated corrective actions
- Three-reading recovery verification
- SQLite sensor history persistence
- Supabase sensor and alert storage
- Drone inspection API using mock AI results
- Supabase inspection result storage
- Dashboard CORS configuration
- Periodic cloud synchronization
- Invalid zone and alert handling

## Remaining Integration and Testing

- Cloud reconnection after an internet outage
- Full alert, control and inspection persistence tests
- Actual YOLO inference integration
- Farmer dashboard integration
- Complete end-to-end system testing
- Final presentation and demonstration

## Current Limitations

- Environmental sensors are simulated.
- Drone movement and image acquisition are simulated.
- Corrective actions modify simulated conditions.
- Environmental thresholds are demonstration values.
- Cloud synchronization is designed for a small
  demonstration database.
- The backend API is intended for a trusted local
  development environment without user authentication.

## GitHub Branches

- main
- feature/iot-edge-backend (SKS)
- feature/drone-ai-dashboard (AG)
- backup/mqtt-prototype

The original MQTT prototype is preserved in the
backup branch. The final architecture uses HTTP REST
communication instead of MQTT.

## Trello Board

https://trello.com/b/lvt7m9ZX/gurkhas-06

## GitHub Repository

https://github.com/SakshamKShrestha/Gurkhas-06