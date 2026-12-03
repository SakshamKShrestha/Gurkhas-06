# Green Guardian — Technical Documentation

CSCE 4930 Senior Design · Gurkhas-06 · December 3, 2026

## 1. Objective and scope

Green Guardian demonstrates an integrated smart-greenhouse workflow: simulated sensing, independent zone analysis, farmer decision support, environmental feedback, virtual drone inspection, actual plant-image inference and cloud persistence. It is a single-greenhouse academic prototype, with the laptop acting as the edge computer.

## 2. Three-tier system design

| Tier | Components | Responsibilities |
|---|---|---|
| Presentation | HTML, CSS, JavaScript, Supabase JS | Login, overview, zone readings, alerts, drone management, AI results, controls, reports and account settings |
| Application | FastAPI, C++ simulator, Python edge modules, YOLO | Sensor ingestion, validation, analysis, alert lifecycle, correction targets, virtual flight, inference and authorization |
| Data | SQLite, Supabase PostgreSQL, prepared images and model weights | Local history, alerts, controls, inspections and remote records |

```mermaid
flowchart TD
  subgraph Input[Simulated IoT]
    A[Zone A] --> S[C++17 simulator]
    B[Zone B] --> S
    C[Zone C] --> S
  end
  subgraph Edge[Laptop application tier]
    E[FastAPI ingestion and auth]
    T[Threshold analysis] --> M[Alert manager]
    M --> K[Correction targets]
    E --> T
    E --> D[Virtual drone]
    D --> Y[YOLO CPU inference]
    Y --> R[Recommendation rules]
  end
  S -->|JSON every cycle| E
  K -->|HTTP control response| S
  U[Farmer dashboard] <-->|Protected API| E
  E <--> L[(SQLite)]
  L --> W[Periodic sync worker]
  W --> P[(Supabase PostgreSQL)]
  U <--> H[Supabase Auth]
  E -->|Token verification| H
  F[Prepared images] --> D
```

## 3. Components and algorithms

### IoT and edge processing

The C++17 simulator uses libcurl and generates independent JSON readings for three zones. Each cycle polls correction targets, applies them, adds bounded random variation and submits readings. It sleeps five seconds after processing the zones, so network delays can lengthen the interval. The ESP32 identifiers are simulated identifiers, not physical connected devices.

| Parameter | Normal inclusive range | Correction midpoint |
|---|---:|---:|
| Temperature | 18–30 °C | 24 °C |
| Humidity | 40–80% | 60% |
| Soil moisture | 30–70% | 50% |
| Leaf wetness | 5–35 index | 20 |
| CO₂ | 400–1200 ppm | 800 ppm |

Thresholds are configured for the demonstration, not universally appropriate growing conditions. Each out-of-range parameter creates an issue. Zero issues = GREEN; one or two = YELLOW; three or more = RED. The edge processor performs five comparisons per reading, independent of cloud connectivity. Alerts are matched by zone and parameter to avoid duplicate unresolved alerts. The alert manager uses a collection scan, not an indexed in-memory lookup, so processing cost increases with alert history.

### Environmental feedback

```mermaid
stateDiagram-v2
  [*] --> OPEN: abnormal reading
  OPEN --> ACKNOWLEDGED: acknowledge
  OPEN --> VERIFYING: correct
  ACKNOWLEDGED --> VERIFYING: correct
  VERIFYING --> VERIFYING: abnormal or fewer than 3 normal readings
  VERIFYING --> RESOLVED: 3 consecutive normal readings
  RESOLVED --> [*]
```

The farmer requests correction; the target is saved in SQLite and in memory. The simulator retrieves it on its next cycle and changes only the chosen zone/parameter. Distinct timestamps prevent counting repeated sensor readings. Recovery is verified while an alert is VERIFYING; ordinary OPEN or ACKNOWLEDGED alerts are not automatically resolved simply because a reading normalizes. A resolved alert remains historical. Persistent controls are reapplied after restart until reset. Environmental recovery is separate from plant disease status.

### Virtual drone and AI

The automatic workflow selects an existing sample from the healthy/diseased directories. It simulates takeoff (2 seconds), travel (5), capture (3), return (4), then analysis. The image path is saved at capture. The detector loads `models/best.pt` using Ultralytics YOLO and invokes prediction on CPU with a 0.25 confidence threshold. Detection classes and rounded confidence values are converted to API label/confidence pairs. Recommendation rules recognize terms such as blight, spot and rust and advise inspection/verification; they are not independent AI diagnoses.

A completed flight can have no detections, or AI may be unavailable. The dashboard must distinguish these cases. Random selection is not tied to environmental severity, and prepared images do not establish that a specific zone has a particular disease. No model training by the team or validated diagnostic accuracy is asserted here. Confirm original weights, dataset source, version and license with the team before external distribution.

### Authentication and UI

