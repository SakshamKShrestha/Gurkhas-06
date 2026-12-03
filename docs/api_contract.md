# Green Guardian API Contract

Base URL: `http://127.0.0.1:8000` | JSON over HTTP | FastAPI application version 1.0.0

## Access rules

| Client | Credential |
|---|---|
| Farmer | `Authorization: Bearer <Supabase access token>` |
| Simulator | `X-Simulator-Key: <private device token>` |
| Public | Health/config endpoints and static frontend/sample images |

The backend verifies farmer tokens against Supabase `/auth/v1/user` with a five-second timeout. Missing/invalid credentials produce 401; unavailable authentication service produces 503. Device access is limited to sensor submission and zone control retrieval. Farmer accounts share the same greenhouse. Static assets and generated API documentation are not protected by the API middleware; this is not a multi-tenant authorization system.

Obtain a farmer session using the login UI. The frontend uses `GGAuth.api()` to attach the token. Do not paste actual tokens in documentation or source code. Examples below use illustrative values, not captured credentials.

## Endpoint reference

| Method and path | Access | Request | Success response |
|---|---|---|---|
| GET `/` | Public | None | Dashboard HTML (client checks session) |
| GET `/login.html` | Public | None | Login HTML |
| GET `/api/health` | Public | None | Status, AI status, database description |
| GET `/api/auth/config` | Public | None | Supabase URL and publishable key only |
| POST `/api/sensors` | Simulator | Sensor JSON | Reading plus analysis |
| GET `/api/zones` | Farmer | None | Array of three zone snapshots |
| GET `/api/zones/{zone_id}` | Farmer | None | One zone snapshot |
| GET `/api/zones/{zone_id}/control` | Farmer or simulator | None | Zone correction map |
| GET `/api/zones/{zone_id}/history` | Farmer | `limit` query, default 100, range 1–1000 | Reading array, newest first |
| GET `/api/alerts` | Farmer | None | Alert array |
| POST `/api/alerts/{alert_id}/acknowledge` | Farmer | None | Alert object |
| POST `/api/alerts/{alert_id}/correct` | Farmer | None | Alert object |
| GET `/api/images` | Farmer | None | Object containing `images` array |
| POST `/api/zones/{zone_id}/inspect` | Farmer | None | Inspection object and `inspection_id` alias |
| GET `/api/inspections` | Farmer | None | Inspection array |
| GET `/api/inspections/{inspection_id}` | Farmer | None | Inspection object |
| POST `/api/inspections/{inspection_id}/start` | Farmer | None | Inspection object |
| POST `/api/inspections/{inspection_id}/complete` | Farmer | Inspection result JSON | Inspection object |
| POST `/api/inspections/{inspection_id}/fail` | Farmer | None | Inspection object |

The normal dashboard uses `/inspect` to initiate the automatic flight; the last three manual lifecycle endpoints are retained API operations, not necessary for the farmer workflow. Interactive API reference: `/docs`; schema: `/openapi.json`. Middleware-based auth may not be represented in the generated OpenAPI security definitions.

## Sensor payload and analysis

Valid zone IDs are `ZONE_A`, `ZONE_B`, `ZONE_C`. Required sensor payload:

```json
{
  "sensor_id": "ESP32_002",
  "zone_id": "ZONE_B",
  "timestamp": "2026-12-03T10:09:23Z",
  "temperature": 35.0,
  "humidity": 60.0,
  "soil_moisture": 50.8,
  "leaf_wetness": 15.0,
  "co2": 793.0
}
```

| Field | Validation / units | Normal demo range (inclusive) |
|---|---|---|
| sensor_id | Nonempty string | — |
| zone_id | Three allowed literals | — |
| timestamp | Timezone-aware ISO 8601 | — |
| temperature | −50 to 100 °C | 18–30 |
| humidity | 0–100% | 40–80 |
| soil_moisture | 0–100% | 30–70 |
| leaf_wetness | 0–100 simulated index | 5–35 |
| co2 | Finite nonnegative ppm | 400–1200 |

Response retains the sensor fields and adds:

```json
{
  "severity": "YELLOW",
  "issue_count": 1,
  "issues": [{"parameter":"temperature","value":35.0,"condition":"HIGH","message":"temperature is above normal range"}]
}
```

