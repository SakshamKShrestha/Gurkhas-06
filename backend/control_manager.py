from backend.config import ZONES, THRESHOLDS
from backend.database import save_control, load_controls


controls = {zone: {} for zone in ZONES}


def restore_controls():
    controls.clear()

    for zone in ZONES:
        controls[zone] = {}

    for command in load_controls():
        zone_id = command["zone_id"]
        parameter = command["parameter"]
        target = command["target"]

        controls[zone_id][parameter] = target


def request_correction(zone_id, parameter):
    minimum, maximum = THRESHOLDS[parameter]

    target = (minimum + maximum) / 2

    save_control(zone_id, parameter, target)

    controls[zone_id][parameter] = target


def get_controls(zone_id):
    return {
        "zone_id": zone_id,
        "corrections": controls[zone_id].copy()
    }