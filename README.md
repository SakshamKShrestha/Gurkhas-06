# Green Guardian

**CSCE 4930 Senior Design | Gurkhas-06 | Saksham Kishor Shrestha and Archana Ghimire**

Green Guardian is a single-greenhouse monitoring and decision-support prototype. It integrates simulated IoT sensors, local edge processing, environmental feedback, virtual drone inspection, genuine YOLO inference and cloud storage in one authenticated farmer dashboard.

## Features

- Three independent zones, each reporting temperature, humidity, soil moisture, leaf wetness and CO₂ approximately every five seconds.
- Local threshold analysis with stable, warning and critical indicators, parameter-specific alerts and simulated corrective actions.
- Virtual drone flight with prepared plant images, CPU-based YOLO predictions, confidence and recommendations.
- Supabase email/password authentication, session handling and separate simulator credentials.
- SQLite persistence, Supabase synchronization, historical charts and inspection records.
- Windows launch, shutdown and demonstration reset utilities.

## Architecture

```mermaid
flowchart LR
  S[C++ sensor simulator] <-->|HTTP JSON / device key| B[FastAPI laptop edge]
  U[Farmer browser] <-->|HTTP JSON / bearer token| B
  U <-->|Email authentication| A[Supabase Auth]
  B -->|Verify token| A
  B <-->|Read / write| L[(SQLite)]
  B -->|Background upserts| C[(Supabase PostgreSQL)]
  B --> Y[YOLO CPU inference]
  I[Prepared plant images] --> Y
  Y --> B
```

The laptop is the edge node. The application is locally hosted, not a publicly deployed cloud website. Supabase supplies authentication and cloud data storage.

## Installation (Windows)

Prerequisites: Git, Python 3.12 (the team's tested environment), C++17 compiler, CMake, Ninja and libcurl. The team used MSYS2 UCRT64; ensure its `bin` directory is on PATH. From its UCRT64 shell, the required packages can be installed with:

```bash
pacman -S --needed mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-cmake mingw-w64-ucrt-x86_64-ninja mingw-w64-ucrt-x86_64-curl mingw-w64-ucrt-x86_64-pkgconf
```

From PowerShell:

```powershell
git clone https://github.com/SakshamKShrestha/Gurkhas-06.git
cd Gurkhas-06
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
$env:Path = 'C:\msys64\ucrt64\bin;' + $env:Path
cmake -S . -B build -G Ninja
cmake --build build --parallel 2
Copy-Item .env.example .env
```

Adjust the MSYS2 installation path if needed. A fresh-clone installation has not yet been independently verified. Ensure `models/best.pt` and the prepared images under `dataset/healthy` and `dataset/diseased` are present. Only load trusted model weights. AI dependencies may require substantial disk space.

### Supabase configuration

Use the team's authorized project, or create a separate project for isolated development. Run `docs/supabase_schema.sql` in the Supabase **SQL Editor**, not PowerShell. Enable email sign-in, sign-ups and email confirmation; disable anonymous sign-ins. Set Site URL to `http://127.0.0.1:8000` and add `http://127.0.0.1:8000/login.html` to allowed redirect URLs. Default email delivery may be restricted; prepare a confirmed demo account in advance.

Populate the local `.env` with these four values:

```dotenv
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_KEY=YOUR_SERVER_SECRET_KEY
SUPABASE_PUBLISHABLE_KEY=YOUR_PUBLISHABLE_KEY
SIMULATOR_API_KEY=YOUR_RANDOM_DEVICE_TOKEN
```

Generate the device token without printing it:

```powershell
.\.venv\Scripts\python.exe -c "from dotenv import set_key; import secrets; set_key('.env','SIMULATOR_API_KEY',secrets.token_urlsafe(32),quote_mode='never')"
```

Never commit `.env`, passwords, service-role credentials, device tokens or local databases. The publishable key is intentionally available to the browser; the secret key is not. The simulator and backend must use the same device token.

## Run the application

Double-click `Start_Green_Guardian.bat` (or run `.\Start_Green_Guardian.bat` in PowerShell). The launcher starts the backend, checks availability, starts the simulator and opens the browser. Sign in at <http://127.0.0.1:8000/login.html>. The dashboard is at <http://127.0.0.1:8000/>.

Manual alternative, in two terminals with the project root as working directory:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
.\.venv\Scripts\python.exe -c "from dotenv import load_dotenv; import subprocess; load_dotenv('.env', override=True); subprocess.run([r'build\sensor_simulator.exe'])"
```

Use `Stop_Green_Guardian.bat` to stop the processes. Verify port 8000 is free and the simulator has stopped before running `Reset_Demo.bat`; confirm the reset, then launch again. Reset clears local correction targets but preserves historical data. It does not clear cloud targets.

## Demonstration

| Zone | Initial temperature | Humidity | Soil moisture | Expected condition |
|---|---:|---:|---:|---|
| A | 25 °C | 60% | 50% | Stable: 0 issues |
| B | 35 °C | 60% | 50% | Warning: 1 issue |
| C | 35 °C | 90% | 20% | Critical: 3 issues |

All zones start at leaf wetness index 15 and CO₂ 800 ppm, with small random variation. Sign in, show live readings, acknowledge and correct Zone B temperature, and observe recovery near 24 °C and a drop from four to three active alerts. Dispatch a virtual drone and review the captured image, AI findings and recommendations. Show historical charts, resolved alerts and Supabase records. Image selection is random, so a disease prediction is not guaranteed on every flight.

## Repository guide

| Path | Purpose |
|---|---|
| `simulator/` and `CMakeLists.txt` | C++17 sensor generator and HTTP client |
| `backend/` | API, authentication, thresholds, alerts, controls, persistence and sync |
| `drone_ai/`, `models/`, `dataset/` | Image analysis, model weights and prepared images |
| `frontend/` | Login and farmer dashboard |
| `docs/` | API, sensor format, SQL schema and technical documentation |
| `*.bat` | Windows demo utilities |

## Verification and limitations

Team tests on December 3, 2026 showed authenticated sensor submissions, rejection of unauthorized zone requests (401), dashboard login/logout, Zone B recovery, live history, a completed virtual drone inspection with a 95% confidence leaf spot prediction, cloud records and one-click startup/reset. These are demonstration observations, not formal accuracy or security certification.

- Sensors, corrections and drone flight are simulated; actual inference is performed on prepared images. No physical equipment is controlled.
- Farmer login and protected API requests require internet connectivity. Local sensor processing can operate without cloud access, but extended outage recovery and authenticated offline UI operation are not established.
- Cloud sync uses upserts and retries, not bidirectional replication. Local controls are authoritative; reset can leave stale cloud control rows. Use one active simulator per shared greenhouse/cloud project.
- Model confidence is not diagnostic accuracy; no detection does not establish plant health. Model/dataset provenance and redistribution rights must be confirmed before external release.
- The launcher prevents ordinary repeated startup, not simultaneous-launch races; shutdown uses forced process termination. Fresh installation, prolonged outages and production-scale security/performance remain unverified.

See [API contract](docs/api_contract.md) and [technical documentation](docs/technical_documentation.md). The project is an academic prototype, not a production agricultural control system.
