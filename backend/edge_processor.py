from backend.config import THRESHOLDS
from backend.schemas import SensorReading


def analyze_reading(reading: SensorReading):
    issues = []

    for parameter, (minimum, maximum) in THRESHOLDS.items():
        value = getattr(reading, parameter)

        if value < minimum:
            issues.append({
                "parameter": parameter,
                "value": value,
                "condition": "LOW",
                "message": f"{parameter} is below normal range"
            })

        elif value > maximum:
            issues.append({
                "parameter": parameter,
                "value": value,
                "condition": "HIGH",
                "message": f"{parameter} is above normal range"
            })

    issue_count = len(issues)

    if issue_count == 0:
        severity = "GREEN"
    elif issue_count <= 2:
        severity = "YELLOW"
    else:
        severity = "RED"

    return {
        "zone_id": reading.zone_id,
        "severity": severity,
        "issue_count": issue_count,
        "issues": issues
    }
    