The browser uses Supabase Auth for email/password sign-in, registration, confirmation and session persistence. The dashboard sends a bearer token through its shared authentication helper. The backend validates it via Supabase Auth for protected API requests. The device uses an independent secret header, checked using constant-time comparison. Public config exposes only the project URL and publishable key. Cloud database access is restricted via RLS and grants to the server role. Static assets are public; all authenticated farmers share the same greenhouse. Loopback binding limits remote exposure. This is not production-ready security or multi-tenant access control.

## 4. Data design and synchronization

| Entity | SQLite representation | Supabase representation |
|---|---|---|
| sensor_readings | Typed columns, JSON issues as text | Typed columns, JSONB issues |
| alerts | ID, zone, parameter, status and serialized JSON data | Structured alert fields, UUID ID |
| controls | Composite key (zone_id, parameter), target | Same composite key and target |
| inspections | ID, zone, status and serialized JSON data | Structured fields plus JSONB detections/recommendations, flight and AI fields |

Sensor readings are unique by sensor ID, zone ID and timestamp. SQLite stores local data before cloud synchronization; latest zone snapshots, alerts, controls and inspections are restored on startup. The background worker runs a full historical upsert pass, then sleeps 60 seconds. Readings are sent in batches of 100; alerts, inspections and controls are upserted using their keys. A five-second PostgREST request timeout was added and verified using a manual sync. Failed cloud operations retain local data for retry. This timeout is per request, not an overall cycle deadline.

Cloud sync is not two-way replication. Local controls are authoritative; a reset deletes local controls only. Cloud controls may be stale until updated or explicitly reconciled during a coordinated maintenance window. Do not run two independent simulator instances against the same shared greenhouse data. No automatic destructive cloud reconciliation is implemented.

## 5. Demonstration test evidence

Results below are from the team's reported terminal output, SQL results and dashboard screenshots on December 3, 2026; not a new independent test run.

| Test | Observed result |
|---|---|
| Three-zone simulation | A stable, B warning, C critical with 0/1/3 issues |
| Corrective feedback | Zone B 35.0 → 24.4 °C through UI; active alerts 4 → 3; C remained critical |
| Recovery verification | API alert RESOLVED, normal_readings = 3 |
| Database synchronization | Successful manual sync and cloud counts of 1,245 readings (415 per zone) at one checkpoint |
| Control consistency | Local and cloud Zone B temperature target both 24 |
| Access protection | Unauthenticated GET `/api/zones` returned 401; device communication succeeded |
| YOLO initialization | Ultralytics 8.4.226, detector READY |
| AI inspection | Zone C completed with leaf spot prediction and 95% confidence; another image had no detection |
| History | 100 readings displayed and resolved Zone B alert shown |
| UI navigation/session | User reported zone/measurement switching, settings, sidebar and logout/login tests passed |
| Demo utilities | Stop, local reset, launch and duplicate-start rejection observed |
| Dependencies | `pip check`: no broken requirements |
| Timeout update | Manual cloud sync returned True with configured five-second timeout |

## 6. Operational limitations and future work

- Internet is required for farmer authentication and protected API requests. Local edge processing is independent, but the authenticated dashboard is not fully offline-capable. The earlier local/offline snapshot and subsequent cloud counts do not establish lossless prolonged outage recovery after authentication was added.
- Historical full-table upserts become expensive as data grows. Cloud locks and synchronous inference/inspection sync can delay work; incremental durable outbox, bounded retries and moving blocking inference off the event loop are future improvements. No throughput or latency guarantee is asserted.
- Shared cloud controls can retain stale values after reset. For isolated demos, use a single simulator and coordinate any cloud cleanup. Concurrent launches and multiple drone requests are not comprehensively tested. Forced shutdown during inference or writes is not a graceful production stop.
- Sample images are not live drone photographs. Detection confidence is not accuracy. No independent labeled benchmark, sensitivity or specificity is established.
- Fresh-clone reproducibility, prolonged outage testing and final rubric compliance remain to be verified. Local hosting is intentional; no public application deployment is claimed.

## 7. Team and repository

Saksham Kishor Shrestha: sensor simulation, local edge/backend integration, persistence/cloud integration, authentication, dashboard integration and demo utilities. Archana Ghimire: drone and YOLO workflow, sample/model integration and drone interface improvements. Both contributed to integration and testing. Repository: https://github.com/SakshamKShrestha/Gurkhas-06. Shared active branch: `main`; historical MQTT backup and original edge archive are not active runtime dependencies.

## 8. Maintenance and demonstration

See the root README for setup and operation, [API contract](api_contract.md) for endpoint details, and `supabase_schema.sql` for the cloud database definition. The existing sensor format document should be kept consistent with the C++ HTTP simulator rather than the retired Python bridge. Keep credentials out of Git and use an authorized confirmed demo account. Before presenting, stop all application processes, reset local controls, start the launcher and verify all three zones. Rehearse the dashboard workflow and confirm the network is available for authentication.
