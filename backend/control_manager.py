
from backend.config import ZONES, THRESHOLDS
from backend.database import save_control, load_controls


controls = {zone: {} for zone in ZONES}


def restore_controls():
    """
    Restore correction targets from the local SQLite database.
    Backend startup must not depend on cloud connectivity.
    """

    local_controls = load_controls()

    controls.clear()

    for zone in ZONES:
        controls[zone] = {}

    for command in local_controls:
        zone_id = command["zone_id"]
        parameter = command["parameter"]
        target = command["target"]

        if zone_id in controls:
            controls[zone_id][parameter] = target

    print("[CONTROL] Local control settings restored successfully")


def request_correction(zone_id, parameter):
    """
    Calculate a normal target value and save the correction locally.
    """

    minimum, maximum = THRESHOLDS[parameter]

    target = (minimum + maximum) / 2

    save_control(zone_id, parameter, target)

    controls[zone_id][parameter] = target

    print(
        f"[CONTROL] {zone_id} | "
        f"{parameter} correction target: {target}"
    )


def get_controls(zone_id):
    """
    Return correction targets requested for a specific zone.
    """

    return {
        "zone_id": zone_id,
        "corrections": controls[zone_id].copy()
    }