The snippet shows added fields only. Severity: GREEN = 0 issues, YELLOW = 1–2, RED = 3 or more. A zone with no readings returns `{"zone_id":"ZONE_A","severity":"UNKNOWN"}`. Older or equal per-zone timestamps return the previous snapshot without another update. History returns raw enriched readings; timestamp order is newest first.

## Alerts and corrective feedback

Alert object example (illustrative):

```json
{
  "id":"431d77e7-52fd-493a-bd90-d2f6079f27a5",
  "zone_id":"ZONE_B",
  "parameter":"temperature",
  "condition":"HIGH",
  "message":"temperature is above normal range",
  "value":35.0,
  "severity":"YELLOW",
  "status":"OPEN",
  "created_at":"2026-12-03T10:09:23+00:00",
  "updated_at":"2026-12-03T10:09:23+00:00",
  "resolved_at":null,
  "normal_readings":0,
  "last_reading_timestamp":"2026-12-03T10:09:23+00:00"
}
```

`OPEN → ACKNOWLEDGED → VERIFYING → RESOLVED`. Correction can also move directly from OPEN to VERIFYING. Acknowledgment does not change a reading. Correct requests set the midpoint of the selected parameter's normal range as a local target. Three consecutive distinct normal readings while verifying resolve the alert. An abnormal reading resets the recovery count. A resolved alert remains historical and another abnormal event may create a new alert.

Control response:

```json
{"zone_id":"ZONE_B","corrections":{"temperature":24.0}}
```

No saved targets means an empty `corrections` object. Targets are persistent and zone-specific. They simulate environmental recovery, not disease treatment.

## Drone and AI inspection

`POST /api/zones/ZONE_C/inspect` has no required JSON body. The backend selects a prepared image from healthy/diseased folders and schedules virtual flight and analysis. Poll the returned inspection ID via GET. Duplicate active inspections are checked per zone; concurrent dispatch is not fully protected.

Inspection object fields: `id` (UUID), `zone_id`, `status` (`REQUESTED`, `PROCESSING`, `COMPLETED`, `FAILED`), `image_path` (nullable), `detections` (array), `recommendations` (array), `created_at`, `completed_at` (nullable), and optional `flight_status`, `flight_progress`, `ai_status`. The POST dispatch response adds `inspection_id` as an alias for `id`.

Flight stages: DRONE_READY (0), TAKING_OFF (10), TRAVELING_TO_ZONE (30), CAPTURING_IMAGE (55), RETURNING_TO_BASE (75), ANALYZING_IMAGE (90), COMPLETED (100); FAILED is possible. Progress is simulated. Images become available during capture and are served under `/dataset/`.

Illustrative completion payload (also the request schema of the retained manual `/complete` endpoint):

```json
{
  "image_path":"/dataset/diseased/early_blight_test.jpg",
  "detections":[{"label":"leaf spot","confidence":0.95}],
  "recommendations":["Possible leaf spot detected. Inspect nearby plants and monitor leaf condition."]
}
```

The filename and prediction pairing above is illustrative, not an assertion about that particular image. Confidence is between 0 and 1. Empty detections can be a valid inference result. AI unavailable must not be interpreted as healthy; inspect `ai_status` separately from flight completion.

`GET /api/images` returns `{"images":[{"filename":"healthy_test.jpg","category":"healthy"}]}` (example subset).

## Errors and verification

| HTTP status | Meaning |
|---|---|
| 200 | Successful operation (including accepted asynchronous dispatch) |
| 401 | Missing or invalid farmer/device credentials |
| 404 | Unknown zone, alert or inspection |
| 409 | Invalid manual inspection lifecycle transition |
| 422 | Invalid body or query parameter |
| 503 | Authentication unavailable or no prepared drone images |

Typical error: `{"detail":"Please sign in to continue"}`.

From PowerShell, with the application running:

```powershell
curl.exe -i http://127.0.0.1:8000/api/zones
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

Expected: 401 for the first request; health information for the second. Health is a basic application check, not proof of current cloud synchronization or live sensors. Use the authenticated dashboard for normal farmer operations.
