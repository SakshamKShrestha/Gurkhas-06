from datetime import datetime, timezone
from uuid import uuid4

from backend.config import RECOVERY_READINGS, THRESHOLDS
from backend.database import save_alert, load_alerts


alerts = {}


def restore_alerts():
    alerts.clear()

    for alert in load_alerts():
        alerts[alert["id"]] = alert


def current_time():
    return datetime.now(timezone.utc).isoformat()


def process_alerts(reading, analysis):
    zone_id = reading.zone_id

    active_issues = {
        issue["parameter"]: issue
        for issue in analysis["issues"]
    }

    # Create or update alerts
    for parameter, issue in active_issues.items():
        existing = next(
            (
                alert for alert in alerts.values()
                if alert["zone_id"] == zone_id
                and alert["parameter"] == parameter
                and alert["status"] != "RESOLVED"
            ),
            None
        )

        if existing is None:
            alert_id = str(uuid4())

            alerts[alert_id] = {
                "id": alert_id,
                "zone_id": zone_id,
                "parameter": parameter,
                "condition": issue["condition"],
                "message": issue["message"],
                "value": issue["value"],
                "severity": analysis["severity"],
                "status": "OPEN",
                "created_at": current_time(),
                "updated_at": current_time(),
                "resolved_at": None,
                "normal_readings": 0,
                "last_reading_timestamp": reading.timestamp.isoformat()
            }

            save_alert(alerts[alert_id])

        else:
            previous = datetime.fromisoformat(
                existing["last_reading_timestamp"]
            )

            if reading.timestamp <= previous:
                continue

            existing["value"] = issue["value"]
            existing["condition"] = issue["condition"]
            existing["message"] = issue["message"]
            existing["severity"] = analysis["severity"]
            existing["updated_at"] = current_time()

            save_alert(existing)

    # Verify recovery
    for alert in alerts.values():
        if alert["zone_id"] != zone_id:
            continue

        if alert["status"] == "RESOLVED":
            continue

        timestamp = reading.timestamp

        previous = datetime.fromisoformat(
            alert["last_reading_timestamp"]
        )

        if timestamp <= previous:
            continue

        alert["last_reading_timestamp"] = timestamp.isoformat()

        if alert["status"] != "VERIFYING":
            save_alert(alert)
            continue

        parameter = alert["parameter"]
        value = getattr(reading, parameter)

        minimum, maximum = THRESHOLDS[parameter]

        alert["value"] = value
        alert["updated_at"] = current_time()

        if minimum <= value <= maximum:
            alert["normal_readings"] += 1

            if alert["normal_readings"] >= RECOVERY_READINGS:
                alert["status"] = "RESOLVED"
                alert["resolved_at"] = current_time()

        else:
            alert["normal_readings"] = 0

        save_alert(alert)


def get_alerts():
    return list(alerts.values())


def acknowledge_alert(alert_id):
    alert = alerts.get(alert_id)

    if alert is None:
        return None

    if alert["status"] == "OPEN":
        alert["status"] = "ACKNOWLEDGED"
        alert["updated_at"] = current_time()
        save_alert(alert)

    return alert


def correct_alert(alert_id):
    alert = alerts.get(alert_id)

    if alert is None:
        return None

    if alert["status"] in ("OPEN", "ACKNOWLEDGED"):
        alert["status"] = "VERIFYING"
        alert["normal_readings"] = 0
        alert["updated_at"] = current_time()
        save_alert(alert)

    return alert